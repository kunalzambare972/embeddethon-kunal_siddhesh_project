"""Read the reviewed CSV and cache new document embeddings outside the Node files."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from contextlib import closing
import sqlite3
from urllib.parse import urlsplit

import numpy as np

from .common import BATCH, ROOT, Embeddings

FIELDS = ("Source", "Name", "Search query", "Website", "State or city", "Type")


def read_links(root=ROOT):
    path = root / "all-links.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError(f"{path.name} requires the columns {', '.join(FIELDS)}")
        rows = []
        for line, row in enumerate(reader, 2):
            source, name, query, url, location, kind = [(row[k] or "").strip() for k in FIELDS]
            parsed = urlsplit(url)
            if not name or parsed.scheme not in ("https", "http") or not parsed.hostname:
                raise ValueError(f"Invalid name or website in {path.name} row {line}")
            rows.append(dict(name=name, query=query, url=url, location=location, kind=kind,
                             verified=source.casefold() == "checked list"))
    if not rows:
        raise ValueError(f"{path.name} is empty")
    return rows


def documents(root, texts, embed):
    """Persist successful batches so edits and interrupted builds reuse identical text."""
    texts = list(dict.fromkeys(t for t in texts if t))
    if not texts:
        return {}
    folder = root / ".faiss"
    folder.mkdir(exist_ok=True)
    with closing(sqlite3.connect(folder / "documents.sqlite3")) as db:
        db.execute("CREATE TABLE IF NOT EXISTS documents (text TEXT PRIMARY KEY, vector BLOB)")
        vectors = {}
        for start in range(0, len(texts), 500):
            keys = texts[start:start + 500]
            placeholders = ",".join("?" for _ in keys)
            sql = f"SELECT text, vector FROM documents WHERE text IN ({placeholders})"
            for key, blob in db.execute(sql, keys):
                vectors[key] = np.frombuffer(blob, dtype="<f4")
        missing = [text for text in texts if text not in vectors]
        if not missing:
            return vectors
        print(f"Embedding {len(missing)} new CSV texts", flush=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            batches = [missing[start:start + BATCH] for start in range(0, len(missing), BATCH)]
            jobs = {pool.submit(embed, batch, indexing=True): batch for batch in batches}
            done = 0
            try:
                for job in as_completed(jobs):
                    batch = jobs[job]
                    data = np.asarray(job.result(), dtype="<f4")
                    if data.ndim != 2 or len(data) != len(batch) or not np.isfinite(data).all():
                        raise ValueError("Invalid CSV embeddings")
                    with db:
                        db.executemany("INSERT OR REPLACE INTO documents VALUES (?, ?)",
                                       [(t, v.tobytes()) for t, v in zip(batch, data)])
                    vectors.update(zip(batch, data))
                    done += len(batch)
                    if done % 640 < BATCH or done == len(missing):
                        print(f"{done}/{len(missing)} CSV texts", flush=True)
            except BaseException:
                for job in jobs:
                    job.cancel()
                raise
    return vectors


if __name__ == "__main__":
    links = read_links()
    documents(ROOT, [row["query"] for row in links], Embeddings())


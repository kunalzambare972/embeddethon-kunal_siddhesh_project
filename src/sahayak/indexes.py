"""Local, rebuildable FAISS indexes. Only application-created indexes are loaded."""

import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import faiss
import numpy as np

from .common import read_json, write_json

# Keep candidates near a cutoff for double-precision scoring. FAISS uses float32.
MARGIN = 1e-5


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cached_index(root, name, sources, count, make_vectors):
    """Reuse an index only when its contents and the files defining its IDs match."""
    folder = root / ".faiss"
    path = folder / f"{name}.faiss"
    manifest = folder / f"{name}.json"

    def signature():
        return {file.name: digest(file) for file in sources if file.exists()}

    if manifest.exists() and path.exists():
        try:
            meta = read_json(manifest)
            if (meta["format"] == 1 and meta["sources"] == signature()
                    and meta["sha256"] == digest(path)):
                index = faiss.read_index(str(path))
                if (isinstance(index, faiss.IndexFlatIP) and index.ntotal == count
                        and index.d == meta["dimension"]):
                    return index
        except (OSError, ValueError, RuntimeError, KeyError, TypeError):
            pass  # Rebuild incomplete or invalid caches from the shared data.

    if os.getenv("PREBUILT_ONLY") == "1":
        raise RuntimeError(f"Missing or stale {name} index. Repackage locally before deployment.")
    vectors = np.ascontiguousarray(make_vectors(), dtype=np.float32)
    if vectors.ndim != 2 or len(vectors) != count or not np.isfinite(vectors).all():
        raise ValueError(f"Invalid embeddings for {name}")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    folder.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=folder, delete=False) as f:
        temp = Path(f.name)
    try:
        faiss.write_index(index, str(temp))
        # Creating the service vectors may have populated cache.json.
        meta = {"format": 1, "sources": signature(), "dimension": index.d, "sha256": digest(temp)}
        temp.replace(path)
        write_json(manifest, meta)
    finally:
        temp.unlink(missing_ok=True)
    return index


def exact_scores(index, ids, query):
    """Accumulate selected dot products in float64 as in the original search."""
    scores = np.empty(len(ids), dtype=np.float64)
    for start in range(0, len(ids), 256):
        batch = slice(start, start + 256)
        vectors = index.reconstruct_batch(np.asarray(ids[batch], dtype=np.int64))
        scores[batch] = np.einsum("ij,j->i", vectors, query, dtype=np.float64)
    return scores

"""Build and search the IGOD float32 index shared with the Node application."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from itertools import groupby
import math
import unicodedata

import faiss
import numpy as np

from .common import BATCH, ROOT, Embeddings, read_json, write_json
from .indexes import MARGIN, cached_index, exact_scores
from .links import documents

DIM = 2048
OWN_MIN, NATIONAL_MIN = 0.65, 0.70
CODES = {
    "Maharashtra": "MH", "Uttar Pradesh": "UP", "Rajasthan": "RJ", "Gujarat": "GJ",
    "Karnataka": "KA", "Tamil Nadu": "TN", "Delhi": "DL", "Andhra Pradesh": "AP",
    "Arunachal Pradesh": "AR", "Assam": "AS", "Bihar": "BR", "Chhattisgarh": "CG",
    "Goa": "GA", "Haryana": "HR", "Himachal Pradesh": "HP", "Jharkhand": "JH",
    "Kerala": "KL", "Madhya Pradesh": "MP", "Manipur": "MN", "Meghalaya": "ML",
    "Mizoram": "MZ", "Nagaland": "NL", "Odisha": "OD", "Punjab": "PB", "Sikkim": "SK",
    "Telangana": "TS", "Tripura": "TR", "Uttarakhand": "UK", "West Bengal": "WB",
    "Andaman And Nicobar Islands": "AN", "Chandigarh": "CH",
    "Dadra and Nagar Haveli and Daman and Diu": "DN", "Jammu And Kashmir": "JK",
    "Ladakh": "LA", "Lakshadweep": "LD", "Puducherry": "PY",
}


def cut(vector, dim=DIM):
    part = np.asarray(vector[:dim], dtype=np.float32)
    length = math.hypot(*part)
    if len(part) != dim or not length or not math.isfinite(length):
        raise ValueError("Invalid directory embedding")
    return (part.astype(np.float64) / length).astype(np.float32)


def csv_region(location):
    """Accept the state names and region codes used by the two CSV sections."""
    place = location.removesuffix(" (village)")
    if place in ("", "All India"):
        return ""
    state, sep, city = place.partition("/")
    code = CODES.get(state.strip(), state.strip())
    if code not in CODES.values():
        raise ValueError(f"Unknown state in all-links.csv: {location}")
    return code + sep + city.strip()


def read_sites(root):
    seen = set()
    for file in ("igod-schemes.csv", "igod-websites.csv"):
        with (root / "data" / file).open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                name, url, label = row["Name"], row["Website"], row["State"]
                if not name or not (url or "").startswith(("http://", "https://")):
                    continue
                if (name, url) in seen:
                    continue
                seen.add((name, url))
                state = "" if "(Central)" in row["Category"] else CODES.get(label, "")
                yield {"name": name, "state": state, "label": label, "url": url}


def build(root=ROOT, embed=None):
    embed = embed or Embeddings()
    rows = list(read_sites(root))
    if not rows:
        raise ValueError("No IGOD websites found")
    vectors = np.empty((len(rows), DIM), dtype="<f4")

    def batch(start):
        sites = rows[start:start + BATCH]
        texts = [f"{r['name']}, {r['label']}" if r["state"] else r["name"] for r in sites]
        for i, vector in enumerate(embed(texts, indexing=True), start):
            vectors[i] = cut(vector)
        return len(sites)

    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(batch, i) for i in range(0, len(rows), BATCH)]
        done = 0
        try:
            for job in as_completed(jobs):
                done += job.result()
                if done % 1600 < BATCH:
                    print(f"{done}/{len(rows)}")
        except BaseException:
            for job in jobs:
                job.cancel()
            raise

    tmp = root / "directory.bin.tmp"
    vectors.tofile(tmp)
    tmp.replace(root / "directory.bin")
    write_json(root / "directory.json", rows)
    del vectors
    Directory(root)  # Materialize the Python index alongside the Node files.
    print(f"indexed {len(rows)} websites")


class Directory:
    def __init__(self, root=ROOT, links=None, embed=None):
        info, binary = root / "directory.json", root / "directory.bin"
        original = read_json(info) if info.exists() and binary.exists() else []
        self.dim = DIM
        if original:
            self.dim, remainder = divmod(binary.stat().st_size, len(original) * 4)
            if remainder or self.dim not in (512, DIM):
                raise ValueError("Directory index size mismatch. Run python -m sahayak.directory")
        sources = [info, binary]
        if links is None:
            entries = [(row, i) for i, row in enumerate(original)]
            index_name = "directory"
        else:
            # Catalogue membership determines which CSV rows use this index.
            sources.extend([root / "all-links.csv", root / "catalogue.json"])
            index_name = "links"
            # Reuse name embeddings by identity, never by CSV row number.
            saved = {(r["name"], r["url"], r["state"]): i for i, r in enumerate(original)}
            entries = []
            for link in links:
                region = csv_region(link["location"])
                state, _, city = region.partition("/")
                row = dict(link, state=state, city=city,
                           village=link["location"].endswith(" (village)"))
                name = link["name"]
                name_text = f"{name}, {link['location']}" if state else name
                entries.append((row, saved.get((name, link["url"], state), name_text)))
                if link["query"]:
                    entries.append((row, link["query"]))

        # Group IDs by state so a range selector skips all unrelated states.
        entries.sort(key=lambda item: item[0]["state"])
        self.rows = [row for row, _ in entries]
        if not self.rows:
            return
        self.ranges = {}
        start = 0
        for state, group in groupby(self.rows, key=lambda r: r["state"]):
            end = start + sum(1 for _ in group)
            self.ranges[state] = (start, end)
            start = end

        def vectors():
            if original:
                data = np.memmap(binary, dtype="<f4", mode="r", shape=(len(original), self.dim))
            texts = [key for _, key in entries if isinstance(key, str)]
            extra = documents(root, texts, embed)
            matrix = np.empty((len(entries), self.dim), dtype=np.float32)
            for i, (_, key) in enumerate(entries):
                matrix[i] = data[key] if isinstance(key, int) else cut(extra[key], self.dim)
            return matrix

        self.index = cached_index(root, index_name, sources, len(entries), vectors)

    def _matches(self, q, state, threshold, city):
        if state not in self.ranges:
            return []
        selector = faiss.IDSelectorRange(*self.ranges[state])
        params = faiss.SearchParameters(sel=selector)
        _, _, ids = self.index.range_search(q[None, :], threshold - MARGIN, params=params)
        if not len(ids):
            return []
        ids.sort()
        scores = exact_scores(self.index, ids, q)
        hits = []
        for idx, score in zip(ids, scores):
            if score >= threshold:
                r = self.rows[idx]
                if city and (r.get("city") and city != r["city"]
                             or r.get("village") and city != "Village"):
                    continue
                hits.append(dict(title=r["name"], url=r["url"], state=state, score=float(score),
                                 verified=r.get("verified", False)))
        return hits

    def search(self, vector, region):
        if not self.rows:
            return []
        state, _, city = region.partition("/")
        q = cut(vector, self.dim)
        own = self._matches(q, state, OWN_MIN, city) if state else []
        national = self._matches(q, "", NATIONAL_MIN, city)

        # Name and query vectors can both match. Keep the strongest match
        # across state and national candidates before applying the display limit.
        seen, unique = set(), []
        for hit in sorted(own + national, key=lambda h: -h["score"]):
            key = "".join(c for c in hit["title"].lower()
                          if not c.isspace() and not unicodedata.category(c).startswith("P"))
            if key not in seen and hit["url"] not in seen:
                seen.update((key, hit["url"]))
                unique.append(hit)
        return unique


if __name__ == "__main__":
    build()

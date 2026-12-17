"""Refresh the bundled index parts after rebuilding local FAISS indexes."""
import json
import hashlib
from pathlib import Path
root = Path(__file__).resolve().parent
assets = root / "assets"
assets.mkdir(exist_ok=True)
files = ["all-links.csv", "catalogue.json", "names.json", "directory.bin", "directory.json"]
for name in ("links", "services"):
    src = root / ".faiss"
    meta = json.loads((src / f"{name}.json").read_text())
    for key, expected in meta["sources"].items():
        with (root / key).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise RuntimeError(f"Rebuild stale index for {key}")
    meta["sources"] = {k:v for k,v in meta["sources"].items() if k in files}
    parts = 0
    with (src / f"{name}.faiss").open("rb") as f:
        while chunk := f.read(40 * 1024 * 1024):
            (assets / f"{name}.{parts}.part").write_bytes(chunk)
            parts += 1
    meta["parts"] = parts
    (assets / f"{name}.json").write_text(json.dumps(meta))

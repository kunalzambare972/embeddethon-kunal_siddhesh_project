"""Restore verified FAISS artifacts during the Render build without API calls."""
import hashlib
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent
assets = root / "assets"
out = root / ".faiss"
out.mkdir(exist_ok=True)
for name in ("links", "services"):
    meta = json.loads((assets / f"{name}.json").read_text())
    temp = out / f"{name}.tmp"
    with temp.open("wb") as f:
        for i in range(meta.pop("parts")):
            with (assets / f"{name}.{i}.part").open("rb") as part:
                shutil.copyfileobj(part, f)
    for path, expected in [(temp, meta["sha256"])] + [
        (root / key, value) for key, value in meta["sources"].items()
    ]:
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise RuntimeError(f"Checksum mismatch for {path.name}")
    temp.replace(out / f"{name}.faiss")
    (out / f"{name}.json").write_text(json.dumps(meta))
    print(f"Verified {name} index")

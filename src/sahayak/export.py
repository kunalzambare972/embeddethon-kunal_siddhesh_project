"""Export the original Node CSV format without overwriting the edited all-links.csv."""

import argparse
from pathlib import Path

from .common import ROOT, read_json, write_csv


def export(output, root=ROOT):
    rows = []
    for service in read_json(root / "catalogue.json"):
        place = service.get("region", "All India")
        if service.get("village"):
            place += " (village)"
        rows.append(["checked list", service["en"], service["mr"], service["url"],
                     place, service.get("kind")])
    for site in read_json(root / "directory.json"):
        rows.append(["government directory (not checked)", site["name"], "", site["url"],
                     site["label"] if site["state"] else "All India", ""])
    write_csv(output, ["Source", "Name", "Marathi name", "Website", "State or city", "Type"], rows)
    print(f"{output.name}: {len(rows)} links")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "all-links-python.csv")
    export(parser.parse_args().output)

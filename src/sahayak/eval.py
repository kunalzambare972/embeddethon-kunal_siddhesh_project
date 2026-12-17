"""Evaluate service selection with the existing question sets."""

import argparse
import os
from pathlib import Path

from .common import ROOT, read_json
from .search import Search


def evaluate(engine, tests, region):
    first = shown = asked = rejected = off_topic = 0
    for question, want in tests:
        result = engine.search(question, region)
        got = result["results"]
        best = got[0] if got else None
        detail = (f"{best['score']:.2f} {question} -> {best['en']}" if best
                  else f"{question} -> no match")
        if want is None:
            off_topic += 1
            if got:
                print(f"not rejected  {detail}")
            else:
                rejected += 1
            continue
        asked += 1
        correct = bool(best and best["en"].startswith(want))
        visible = any(item["en"].startswith(want) for item in got)
        first += correct
        shown += visible
        if not correct or not visible:
            label = "not first " if visible else "MISSED    "
            print(f"{label}  {detail} (wanted {want})")
    print(f"\nRight link ranked first: {first}/{asked}")
    print(f"Right link shown: {shown}/{asked}")
    print(f"Off-topic questions rejected: {rejected}/{off_topic}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=Path("tests.json"))
    args = parser.parse_args()
    engine = Search()
    evaluate(engine, read_json(ROOT.parent / "evaluation" / args.file), os.getenv("REGION", "MH/Mumbai"))

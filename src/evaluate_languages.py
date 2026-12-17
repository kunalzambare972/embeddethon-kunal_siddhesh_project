"""Run the 22-language benchmark from the project root with python -m src.evaluate_languages."""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import unicodedata

from src.sahayak.common import ROOT, read_json
from src.sahayak.directory import csv_region
from src.sahayak.links import read_links
from src.sahayak.search import Search, resolve_place

HERE = ROOT.parent / "evaluation"


def tokens(text):
    text = unicodedata.normalize("NFC", text.casefold())
    return set("".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text).split())


def keyword_index(rows):
    catalogue = {(s["en"], s["url"]): s for s in read_json(ROOT / "catalogue.json")}
    names = read_json(ROOT / "names.json")
    phrases = []
    for row in rows:
        texts = [row["name"], row["query"]]
        service = catalogue.get((row["name"], row["url"]))
        if service:
            texts.extend([service["mr"], *service["ask"], *names[row["name"]]])
        phrases.append([tokens(t) for t in texts if t])
    return phrases


def keywords(rows, phrases, query, region):
    q = tokens(query)
    state, _, city = resolve_place(query, region).partition("/")
    matches = []
    for row, sets in zip(rows, phrases):
        code, _, town = csv_region(row["location"]).partition("/")
        if code and code != state or town and city and town != city:
            continue
        if city and city != "Village" and row["location"].endswith("(village)"):
            continue
        score = max(2 * len(q & s) / (len(q) + len(s)) for s in sets)
        if score:
            matches.append((score, row))
    return [row["name"] for _, row in sorted(matches, key=lambda m: -m[0])[:7]]


def main():
    cases = read_json(HERE / "queries.json")
    assert len(cases) == len({case[0] for case in cases}) == 22
    rows = read_links()
    expected = defaultdict(list)
    for r in rows:
        expected[r["name"]].append(r["url"])
    for _, _, _, target in cases:
        if len(expected[target]) != 1:
            raise ValueError(f"Missing or ambiguous expected service: {target}")
    phrases = keyword_index(rows)
    engine = Search()
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "cases": []}
    for language, region, query, target in cases:
        url = expected[target][0]
        hits = engine.search(query, region)["results"]
        results = [{k: hit[k] for k in ("en", "url", "score", "verified")} for hit in hits]
        rank = next((i for i, h in enumerate(results, 1)
                     if h["en"] == target and h["url"] == url), None)
        baseline = keywords(rows, phrases, query, region)
        report["cases"].append(dict(language=language, region=region, query=query,
                                    expected=target, expected_url=url, rank=rank, results=results,
                                    keyword_top=baseline[0] if baseline else None))
        print(language, rank, results[0]["en"] if results else "No match", flush=True)
    cases = report["cases"]
    report["summary"] = dict(total=len(cases), first=sum(c["rank"] == 1 for c in cases),
                             top3=sum(0 < (c["rank"] or 0) <= 3 for c in cases),
                             shown=sum(c["rank"] is not None for c in cases),
                             keyword_first=sum(c["keyword_top"] == c["expected"] for c in cases))
    print(report["summary"])
    (HERE / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")


if __name__ == "__main__":
    main()


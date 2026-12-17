"""Shared file formats and the Param 2 embeddings client."""

import csv
import json
import os
from pathlib import Path
import time

from dotenv import load_dotenv
import requests

ROOT = Path(__file__).resolve().parent.parent
BATCH = 32


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def write_csv(path, header, rows, *, quote_header=True):
    def cell(value):
        text = "" if value is None else str(value)
        return "'" + text if text.startswith(("=", "+", "-", "@")) else text

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_ALL)
        (writer if quote_header else csv.writer(f)).writerow(header)
        writer.writerows(map(cell, row) for row in rows)


class Embeddings:
    def __init__(self):
        load_dotenv(ROOT.parent / ".env", interpolate=False)
        self.url = os.getenv("PARAM_API_URL", "").strip()
        self.key = os.getenv("PARAM_API_KEY", "").strip()
        if not self.url or not self.key:
            raise ValueError("Set PARAM_API_URL and PARAM_API_KEY in .env")

    def __call__(self, texts, instruction=None, *, indexing=False):
        payload = {"model": "param2-embedding", "input": texts}
        if instruction:
            payload["instruction"] = instruction
        attempts, delay, timeout = (5, 5, 90) if indexing else (3, 2, 60)
        for attempt in range(attempts):
            try:
                response = requests.post(
                    self.url, headers={"Authorization": f"Bearer {self.key}"},
                    json=payload, timeout=timeout,
                )
                response.raise_for_status()
                vectors = [item["embedding"] for item in response.json()["data"]]
                if len(vectors) != len(texts):
                    raise ValueError("Embedding count does not match the batch")
                return vectors
            except (requests.RequestException, ValueError, KeyError, TypeError):
                if attempt + 1 == attempts:
                    raise
                time.sleep(delay)

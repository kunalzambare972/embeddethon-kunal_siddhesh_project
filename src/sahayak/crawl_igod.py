"""Collect the government directory listings and write the two original CSVs."""

from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import re
import ssl
import time
import unicodedata
from urllib.request import urlopen

import truststore

from .common import ROOT, write_csv

BASE = "https://igod.gov.in"
# Use the system certificate store so Windows can retrieve missing intermediates.
TLS = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
LINK = re.compile(r'href="(https://igod\.gov\.in/[\w/]+/(?:categories|states|organizations))"', re.ASCII)
TITLE = re.compile(r'<(a|div)\b([^>]*class="search-title"[^>]*)>(.*?)</\1>', re.S)


def get(url):
    for attempt in range(1, 4):
        try:
            with urlopen(url, timeout=30, context=TLS) as response:
                html = response.read().decode("utf-8", errors="replace")
            time.sleep(0.15)
            return html
        except OSError:
            if attempt == 3:
                raise
            time.sleep(3 * attempt)


def clean(value):
    text = re.sub(r"<[^>]*>", "", value).replace("&amp;", "&")
    text = re.sub(r"&#0?39;", "'", text).replace("&quot;", '"')
    return " ".join(text.split())


def parse_rows(html):
    for chunk in html.split('class="search-row')[1:]:
        title = TITLE.search(chunk)
        if title:
            link = re.search(r'href="([^"]*)"', title[2])
            yield clean(title[3]), link[1] if link else ""


def visit(url, fetch):
    html = fetch(url)
    links, problems = LINK.findall(html), []
    if not url.endswith("/organizations"):
        return links, [], problems
    found = list(parse_rows(html))
    count_match = re.search(r"var count = '(\d+)'", html)
    count = int(count_match[1]) if count_match else len(found)
    # IGOD assembles the pagination path from quoted fragments in its script.
    js = re.search(r'url: "https://igod\.gov\.in"(.*?)start', html, re.S)
    if count > 25:
        try:
            path = "".join(re.findall(r"'([^']*)'", js[1])) if js else ""
            if not path.startswith("/"):
                raise ValueError("Missing pagination URL")
            for start in range(25, count, 5):
                more = f"{BASE}{path}{start}/{min(5, count - start)}"
                found.extend(parse_rows(fetch(more)))
        except Exception as exc:
            problems.append(f"{url} (load more): {exc}")
    if len(found) != count:
        problems.append(f"{url}: got {len(found)} of {count}")
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    if not title:
        raise ValueError("Missing listing title")
    crumbs = clean(title[1]).split(" : ")[1:]
    state = crumbs[-2] if re.search(r"/[A-Z]{2}/\w+/organizations$", url) else ""
    category = " > ".join(c for c in crumbs if c != state)
    return links, [(name, category, state, link, url) for name, link in found], problems


def sort_key(row):
    text = row[1] + row[2] + row[0]
    return unicodedata.normalize("NFD", text.casefold()), text


def crawl(root=ROOT, fetch=get):
    queue = deque([BASE + "/categories"])
    seen, rows, problems, pending = set(queue), {}, [], {}
    done = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        while queue or pending:
            while queue and len(pending) < 3:
                url = queue.popleft()
                pending[pool.submit(visit, url, fetch)] = url
            completed, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in completed:
                url = pending.pop(future)
                done += 1
                try:
                    links, found, warnings = future.result()
                except Exception as exc:
                    problems.append(f"{url}: {exc}")
                    continue
                problems.extend(warnings)
                for link in links:
                    if link not in seen:
                        seen.add(link)
                        queue.append(link)
                for row in found:
                    key = row[0], row[3]
                    if key not in rows or (row[2] and not rows[key][2]):
                        rows[key] = row
                if done % 50 == 0:
                    print(f"{done} pages, {len(rows)} rows, {len(queue)} queued")

    if not rows:
        raise RuntimeError("No listings found. Existing files retained. " + "; ".join(problems))
    header = ["Name", "Category", "State", "Website", "IGOD page"]
    ordered = sorted(rows.values(), key=sort_key)
    schemes = [row for row in ordered if "Schemes" in row[1]]
    for name, entries in [("websites", ordered), ("schemes", schemes)]:
        write_csv(root / f"data/igod-{name}.csv", header, entries, quote_header=False)
    print(f"done: {len(rows)} rows, {sum(bool(r[3]) for r in ordered)} with a website, "
          f"{done} listing pages")
    print(f"{len(problems)} problems:\n" + "\n".join(problems) if problems else "no problems")


if __name__ == "__main__":
    crawl()

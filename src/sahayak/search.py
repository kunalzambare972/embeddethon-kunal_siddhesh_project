"""Service ranking, geographic overrides, and directory suggestions."""

import re

import faiss
import numpy as np

from .common import BATCH, ROOT, Embeddings, read_json, write_json
from .directory import CODES, Directory, csv_region
from .indexes import MARGIN, cached_index, exact_scores
from .links import documents, read_links

INSTRUCTION = "Retrieve text based on user query"
MIN, SURE, GAP = 0.61, 0.68, 0.05
MAX_RESULTS = 7  # Previous maximum: three services, two state and two national links.

# Preserve the JavaScript order and ASCII word boundaries. City names win.
_PLACES = [
    ("MH/Mumbai", r"mumbai|मुंबई|\bBMC\b"), ("MH/Pune", r"\bpune\b|पुणे"),
    ("UP/Lucknow", "lucknow|लखनऊ"), ("RJ/Jaipur", "jaipur|जयपुर"),
    ("GJ/Ahmedabad", "ahmedabad|अहमदाबाद|અમદાવાદ"),
    ("KA/Bengaluru", "bengaluru|bangalore|बेंगलुरु|ಬೆಂಗಳೂರು"),
    ("TN/Chennai", "chennai|चेन्नई|சென்னை"),
    ("MH", "maharashtra|महाराष्ट्र|nagpur|नागपूर"),
    ("UP", r"(?-i:\bUP\b|[Uu]ttar [Pp]radesh|उत्तर प्रदेश|यूपी)"),
    ("RJ", "rajasthan|राजस्थान"), ("GJ", "gujarat|गुजरात|ગુજરાત"),
    ("KA", "karnataka|कर्नाटक|ಕರ್ನಾಟಕ"), ("TN", "tamil ?nadu|तमिलनाडु|தமிழ்நாடு"),
    ("DL", r"\bdelhi\b|दिल्ली"), ("KL", "കേരള|केरल"), ("WB", "পশ্চিমবঙ্গ|kolkata"),
    ("PB", "ਪੰਜਾਬ"), ("TS", "తెలంగాణ|hyderabad"), ("AP", "ఆంధ్ర"),
    ("BR", "बिहार"), ("MP", "मध्य प्रदेश"),
    *((code, rf"\b{re.escape(name)}\b") for name, code in CODES.items()),
]
NAMED_PLACES = [(place, re.compile(pattern, re.I | re.ASCII)) for place, pattern in _PLACES]
VILLAGE = re.compile(
    r"gram ?panchayat|(?a:\bvillage\b|\bgaon\b|\bgaav\b)|"
    r"(^|\s)(गांव|गाँव|गाव|ग्राम)|ગામ|கிராம|గ్రామ|ಗ್ರಾಮ|ഗ്രാമ|গ্রাম|ਪਿੰਡ", re.I,
)


def resolve_place(question, region):
    place = next((p for p, pattern in NAMED_PLACES if pattern.search(question)), region)
    if VILLAGE.search(question):
        return place.partition("/")[0] + "/Village"
    return place


def pick(ranked):
    if not ranked or ranked[0]["score"] < MIN:
        return []
    second = ranked[1]["score"] if len(ranked) > 1 else 0
    if ranked[0]["score"] >= SURE and ranked[0]["score"] - second >= GAP:
        return ranked[:1]
    return [r for r in ranked[:3] if r["score"] >= MIN]


def by_place(ranked, region):
    if not ranked:
        return dict(checked=[], ranked=[])
    state, _, place = region.partition("/")

    def fits(card):
        if card.get("village") and place and place != "Village":
            return False
        if not card.get("region"):
            return True
        card_state, _, city = card["region"].partition("/")
        return (not state or card_state == state) and (not city or not place or city == place)

    local = [card for card in ranked if fits(card)]
    if not state:
        shown = pick(local)
        return dict(checked=shown, ranked=local, askPlace=bool(shown and shown[0].get("region")))

    best = ranked[0]
    if not fits(best):
        kind = best.get("kind")
        alternatives = [c for c in local if kind and c.get("kind") == kind
                        and (c.get("region") or c.get("village"))]
        if alternatives:
            same = next((c for c in alternatives if c.get("region")), alternatives[0])
            local = [dict(same, score=best["score"])] + [c for c in local if c is not same]
        elif best["score"] >= MIN and (
            not local or best["score"] - local[0]["score"] >= GAP or local[0]["score"] < SURE
        ):
            return dict(checked=[], ranked=local, missing=True)
    return dict(checked=pick(local), ranked=local)


def load_vectors(path, phrases, embed, extra=None):
    try:
        cache = dict(read_json(path))
    except (FileNotFoundError, ValueError, TypeError):
        cache = {}
    extra = extra or {}
    missing = [p for p in dict.fromkeys(phrases) if p not in cache and p not in extra]
    for start in range(0, len(missing), BATCH):
        batch = missing[start:start + BATCH]
        cache.update(zip(batch, embed(batch), strict=True))
        write_json(path, list(cache.items()))
    return np.asarray([extra[p] if p in extra else cache[p] for p in phrases], dtype=np.float32)


def split_links(root):
    """Use CSV membership and status, enriching known services with the original translations."""
    catalogue_path = root / "catalogue.json"
    if not (root / "all-links.csv").exists():
        return read_json(catalogue_path), None
    catalogue = read_json(catalogue_path) if catalogue_path.exists() else []
    known = {(s["en"], s["url"]): s for s in catalogue}
    services, directory = [], []
    for row in read_links(root):
        service = known.get((row["name"], row["url"]))
        if service is None:
            directory.append(row)
            continue
        card = {k: v for k, v in service.items() if k not in ("region", "kind", "village")}
        if region := csv_region(row["location"]):
            card["region"] = region
        if row["location"].endswith(" (village)"):
            card["village"] = True
        if row["kind"]:
            card["kind"] = row["kind"]
        card.update(query=row["query"], verified=row["verified"])
        services.append(card)
    return services, directory


class Search:
    def __init__(self, root=ROOT, embed=None):
        self.embed = embed or Embeddings()
        self.catalogue, links = split_links(root)
        self.directory = Directory(root, links, self.embed)
        translated = read_json(root / "names.json") if self.catalogue else {}
        self.cards, self.spans, phrases = [], [], []
        self.unverified = set()
        queries = []
        for service in self.catalogue:
            name = service["en"]
            if not service.get("verified", True):
                self.unverified.add((name, service["url"]))
            names = {"en": name, "mr": service["mr"]}
            names.update(zip(translated["_order"], translated[name], strict=True))
            card = {k: service[k] for k in ("en", "url", "tip", "region", "kind", "village")
                    if k in service}
            self.cards.append(dict(names=names, **card))
            start = len(phrases)
            phrases.extend(names.values())
            phrases.extend(service["ask"])
            if service.get("query") and service["query"] not in phrases[start:]:
                queries.append(service["query"])
                phrases.append(service["query"])
            self.spans.append(slice(start, len(phrases)))
        if not phrases:
            return
        # Shared translations count once per occurrence when ranking, but only
        # need one physical vector in the index.
        unique = list(dict.fromkeys(phrases))
        positions = {text: i for i, text in enumerate(unique)}
        self.phrase_ids = np.array([positions[text] for text in phrases])
        cache = root / "cache.json"

        def vectors():
            extra = documents(root, queries, self.embed)
            return load_vectors(cache, unique, self.embed, extra)

        sources = [root / "catalogue.json", root / "names.json", cache, root / "all-links.csv"]
        self.index = cached_index(root, "services", sources, len(unique), vectors)

    def rank_services(self, vector):
        if not self.cards:
            return []
        # All services must remain eligible for regional substitution. A global
        # top-k shortlist could drop all phrasings of the user's local provider.
        q = np.asarray(vector, dtype=np.float32).reshape(1, -1)
        distances, ids = self.index.search(q, self.index.ntotal)
        scores = np.empty(self.index.ntotal, dtype=np.float32)
        scores[ids[0]] = distances[0]
        scores = scores[self.phrase_ids]

        # Refine the top three per card, including any close ties, so the
        # 0.61/0.68 cutoffs and 0.05 gap use the original scoring precision.
        candidates = []
        for span in self.spans:
            group = scores[span]
            cutoff = sorted(group.tolist(), reverse=True)[min(3, len(group)) - 1]
            candidates.append(self.phrase_ids[span][group >= cutoff - MARGIN])
        selected = np.unique(np.concatenate(candidates))
        refined = np.empty(self.index.ntotal, dtype=np.float64)
        refined[selected] = exact_scores(self.index, selected, vector)
        ranked = []
        for card, group_ids in zip(self.cards, candidates):
            top = sorted(refined[group_ids].tolist(), reverse=True)[:3]
            ranked.append(dict(card, score=sum(top) / 3))
        ranked.sort(key=lambda c: -c["score"])
        return ranked

    def search(self, question, region=""):
        vector, = self.embed([question], INSTRUCTION)
        # Waitress handles parallel requests. Each worker searches one query at
        # a time, so avoid spinning up a second pool for each FAISS operation.
        faiss.omp_set_num_threads(1)
        ranked = self.rank_services(vector)
        place = resolve_place(question, region)
        result = by_place(ranked, place)
        hits = self.directory.search(vector, place)
        # Keep the original confidence rule for service-only searches. When
        # both indexes compete, apply the limit once, after the global sort.
        services = result["checked"]
        if hits and not result.get("missing"):
            services = [c for c in result["ranked"] if c["score"] >= MIN]
        candidates = [
            dict(c, verified=(c["en"], c["url"]) not in self.unverified)
            for c in services
        ]
        candidates.extend(dict(hit, en=hit["title"]) for hit in hits)
        candidates.sort(key=lambda c: -c["score"])
        results, seen = [], set()
        for card in candidates:
            if card["url"] in seen:
                continue
            seen.add(card["url"])
            results.append(card)
            if len(results) == MAX_RESULTS:
                break

        if results:
            result.pop("missing", None)
            if "askPlace" in result:
                result["askPlace"] = bool(results[0].get("region"))
        # Older clients still use the separate lists. Neither list controls rank.
        result.update(results=results, ranked=results,
                      checked=[c for c in results if c["verified"]],
                      directory=[c for c in results if not c["verified"]])
        return result

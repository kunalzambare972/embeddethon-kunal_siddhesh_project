"""Offline regression tests. No API calls or writes to the project data."""

import csv
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import numpy as np
import requests

from .common import ROOT, Embeddings, read_json, write_csv, write_json
from .crawl_igod import BASE, crawl, visit
from .directory import DIM, Directory, build, read_sites
from .eval import evaluate
from .export import export
from .links import FIELDS
from .search import INSTRUCTION, Search, by_place, load_vectors, pick, resolve_place
from .server import create_app


class MatchingTests(unittest.TestCase):
    def test_thresholds(self):
        def scores(*values):
            return [r["score"] for r in pick([{"score": s} for s in values])]

        self.assertEqual(scores(), [])
        self.assertEqual(scores(.609), [])
        self.assertEqual(scores(.68, .62), [.68])
        self.assertEqual(scores(.67, .61), [.67, .61])
        self.assertEqual(scores(.80, .79, .62, .61), [.80, .79, .62])

    def test_places(self):
        for query, expected in [
            ("BMC tax", "MH/Mumbai"), ("pune gram panchayat", "MH/Village"),
            ("ગુજરાત", "GJ"), ("ಬೆಂಗಳೂರು", "KA/Bengaluru"), ("சென்னை", "TN/Chennai"),
            ("കേരള", "KL"), ("पुणे", "MH/Pune"), ("उत्तर प्रदेश", "UP"),
            ("পশ্চিমবঙ্গ", "WB"), ("ਪੰਜਾਬ", "PB"), ("తెలంగాణ", "TS"),
            ("look up a parcel", "AP"), ("bill UP", "UP"), ("govt of Assam", "AS"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(resolve_place(query, "AP"), expected)
        self.assertEqual(resolve_place("gaon", ""), "/Village")

    def test_fallback_and_missing(self):
        best = dict(region="MH/Mumbai", score=.85, kind="property")
        local = dict(region="KA/Bengaluru", score=.4, kind="property")
        village = dict(village=True, score=.35, kind="property")
        national = dict(score=.3)
        cards = [best, local, village, national]
        self.assertTrue(by_place(cards, "")["askPlace"])
        self.assertTrue(by_place(cards, "BR/Patna")["missing"])
        self.assertEqual(by_place(cards, "BR")["checked"], [dict(village, score=.85)])
        self.assertEqual(by_place(cards, "KA/Bengaluru")["checked"], [dict(local, score=.85)])
        self.assertEqual(by_place(cards, "KA/Village")["checked"], [dict(village, score=.85)])
        self.assertEqual(local["score"], .4)

    def test_cache_batches_and_reuse(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "cache.json"
            mock = Mock(side_effect=lambda texts: [[int(t)] for t in texts])
            phrases = list(map(str, range(34))) + ["1"]
            first = load_vectors(file, phrases, mock)
            again = load_vectors(file, phrases, mock)
            self.assertEqual([len(c.args[0]) for c in mock.call_args_list], [32, 2])
            np.testing.assert_equal(first, again)
            self.assertEqual(again[-1, 0], 1)

    @patch("src.sahayak.common.time.sleep")
    @patch("src.sahayak.common.requests.post")
    def test_embedding_protocol(self, post, sleep):
        with patch.dict("os.environ", PARAM_API_KEY="test", PARAM_API_URL="https://example.test"):
            client = Embeddings()
        response = Mock()
        response.json.return_value = {"data": [{"embedding": [1.0]}]}
        post.side_effect = [requests.Timeout(), response, response]
        self.assertEqual(client(["question"], INSTRUCTION), [[1.0]])
        sleep.assert_called_once_with(2)
        self.assertEqual(post.call_args.kwargs["json"], dict(
            model="param2-embedding", input=["question"], instruction=INSTRUCTION))
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test")
        client(["site"], indexing=True)
        self.assertNotIn("instruction", post.call_args.kwargs["json"])
        self.assertEqual(post.call_args.kwargs["timeout"], 90)


class DirectoryTests(unittest.TestCase):
    def test_state_ranges_and_changed_source(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            rows = [dict(name=state or "India", state=state, url=f"https://site/{i}")
                    for i, state in enumerate(["MH", "", "KA"])]
            write_json(root / "directory.json", rows)
            data = np.zeros((3, 512), dtype="<f4")
            data[:, 0] = 1
            data.tofile(root / "directory.bin")
            q = data[0].copy()
            first = Directory(root)
            self.assertEqual([r["title"] for r in first.search(q, "KA")], ["KA", "India"])
            self.assertEqual([r["title"] for r in first.search(q, "")], ["India"])
            data[2, 0] = -1
            data.tofile(root / "directory.bin")
            updated = Directory(root)
            self.assertEqual([r["title"] for r in updated.search(q, "KA")], ["India"])
            self.assertEqual([r["title"] for r in updated.search(q, "MH")], ["MH", "India"])

    def test_import_matches_existing_index(self):
        if not (ROOT / "directory.json").exists():
            self.skipTest("No saved index")
        self.assertEqual(list(read_sites(ROOT)), read_json(ROOT / "directory.json"))

    def test_index_sizes_and_deduplication(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data").mkdir()
            (root / "data/igod-schemes.csv").write_text(
                "Name,Category,State,Website\nA-B,Local,Maharashtra,https://a\n",
                encoding="utf-8")
            (root / "data/igod-websites.csv").write_text(
                "Name,Category,State,Website\nA-B,Local,Maharashtra,https://a\n"
                "A B,(Central),Delhi,https://b\nC,Local,Gujarat,https://c\n"
                "D,(Central),Delhi,https://d\nE,(Central),Delhi,https://e\n"
                "F,(Central),Delhi,https://f\nInvalid,Local,Gujarat,ftp://invalid\n",
                encoding="utf-8")
            vector = np.ones(DIM)
            embed = Mock(side_effect=lambda texts, indexing: [vector] * len(texts))
            build(root, embed)
            embed.assert_called_once_with(["A-B, Maharashtra", "A B", "C, Gujarat", "D", "E", "F"],
                                          indexing=True)
            for width in (DIM, 512):
                if width == 512:
                    legacy = np.full((6, 512), 512 ** -.5, dtype="<f4")
                    legacy.tofile(root / "directory.bin")
                index = Directory(root)
                self.assertEqual(index.dim, width)
                hits = index.search(vector, "MH/Mumbai")
                self.assertEqual([h["title"] for h in hits], ["A-B", "D", "E", "F"])
                self.assertEqual([h["title"] for h in index.search(vector, "")], ["A B", "D", "E", "F"])
            (root / "directory.bin").write_bytes(b"truncated")
            with self.assertRaises(ValueError):
                Directory(root)

    def test_crawler_pagination_and_csv(self):
        url = BASE + "/sg/MH/ABC/organizations"
        row = '<div class="search-row"><a class="search-title" href="https://a">=A &amp; B</a>'
        listing = ('<title>IGOD : State : Maharashtra : Schemes</title>'
                   "var count = '26'; " + 'url: "https://igod.gov.in" + \'/page/\' + start' + row * 25)
        pages = {BASE + "/categories": f'<a href="{url}">', url: listing,
                 BASE + "/page/25/1": row}
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data").mkdir()
            crawl(root, pages.__getitem__)
            with (root / "data/igod-schemes.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(list(csv.reader(f))[1:], [
                    ["'=A & B", "State > Schemes", "Maharashtra", "https://a", url]])
        del pages[BASE + "/page/25/1"]
        _, found, problems = visit(url, pages.__getitem__)
        self.assertEqual(len(found), 25)
        self.assertIn("got 25 of 26", problems[-1])


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_json(self.root / "catalogue.json", [
            dict(en="Service", mr="सेवा", url="https://a", ask=["one", "two"], tip="Help")])
        write_json(self.root / "names.json", {"_order": ["hi"], "Service": ["सुविधा"]})
        write_json(self.root / "directory.json", [
            dict(name="Site", state="", label="", url="https://a")])
        self.vector = np.zeros(DIM)
        self.vector[0] = 1
        # Same URL as the catalogue card but a lower similarity score.
        site = .75 * self.vector + np.sqrt(1 - .75**2) * np.roll(self.vector, 1)
        site.astype("<f4").tofile(self.root / "directory.bin")
        self.embed = Mock(return_value=[
            (self.vector * value).tolist() for value in (.8, .1, .7, .95, .2)])
        self.engine = Search(self.root, self.embed)
        self.embed.return_value = [self.vector]
        self.client = create_app(self.engine).test_client()

    def test_csv_status_query_and_state(self):
        # Only the query matches eCabinet, only the name matches e-Gazette.
        ap = "Andhra Pradesh"
        cabinet = ["checked list", "eCabinet", "read cabinet papers", "https://cabinet", ap, ""]
        gazette = ["government directory (not checked)", "e-Gazette", "gazette",
                   "https://gazette", ap, ""]
        path = self.root / "all-links.csv"
        write_csv(path, FIELDS, [cabinet, gazette])
        hit = self.vector
        other = np.roll(hit, 1)
        data = np.array([hit, other], dtype="<f4")
        data.tofile(self.root / "directory.bin")
        # Deliberately reverse the row order in the legacy index.
        write_json(self.root / "directory.json", [
            dict(name=row[1], state="AP", label=ap, url=row[3]) for row in (gazette, cabinet)])

        def embed(texts, instruction=None, **kwargs):
            if instruction:
                return [hit]
            self.assertEqual(set(texts), {"read cabinet papers", "gazette"})
            return [hit if t == "read cabinet papers" else other for t in texts]

        engine = Search(self.root, embed)
        client = create_app(engine).test_client()
        response = client.post("/api/search", json={"q": "papers", "region": "AP"}).json
        self.assertEqual([c["en"] for c in response["checked"]], ["eCabinet"])
        self.assertEqual([c["title"] for c in response["directory"]], ["e-Gazette"])
        self.assertEqual(engine.search("papers", "MH")["checked"], [])
        self.assertEqual(engine.search("papers", "MH")["directory"], [])
        self.assertEqual(engine.search("papers in Andhra Pradesh", "MH")["checked"][0]["state"], "AP")

        # Status-only changes, row removal and reordering need no model calls.
        cabinet[0] = "government directory (not checked)"
        write_csv(path, FIELDS, [cabinet])
        cached = Mock(return_value=[hit])
        updated = Search(self.root, cached)
        cached.assert_not_called()
        result = updated.search("papers", "AP")
        self.assertEqual(result["checked"], [])
        self.assertEqual([c["title"] for c in result["directory"]], ["eCabinet"])

    def test_csv_curated_translations_and_status(self):
        path = self.root / "all-links.csv"
        service = ["checked list", "Service", "new phrase", "https://a", "MH/Mumbai", "water"]
        write_csv(path, FIELDS, [service])
        engine = Search(self.root, self.embed)
        card, = engine.search("new phrase", "MH/Mumbai")["checked"]
        self.assertEqual(card["names"]["hi"], "सुविधा")
        self.assertEqual(card["tip"], "Help")
        self.assertEqual(card["kind"], "water")
        self.assertAlmostEqual(card["score"], (1 + .95 + .8) / 3)
        self.assertEqual(engine.search("new phrase", "AP")["checked"], [])
        service[0] = "government directory (not checked)"
        write_csv(path, FIELDS, [service])
        result = Search(self.root, self.embed).search("new phrase", "MH/Mumbai")
        self.assertEqual(result["checked"], [])
        self.assertEqual(result["directory"][0]["en"], "Service")

    def test_csv_new_entry_query_edit_and_duplicate_match(self):
        root = self.root / "csv-only"
        root.mkdir()
        path = root / "all-links.csv"
        row = ["checked list", "New", "new phrase", "https://new", "All India", ""]
        write_csv(path, FIELDS, [row])
        embed = Mock(side_effect=lambda texts, *args, **kw: [self.vector] * len(texts))
        result = Search(root, embed).search("test")
        self.assertEqual([c["url"] for c in result["checked"]], ["https://new"])
        self.assertEqual(result["directory"], [])
        embed.reset_mock()
        row[2] = "revised phrase"
        write_csv(path, FIELDS, [row])
        Search(root, embed)
        embed.assert_called_once_with(["revised phrase"], indexing=True)

    def test_csv_invalid_header_or_url_fails_before_embedding(self):
        path = self.root / "all-links.csv"
        self.embed.reset_mock()
        write_csv(path, ["Source", "Name"], [])
        with self.assertRaisesRegex(ValueError, "Search query"):
            Search(self.root, self.embed)
        write_csv(path, FIELDS, [
            ["checked list", "Bad URL", "phrase", "javascript:alert(1)", "All India", ""]])
        with self.assertRaisesRegex(ValueError, "row 2"):
            Search(self.root, self.embed)
        self.embed.assert_not_called()

    def test_persistent_indexes_and_recovery(self):
        folder = self.root / ".faiss"
        for name in ["services.faiss", "directory.faiss"]:
            self.assertTrue((folder / name).is_file())
        with patch("src.sahayak.indexes.faiss.write_index") as writer, \
                patch("src.sahayak.search.load_vectors") as loader:
            again = Search(self.root, self.embed)
            writer.assert_not_called()
            loader.assert_not_called()
        self.assertEqual(again.search("q"), self.engine.search("q"))
        (folder / "services.faiss").write_bytes(b"broken")
        repaired = Search(self.root, self.embed)
        self.assertEqual(repaired.search("q"), self.engine.search("q"))

    def test_repeated_phrases_and_changed_catalogue(self):
        path = self.root / "catalogue.json"
        services = read_json(path)
        services[0]["ask"] = ["one", "one", "one"]
        write_json(path, services)
        engine = Search(self.root, self.embed)
        self.assertEqual(engine.index.ntotal, 4)
        self.assertAlmostEqual(engine.search("q")["checked"][0]["score"], .95)

    def test_global_order_across_indexes_and_statuses(self):
        self.engine.rank_services = Mock(return_value=[
            dict(en="Other state", url="https://other", region="MH", score=.84),
            dict(en="Crop insurance", url="https://crop", score=.83),
            dict(en="Soil health", url="https://soil", score=.72),
        ])
        self.engine.directory.search = Mock(return_value=[
            dict(title="Seed distribution", url="https://seed", state="AP", score=.94, verified=True),
            dict(title="Seed tracing", url="https://trace", state="", score=.88, verified=False),
            dict(title="Agriculture", url="https://agri", state="AP", score=.76, verified=True),
        ])
        response = self.client.post("/api/search", json={"q": "seeds", "region": "AP"}).json
        self.assertEqual([r["en"] for r in response["results"]],
                         ["Seed distribution", "Seed tracing", "Crop insurance", "Agriculture", "Soil health"])
        self.assertEqual([r["verified"] for r in response["results"]], [True, False, True, True, True])
        self.assertEqual(response["checked"][0]["en"], "Seed distribution")
        self.assertEqual(response["directory"][0]["title"], "Seed tracing")
        self.engine.directory.search.assert_called_once_with(self.vector, "AP")

    def test_unchecked_can_lead_and_strongest_duplicate_wins(self):
        self.engine.directory.search = Mock(return_value=[
            dict(title="Better match", url="https://a", state="", score=.99, verified=False),
            dict(title="Another site", url="https://b", state="", score=.88, verified=True),
        ])
        result = self.engine.search("test")
        self.assertEqual([r["score"] for r in result["ranked"]], [.99, .88])
        self.assertFalse(result["results"][0]["verified"])
        self.assertEqual(len(result["checked"]), 1)

    def test_ui_and_response(self):
        for url, file in [("/", "public/index.html"), ("/widget.js", "extension/widget.js")]:
            self.assertEqual(self.client.get(url).data, (ROOT / file).read_bytes())
        response = self.client.post("/api/search", json={"q": " test ", "region": "bad"})
        self.embed.assert_called_with(["test"], INSTRUCTION)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json), {"results", "checked", "directory", "askPlace"})
        self.assertFalse(response.json["askPlace"])
        self.assertEqual(response.json["directory"], [])
        card, = response.json["checked"]
        self.assertAlmostEqual(card["score"], (.8 + .7 + .95) / 3)
        self.assertEqual(card["names"]["hi"], "सुविधा")
        self.assertNotIn("kind", card)

    def test_api_errors(self):
        url = "/api/search"
        for query in (None, 42, "  ", "x" * 301, "😀" * 151):
            self.assertEqual(self.client.post(url, json={"q": query}).status_code, 400)
        self.assertEqual(self.client.post(url, json={"q": "x" * 2000}).status_code, 413)
        self.assertEqual(self.client.post(url, data="{}").status_code, 404)
        self.assertEqual(self.client.options(url).status_code, 404)
        self.assertEqual(self.client.get("/.env").status_code, 404)
        self.embed.side_effect = RuntimeError("secret")
        with self.assertLogs("src.sahayak.server", level="ERROR"):
            response = self.client.post(url, json={"q": "query"})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json, {"error": "Search failed. Please try again."})

    def test_export_and_evaluation(self):
        out = self.root / "links.csv"
        export(out, self.root)
        self.assertTrue(out.read_bytes().startswith(b'\xef\xbb\xbf"Source"'))
        self.assertIn(b"\r\n", out.read_bytes())
        with out.open(encoding="utf-8-sig") as f:
            self.assertEqual(list(csv.reader(f))[1][2], "सेवा")
        self.embed.side_effect = [[self.vector], [-self.vector]]
        with redirect_stdout(StringIO()) as log:
            evaluate(self.engine, [("first", "Serv"), ("other", None)], "MH/Mumbai")
        self.assertEqual(log.getvalue().count("1/1"), 3)


if __name__ == "__main__":
    unittest.main()


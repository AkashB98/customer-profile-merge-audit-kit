import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from merge_audit.generate import build_dataset, write_dataset
from merge_audit.match import match
from merge_audit.report import run, to_markdown, DEFAULT_CONFIG
from merge_audit.survivorship import pick

class TestData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources, cls.truth = build_dataset(42)
        cls.records = [r for rows in cls.sources.values() for r in rows]
        cls.tmp = tempfile.mkdtemp(); write_dataset(cls.tmp)
        (Path(cls.tmp)/"survivorship.json").write_text(json.dumps(DEFAULT_CONFIG, indent=2, sort_keys=True))
        cls.result = run(cls.tmp)
    def test_people_count_in_range(self):
        self.assertTrue(30 <= len(self.truth["people"]) <= 50)
    def test_eight_defects_planted(self):
        self.assertEqual(len(self.truth["defects"]), 8)
    def test_three_sources(self):
        self.assertEqual(set(self.sources), {"crm","billing","web"})
        for rows in self.sources.values(): self.assertTrue(rows)
    def test_no_real_data_markers(self):
        blob = json.dumps(self.records)
        for bad in ("gmail.com","yahoo.com","hotmail.com"): self.assertNotIn(bad, blob)
    def test_deterministic(self):
        s2, t2 = build_dataset(42)
        self.assertEqual(json.dumps(self.sources, sort_keys=True), json.dumps(s2, sort_keys=True))

class TestMatch(unittest.TestCase):
    def test_only_two_rules(self):
        sources, truth = build_dataset(42)
        records = [r for rows in sources.values() for r in rows]
        _, edges = match(records)
        self.assertLessEqual({e["rule"] for e in edges}, {"exact-email","declared-key"})
    def test_email_rule(self):
        recs = [{"record_id":"A","email":"x@example.com","declared_key":""},
                {"record_id":"B","email":"X@example.com","declared_key":""},
                {"record_id":"C","email":"y@example.com","declared_key":""}]
        clusters, _ = match(recs); self.assertIn(["A","B"], clusters); self.assertIn(["C"], clusters)
    def test_no_fuzzy_name_match(self):
        recs = [{"record_id":"A","email":"a@example.com","declared_key":"","full_name":"Sam Lee"},
                {"record_id":"B","email":"b@example.com","declared_key":"","full_name":"Sam Lee"}]
        clusters, _ = match(recs); self.assertEqual(len(clusters), 2)

class TestSurvivorship(unittest.TestCase):
    def test_most_recent(self):
        recs = [{"record_id":"A","source":"crm","address":"old","updated_at":"2024-01-01","full_name":"x","email":"e","phone":"p","dob":"d"},
                {"record_id":"B","source":"web","address":"new","updated_at":"2025-01-01","full_name":"x","email":"e","phone":"p","dob":"d"}]
        self.assertEqual(pick(recs,"address","most-recent",["crm","web"])["value"], "new")
    def test_source_priority(self):
        recs = [{"record_id":"A","source":"web","full_name":"Web Name","updated_at":"2025-01-01","email":"e","address":"a","phone":"p","dob":"d"},
                {"record_id":"B","source":"crm","full_name":"CRM Name","updated_at":"2020-01-01","email":"e","address":"a","phone":"p","dob":"d"}]
        got = pick(recs,"full_name","source-priority",["crm","web"])
        self.assertEqual(got["value"], "CRM Name"); self.assertEqual(got["rule"], "source-priority")

class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(); write_dataset(cls.tmp)
        (Path(cls.tmp)/"survivorship.json").write_text(json.dumps(DEFAULT_CONFIG, indent=2, sort_keys=True))
        cls.result = run(cls.tmp)
    def test_false_merge_named(self):
        names = [n for fm in self.result["false_merges"] for n in fm["names"]]
        self.assertIn("Maya Patel", names); self.assertIn("Rohan Patel", names)
    def test_exactly_one_false_merge_cluster(self):
        self.assertEqual(len(self.result["false_merges"]), 1)
    def test_missed_merges_named(self):
        names = {m["person"] for m in self.result["missed_merges"]}
        self.assertEqual(names, {"Samir Khan","Grace Liu","Tomas Rivera"})
    def test_stale_address_names_rule(self):
        stale = [x for x in self.result["survivorship_issues"] if x["kind"]=="stale_address"]
        self.assertEqual({x["person"] for x in stale}, {"Elena Ruiz","Nina Brooks"})
        for x in stale: self.assertEqual(x["causing_rule"], "most-recent")
    def test_stale_phone_and_name(self):
        kinds = {(x["person"], x["kind"]) for x in self.result["survivorship_issues"]}
        self.assertIn(("David Osei","stale_phone"), kinds); self.assertIn(("Priya Nair","wrong_name"), kinds)
    def test_split_recommended_not_executed(self):
        self.assertEqual(len(self.result["split_recommendations"]), 1)
        sp = self.result["split_recommendations"][0]
        self.assertFalse(sp["executed"]); self.assertEqual(sp["action"], "RECOMMEND_SPLIT")
        self.assertTrue(sp["provenance_trail"])
    def test_provenance_complete(self):
        for g in self.result["golden"]:
            for f, a in g["attributes"].items():
                if a["value"]: self.assertIsNotNone(a["source_record_id"]); self.assertTrue(a["rule"])
            self.assertTrue(g["member_record_ids"])
    def test_scores_below_perfect_but_high(self):
        s = self.result["scores"]
        self.assertLess(s["precision"], 1.0); self.assertLess(s["recall"], 1.0)
        self.assertGreater(s["precision"], 0.8); self.assertGreater(s["recall"], 0.8)
    def test_markdown_names_false_merge(self):
        md = to_markdown(self.result)
        self.assertIn("Maya Patel", md); self.assertIn("RECOMMEND_SPLIT", md); self.assertIn("most-recent", md)

if __name__ == "__main__": unittest.main()

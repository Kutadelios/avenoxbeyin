"""Offline regression cases for the synthetic run."""
import json
import unittest

import demo
import gates
import research
import sampler


class Example(unittest.TestCase):
    def test_real_review_sequence(self):
        data = demo.run()
        report = data["research"]
        phases = report["independence"]
        self.assertTrue(phases["verified"])
        self.assertLess(max(phases["researcher_a_independent_complete_seq"],
                            phases["researcher_b_independent_complete_seq"]),
                        phases["peer_review_start_seq"])
        self.assertFalse(report["errors"])
        self.assertEqual(report["scope"]["discovered_doc_ids"], ["doc-mini"])
        self.assertNotIn("mini", data["seed"])
        self.assertTrue(data["sampling"]["channels"]["blind"]["selected_ids"])
        self.assertEqual(report["evidence_refs"]["mini"]["score"], 0.01)
        used = [e["tool"] for e in data["events"] if e["event"] == "tool_call"]
        self.assertEqual(used, ["search", "read"])

    def test_scoped_draft_and_rejection(self):
        data = demo.run()
        self.assertEqual(data["checks"][0]["status"], "ready")
        self.assertEqual(data["card"]["scope"], "Full-size shelves only")
        self.assertIn("mini", data["card"]["counter_ids"])
        self.assertIn("status: draft", data["draft"])
        self.assertIn("activation: manual", data["draft"])
        self.assertIn("miniature", data["draft"])
        self.assertEqual(data["research"]["rejected"][0]["reviews"][0]["verdict"], "reject")
        self.assertEqual(json.loads(json.dumps(data)), data)

    def test_overlapping_successes(self):
        left = dict(doc_id="book", text="Shelf A. Done.", start=1, end=2)
        right = dict(doc_id="book", text="Done.", start=2, end=2)
        self.assertEqual(gates.independent({"x": left, "y": right}, ["x", "y"]), 1)

    def test_same_event_not_two_successes(self):
        data = demo.run()
        refs = {n[0]: dict(demo.row(n), event="one") for n in demo.NOTES + [demo.EXTRA]}
        cards, checks = gates.eligible(data["research"], refs)
        self.assertFalse(cards)
        self.assertEqual(checks[0]["status"], "duplicate_or_derived")

    def test_no_prior_duplicate(self):
        data = demo.run()
        refs = {n[0]: demo.row(n) for n in demo.NOTES + [demo.EXTRA]}
        accepted, _ = gates.eligible(data["research"], refs)
        repeat, checks = gates.eligible(data["research"], refs, prior=[accepted[0][0]])
        self.assertFalse(repeat)
        self.assertEqual(checks[0]["status"], "duplicate")

    def test_no_ambient_model(self):
        with self.assertRaises(ValueError):
            research.run([], demo.archive, {}, lambda *a, **kw: None)
        self.assertEqual(demo.archive("read", dict(doc_id="unknown", start=1)),
                         {"error": "unavailable"})

    def test_fixed_day_repeatable(self):
        rows = [demo.row(n) for n in demo.NOTES]
        self.assertEqual(sampler.select(rows, demo.DAY), sampler.select(rows[::-1], demo.DAY))


if __name__ == "__main__":
    unittest.main()


import unittest

from unittest.mock import patch

from evidence_flow import local_search, words

class RankingTests(unittest.TestCase):
    def test_phrase_reranker_changes_order_of_matching_candidates(self):
        decoy = {"id": "A", "note": "Valve timing compares opening signals.", "locator": ""}
        exact = {"id": "B", "note": "Valve opening timing compares signals.", "locator": ""}
        index = [(row, words(row["note"])) for row in (decoy, exact)]
        with patch("evidence_flow.INDEX", index):
            self.assertEqual(local_search("valve opening", k=1, method="bm25")[0]["id"], "A")
            self.assertEqual(local_search("valve opening", k=1, method="phrase_rerank")[0]["id"], "B")
            self.assertEqual(local_search("unrelated zebra", method="phrase_rerank"), [])

    def test_timing_source_and_empty_query(self):
        for method in ("overlap", "bm25", "phrase_rerank"):
            with self.subTest(method=method):
                self.assertEqual(local_search("valve-event timing device",k=1,method=method)[0]["id"],
                                 "CTI-FDA-K252736")
                self.assertEqual(local_search("zebra ceramic",method=method),[])


import unittest

from evidence_flow import run_evidence, section_match
from fastapi.testclient import TestClient
from unittest.mock import patch
from web_app import app

PASSAGE = ("left ventricular ejection time (LVET), defined as the interval between "
           "aortic valve opening and closure events")
XML = ("<article><body><sec><title>Introduction</title><p>" +
       PASSAGE + "</p></sec></body></article>").encode()
PUBLIC = section_match(XML, "PMC123", "Test fixture")


class EvidenceTests(unittest.TestCase):
    def test_requires_full_passage(self):
        self.assertEqual(PUBLIC["locator"], "Introduction")
        self.assertIsNone(section_match(b"<article><title>LVET</title></article>", "PMC123", "Fixture"))

    def test_wrong_id_rejected(self):
        result = run_evidence("resident", search=lambda: ([PUBLIC], {}),
                              choose=lambda *_: "PMC999")
        self.assertIsNone(result["definition"])
        self.assertEqual(result["trace"][-1]["status"], "rejected invalid citation")

    def test_unavailable_web_keeps_case_and_skips_model(self):
        def down():
            raise OSError("fixture")
        def unused(*_):
            self.fail("Model must not run without a verified passage")
        result = run_evidence("patient", search=down, choose=unused)
        self.assertIn("not measured", result["case_status"])
        self.assertIsNone(result["selected"])
        self.assertEqual(result["trace"][1]["status"], "unavailable")

    def test_browser_keeps_measurement_and_literature_separate(self):
        result = run_evidence("resident", search=lambda: ([PUBLIC], {}),
                              choose=lambda *_: "PMC123")
        with patch("web_app.run_evidence", return_value=result):
            body = TestClient(app).get("/evidence?role=resident&case_id=HF-EF-B").text
        self.assertIn("Mechanical timing was not measured.", body)
        self.assertIn("Case B", body)
        self.assertIn(PASSAGE, body)
        self.assertIn("accepted evidence", body)


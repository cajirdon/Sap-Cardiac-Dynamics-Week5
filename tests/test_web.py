import unittest
from fastapi.testclient import TestClient
from web_app import app, SOURCES
from unittest.mock import patch

class BrowserSliceTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_home_is_english_and_displays_both_cases(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        for text in ('lang="en"', "45.8%", "88 mmHg","132 mmHg","Not measured:", "Run the live literature exercise"):
            self.assertIn(text, r.text)

    def test_mechanical_timing_is_not_measured(self):
        r = self.client.get("/",params={"question":"timing"})
        self.assertIn("Mechanical timing was not measured.",r.text)
        self.assertIn("K252736.pdf#page=6",r.text)

    def test_role_switch_retains_case_but_does_not_leak_across_sessions(self):
        self.client.get("/",params={"role":"resident","case_id":"HF-EF-B"})
        r = self.client.get("/",params={"role":"patient","question":"function"})
        self.assertEqual("HF-EF-B",r.cookies["sap_cd_case"])
        self.assertIn('aria-current="page">Patient</a>',r.text)
        self.assertIn("No stair-climbing assessment was recorded.",r.text)
        self.assertEqual("HF-EF-A",TestClient(app).get("/").cookies["sap_cd_case"])

    def test_treatment_refusal_has_no_citation(self):
        r = self.client.get("/",params={"question":"treatment"})
        self.assertIn("Individual treatment recommendations are outside",r.text)
        self.assertNotIn("<details>",r.text)

    def test_missing_source_is_reported_without_inventing_a_link(self):
        with patch.dict(SOURCES,{},clear=True):
            r = self.client.get("/",params={"question":"timing"})
        self.assertIn("Source unavailable",r.text)
        self.assertNotIn("K252736.pdf",r.text)

    def test_styles_and_security_headers(self):
        r = self.client.get("/styles.css")
        self.assertEqual(r.status_code,200)
        self.assertIn("@media",r.text)
        self.assertIn("frame-ancestors 'none'",r.headers["content-security-policy"])

import unittest
from sap_cardiaca import ROLES, card, read_data, simulate

class TestCore(unittest.TestCase):
    def setUp(self):
        self.a, self.b = read_data("cases.json")["cases"]

    def test_same_ef_and_stroke_volume_but_distinct_pressures(self):
        x, y = (simulate(**c["simulation"]) for c in (self.a, self.b))
        self.assertAlmostEqual(x["ef_pct"], 55/120*100)
        self.assertEqual(x["ef_pct"], y["ef_pct"])
        self.assertEqual(x["stroke_volume_ml"], y["stroke_volume_ml"])
        self.assertEqual((x["end_systolic_pressure_mmhg"],y["end_systolic_pressure_mmhg"]),(88,132))

    def test_does_not_promote_simulation_to_measurement(self):
        for c in (self.a, self.b):
            result = card(c, "primary_care")
            self.assertIn("end_systolic_pressure_mmhg", result["simulated"])
            self.assertEqual({"ef_pct": 45.8}, result["documented_in_fictional_report"])
            self.assertIsNone(result["not_measured"]["ventricular_end_systolic_pressure"])
            self.assertIsNone(result["not_measured"]["cardiac_mechanical_intervals"])
            self.assertEqual("undetermined", result["clinical_mechanism"])

    def test_roles_retain_facts_and_limits(self):
        keys = ["documented_in_fictional_report", "simulated", "not_measured", "clinical_mechanism"]
        cards = [card(self.a, r) for r in ROLES]
        for key in keys:
            self.assertTrue(all(c[key] == cards[0][key] for c in cards))
        self.assertEqual(3, len({c["explanation"] for c in cards}))

    def test_submission_role_ids_are_english(self):
        self.assertEqual(set(ROLES), {"primary_care", "resident", "patient"})
        self.assertEqual(card(self.a, "patient")["role"], "patient")
        self.assertEqual(card(self.a, "resident")["clinical_mechanism"], "undetermined")

    def test_invalid_model_inputs_rejected(self):
        for x in [(0,0,1,1),(120,120,1,1),(120,10,0,1),(120,10,1,float("nan"))]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                simulate(*x)

    def test_source_references_resolve_in_manifest(self):
        by_id = {s["id"]: s for s in read_data("sources.json")["sources"]}
        for role in ROLES:
            for source in card(self.a, role)["evidence"]:
                self.assertTrue(by_id[source]["url"].startswith("https://"))
                self.assertTrue(by_id[source]["locator"])

if __name__ == "__main__":
    unittest.main()

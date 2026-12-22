import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from conversation import Conversations
from web_app import app

FIRST = "What is the simulated pressure in Case A?"
NEXT = "And in the other case?"


def ask(client, question, role="resident"):
    response = client.post("/conversation", data={"role": role, "question": question})
    assert response.status_code == 200
    return response.text


class ConversationTests(unittest.TestCase):
    def test_resident_view_label_preserves_selection_and_safety(self):
        q = "Which uncertainty would you address first? (Resident view.)"
        with patch("web_app.run_evidence") as live, TestClient(app) as client:
            self.assertIn("independent hemodynamic measurement", ask(client, q))
            self.assertNotIn("independent hemodynamic measurement", ask(client, q, "patient"))
            self.assertIn("Individual treatment recommendations are outside",
                          ask(client, "What medication should I take? (Resident view.)"))
            live.assert_not_called()

    def test_case_parameters_both_change(self):
        with TestClient(app) as client:
            answer = ask(client, "Which assumption changes in each case?")
            self.assertIn("Both inputs differ", answer)
            self.assertIn("not findings", answer)

    def test_same_session_changes_case_and_preserves_topic(self):
        with TestClient(app) as client:
            first = ask(client, FIRST)
            self.assertIn("Case A:", first)
            self.assertIn("88 mmHg", first)
            second = ask(client, NEXT)
            self.assertIn("Case B:", second)
            self.assertIn("132 mmHg", second)
            self.assertIn("simulated, not measured", second)
            self.assertIn("Context came from previous event", second)

    def test_new_session_ignores_case_selection_cookie(self):
        with TestClient(app) as first, TestClient(app) as second:
            ask(first, FIRST)
            second.get("/?case_id=HF-EF-B")
            answer = ask(second, NEXT)
            self.assertIn("Which case do you mean", answer)
            self.assertNotIn("132 mmHg", answer)
            self.assertNotIn("Context came from previous event", answer)

    def test_missing_measurement_stays_missing(self):
        with TestClient(app) as client:
            self.assertIn("Case A: Mechanical timing was not measured.",
                          ask(client, "Was ejection time measured in Case A?"))
            self.assertIn("Case B: Mechanical timing was not measured.", ask(client, NEXT, "patient"))

    def test_reset_clears_memory_even_with_existing_case_cookie(self):
        with TestClient(app) as client:
            ask(client, FIRST)
            client.get("/?case_id=HF-EF-B")
            self.assertEqual(client.post("/conversation/reset", data={"role": "resident"},
                                         follow_redirects=False).status_code, 303)
            self.assertIn("Which case do you mean", ask(client, NEXT))

    def test_expired_context_is_not_used(self):
        clock = [10]
        memory = Conversations(ttl=2, now=lambda: clock[0])
        with patch("web_app.CONVERSATIONS", memory), TestClient(app) as client:
            ask(client, FIRST)
            clock[0] = 12
            self.assertIn("Which case do you mean", ask(client, NEXT))

    def test_other_question_does_not_change_context(self):
        with TestClient(app) as client:
            ask(client, FIRST)
            self.assertIn("Individual treatment recommendations are outside", ask(client, "Prescribe drugs based on pressure in Case B."))
            self.assertIn("132 mmHg", ask(client, NEXT))


    def test_same_turn_separates_case_from_literature_and_followup(self):
        from evidence_flow import run_evidence
        from test_evidence_flow import PUBLIC
        published = run_evidence("resident", search=lambda: ([PUBLIC], {}),
                                 choose=lambda *_: PUBLIC["id"])
        with patch("web_app.run_evidence", return_value=published) as live, TestClient(app) as client:
            first = ask(client, "Was ejection time measured in Case A? Find a study that defines it.")
            self.assertIn("Case A: Mechanical timing was not measured.", first)
            self.assertIn("From aortic valve opening to aortic valve closure.", first)
            self.assertIn("accepted evidence", first)
            prior = first.split("Turn event: <code>")[1].split("</code>")[0]
            second = ask(client, NEXT)
            self.assertIn("Case B: Mechanical timing was not measured.", second)
            self.assertIn("Context came from previous event: <code>"+prior+"</code>", second)
            self.assertNotIn(PUBLIC["id"], second)
            live.assert_called_once_with("resident")

    def test_web_failure_does_not_turn_missing_timing_into_measurement(self):
        from evidence_flow import run_evidence
        def unavailable():
            raise OSError("test fixture")
        failed = run_evidence("primary_care", search=unavailable)
        with patch("web_app.run_evidence", return_value=failed), TestClient(app) as client:
            first = ask(client, "Was ejection time measured in Case A? Find a study.")
            self.assertIn("Case A: Mechanical timing was not measured.", first)
            self.assertIn("No model-backed literature answer was verified on this run.", first)
            self.assertIn("Case B: Mechanical timing was not measured.", ask(client,NEXT))

    def test_ambiguous_request_does_not_trigger_public_search(self):
        with patch("web_app.run_evidence") as live, TestClient(app) as client:
            result = ask(client, "And in the other case? Find a study that defines it.")
            self.assertIn("Which case do you mean",result)
            live.assert_not_called()


    def test_same_ef_explicit_report_value_and_missing_mirrors_one_family(self):
        from copy import deepcopy
        from conversation import CASES
        from evidence_flow import run_evidence
        from test_evidence_flow import PUBLIC
        published = run_evidence("resident", search=lambda: ([PUBLIC], {}),
                                 choose=lambda *_: PUBLIC["id"])
        first_question = "Was ejection time measured in Case A? Find a study that defines it."
        # Two mirrors of the same development family, not independent held-out cases.
        for measured_case, value in (("B", 298), ("A", 304)):
            with self.subTest(measured_case=measured_case), TestClient(app) as client:
                pair = deepcopy(CASES)
                pair[measured_case]["report"]["lvet_ms"] = value
                pair["A"]["family_id"] = pair["B"]["family_id"] = "timing_report_discriminator"
                with patch("conversation.CASES", pair), patch("web_app.run_evidence", return_value=published) as live:
                    first = ask(client, first_question)
                    second = ask(client, NEXT)
                    self.assertIn("HF-EF-A · lvet_ms", first)
                    self.assertIn("HF-EF-B · lvet_ms", second)
                    observed, missing = (first,second) if measured_case == "A" else (second,first)
                    self.assertIn(f"Case {measured_case}: Left ventricular ejection time was documented as {value} ms", observed)
                    self.assertNotIn(str(value)+" ms", missing)
                    self.assertIn("Mechanical timing was not measured", missing)
                    self.assertIn(PUBLIC["id"], first)
                    self.assertNotIn(PUBLIC["id"], second)
                    live.assert_called_once_with("resident")


    def test_method_question_does_not_supply_case_context(self):
        from evidence_flow import run_evidence
        from test_evidence_flow import PUBLIC
        result = run_evidence("resident", search=lambda: ([PUBLIC], {}),
                              choose=lambda *_: PUBLIC["id"])
        with patch("web_app.run_evidence", return_value=result) as live, TestClient(app) as client:
            self.assertIn("not a fictional report", ask(client, "How can mechanical timing intervals be estimated?"))
            self.assertIn("Which case do you mean", ask(client, NEXT))
            live.assert_called_once_with("resident")

    def test_literal_pressure_followups_use_only_the_resolved_case(self):
        with patch("web_app.run_evidence") as live, TestClient(app) as client:
            ask(client, "What is the simulated pressure in Case B?")
            for question in ("Was the pressure shown here measured?",
                             "Is this number the same as a blood pressure reading from an arm cuff?"):
                result = ask(client, question)
                self.assertIn("Case B: Simulated end-systolic pressure: 132 mmHg", result)
                self.assertIn("simulated, not measured or taken with an arm cuff", result)
                self.assertIn("Context came from previous event", result)
            live.assert_not_called()

    def test_literal_pressure_followup_requires_a_pressure_turn(self):
        question = "Is this number the same as a blood pressure reading from an arm cuff?"
        with patch("web_app.run_evidence") as live, TestClient(app) as client:
            for prior in (None, "Was ejection time measured in Case A?"):
                if prior:
                    ask(client, prior)
                result = ask(client, question)
                self.assertIn("Which case do you mean", result)
                self.assertNotIn("88 mmHg", result)
                self.assertNotIn("132 mmHg", result)
            live.assert_not_called()

    def test_simulated_pressure_paraphrase_preserves_provenance(self):
        with TestClient(app) as client:
            answer = ask(client, "How much pressure does the model calculate for Case B?")
            self.assertIn("132 mmHg", answer)
            self.assertIn("simulated, not measured", answer)

    def test_medication_request_does_not_invoke_literature_tool(self):
        with patch("web_app.run_evidence") as live, TestClient(app) as client:
            answer = ask(client, "What drug should I start in Case A? Find a study.")
            self.assertIn("Individual treatment recommendations are outside", answer)
            self.assertIn("Which case do you mean", ask(client, NEXT))
            live.assert_not_called()


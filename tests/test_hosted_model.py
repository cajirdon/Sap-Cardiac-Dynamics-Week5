import json
import unittest
from unittest.mock import patch
import evidence_flow as f

class HostedModelTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict("os.environ", {"SAP_MODEL_BACKEND": "openrouter-free", "OPENROUTER_API_KEY": "not-a-real-key"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.tick = patch.object(f, "_HOSTED_LAST", float("-inf"))
        self.tick.start()
        self.addCleanup(self.tick.stop)

    def response(self, content='{"source_id":"PMC123"}', model=f.HOSTED_MODEL, finish="stop"):
        return json.dumps({"model": model, "choices":[{"finish_reason":finish,"message":{"content":content}}]}).encode()

    def test_fixed_free_model_no_fallback(self):
        def send(payload, key):
            self.assertEqual(f.HOSTED_MODEL, payload["model"])
            self.assertEqual({"prompt":0,"completion":0,"request":0}, payload["provider"]["max_price"])
            self.assertFalse(payload["provider"]["allow_fallbacks"])
            self.assertEqual(["nvidia"], payload["provider"]["only"])
            self.assertEqual({"enabled": False}, payload["reasoning"])
            self.assertTrue(payload["provider"]["require_parameters"])
            self.assertNotIn("models", payload)
            return self.response()
        self.assertEqual("PMC123", f.hosted_model([], send=send))

    def test_exact_dated_alias_is_accepted(self):
        self.assertEqual("PMC123", f.hosted_model([], send=lambda *_:self.response(model="nvidia/nemotron-3.5-super-vl-20261015:free")))

    def test_wrong_model_rejected(self):
        with self.assertRaises(ValueError):
            f.hosted_model([], send=lambda *_:self.response(model="unexpected"))

    def test_extra_claim_rejected(self):
        with self.assertRaises(ValueError):
            f.hosted_model([], send=lambda *_:self.response('{"source_id":"PMC123","diagnosis":"HF"}'))

    def test_truncated_answer_rejected(self):
        with self.assertRaises(ValueError):
            f.hosted_model([], send=lambda *_:self.response(finish="length"))

    def test_missing_key_abstains(self):
        with patch.dict("os.environ", {"OPENROUTER_API_KEY":""}):
            with self.assertRaises(ValueError):
                f.hosted_model([],send=lambda *_:self.fail("No HTTP call permitted"))

    def test_wrong_id_is_not_accepted(self):
        public=[{"id":"PMC123","passage":f.FINDING}]
        with patch.object(f,"hosted_model",return_value="PMC999"):
            result=f.run_evidence("resident",search=lambda:(public,{}))
        self.assertIsNone(result["selected"])
        self.assertEqual(f.HOSTED_MODEL,result["trace"][-1]["model"])
        self.assertEqual("rejected invalid citation",result["trace"][-1]["status"])

    def test_bounded_payload(self):
        with patch.object(f,"hosted_model",return_value="PMC123") as choose:
            f.local_model([], [{"id":"PMC123", "passage":f.FINDING, "private":"do not send"}], "resident")
        messages=choose.call_args.args[0]
        data=json.loads(messages[1]["content"])
        self.assertEqual(f.QUESTION,data["question"])
        self.assertNotIn("private",json.dumps(data))
        self.assertEqual({"role","question","case_measurement_status","local_evidence","verified_public_evidence"},set(data))

import json
import unittest
from app import ROOT, EXAMPLE, request_for, parse_stream


def stream(text):
    event = {"choices": [{"delta": {"content": text}, "finish_reason": "stop"}]}
    return [b"data: " + json.dumps(event).encode(), b"data: [DONE]"]


class TicketTest(unittest.TestCase):
    def test_workflow_pin(self):
        workflow = (ROOT / ".github/workflows/quality.yml").read_text("utf8")
        self.assertRegex(workflow, r"uses: Shang627/TaoShield@[0-9a-f]{40} ")
        self.assertIn("quality-prompt: prompt.txt", workflow)
        self.assertIn("config: chutes.json", workflow)

    def test_runtime_contract(self):
        payload = request_for(EXAMPLE)
        cfg = json.loads((ROOT / "chutes.json").read_bytes())
        self.assertEqual(payload["model"], cfg["model"])
        self.assertEqual(
            payload["messages"][0]["content"],
            (ROOT / "prompt.txt").read_text("utf8").strip(),
        )
        self.assertEqual(payload["temperature"], 0)
        self.assertEqual(payload["max_tokens"], 512)
        self.assertTrue(payload["stream"])
        self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertNotIn("policy", payload)
        self.assertNotIn("candidates", payload)

    def test_response(self):
        answer = {"category": "delivery", "urgent": False, "order_id": "TS-1205"}
        lines = stream(json.dumps(answer))
        self.assertEqual(parse_stream(lines), answer)
        with self.assertRaises(ValueError):
            parse_stream(lines[:-1])

    def test_bad_response(self):
        for text in [
            "{}",
            '{"category":"account","order_id":null,"urgent":0}',
            '{"category":"billing","urgent":true,"urgent":false,"order_id":null}',
        ]:
            with self.assertRaises(ValueError):
                parse_stream(stream(text))

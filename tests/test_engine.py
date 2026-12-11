import json
import unittest
from unittest.mock import patch
from sidecar import engine


class EngineTest(unittest.TestCase):
    def test_repair(self):
        replies = [{"details":{"format":"gguf"}},{"message":{"content":"{}"}},{"message":{"content":'{"ok":true}'}}]
        schema = {"type":"object","required":["ok"],"properties":{"ok":{"type":"boolean"}}}
        with patch.object(engine,"request",side_effect=lambda *a,**k: iter([replies.pop(0)])):
            self.assertEqual(engine.structured("local:1b","Classify",{},schema),{"ok":True})
        self.assertEqual(replies,[])

    def test_cloud_alias_rejected_before_chat(self):
        with patch.object(engine,"request", return_value=iter([{"remote_host":"cloud","details":{"format":"gguf"}}])) as req:
            with self.assertRaises(ValueError):
                engine.structured("alias:1b","Classify",{}, {})
            self.assertEqual(req.call_count,1)

    def test_invalid_tags(self):
        for name in ("a:cloud","https://example.org/a","host/model:tag","foo","x:a-cloud","a:1\\n"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                engine.model_tag(name)

    def test_no_custom_transport(self):
        with self.assertRaises(ValueError):
            next(engine.request("https://example.org/api/chat"))


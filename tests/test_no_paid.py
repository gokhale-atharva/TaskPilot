"""Check inference transport and prevent known paid providers in shipping source."""
import ast
from pathlib import Path
import re
import unittest
from unittest.mock import patch
from sidecar import engine

ROOT = Path(__file__).resolve().parents[1]


class LocalOnly(unittest.TestCase):
    def test_inference_connection(self):
        with patch("http.client.HTTPConnection") as connect:
            response = connect.return_value.getresponse.return_value
            response.status = 200
            response.__iter__.return_value = iter([b'{"models":[]}'])
            self.assertEqual(next(engine.request("tags")), {"models":[]})
            connect.assert_called_once_with("127.0.0.1",11434,timeout=120)

    def test_provider_boundary(self):
        banned = re.compile(r"(api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis|openrouter\.ai|api\.groq\.com|OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY|/api/v1/chat/completions)",re.I)
        for folder in ("sidecar","apps/desktop"):
            for f in (ROOT/folder).rglob("*"):
                if f.suffix not in {".py",".js",".ts",".tsx",".cjs",".json"}: continue
                self.assertIsNone(banned.search(f.read_text(encoding="utf-8")),str(f))
        for f in (ROOT/"sidecar").glob("*.py"):
            for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node,ast.Import) else [node.module or ""] if isinstance(node,ast.ImportFrom) else []
                for name in names:
                    self.assertNotIn(name.split(".")[0], ["requests","httpx","aiohttp","openai","anthropic","litellm","urllib3","ollama"], str(f))
                    if name in {"urllib.request","http.client"}:
                        self.assertEqual(f.name,"engine.py",str(f))


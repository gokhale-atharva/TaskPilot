import ast
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TransportBoundary(unittest.TestCase):
    def test_positive_network_inventory(self):
        for path in (ROOT/"sidecar").rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node,ast.ImportFrom):
                    modules = [node.module or ""]
                elif isinstance(node,ast.Import):
                    modules = [a.name for a in node.names]
                else:
                    continue
                for mod in modules:
                    if mod.split(".")[0] in {"http","urllib","httpx","aiohttp","requests","websocket","websockets","socket","ftplib","smtplib","curl_cffi","urllib3"}:
                        self.assertIn((path.relative_to(ROOT).as_posix(),mod),{
                            ("sidecar/engine.py","http.client"),("sidecar/server.py","websockets.asyncio.server"),
                            ("sidecar/browser.py","urllib.parse")})

    def test_renderer_and_main_network_inventory(self):
        for path in (ROOT/"apps/desktop").rglob("*"):
            if path.suffix not in {".ts",".tsx",".js",".cjs"}: continue
            code = path.read_text(encoding="utf-8")
            self.assertNotRegex(code,r"\b(fetch\s*\(|XMLHttpRequest|navigator\.sendBeacon|require\(['\x22](?:node:)?https?['\x22]|axios\.)")
            urls = set(re.findall(r"""(?:wss?|https?)://[^'" )]+""",code))
            self.assertLessEqual(urls,{"ws://127.0.0.1:","https://ollama.com/download/windows","https://practice.taskpilot.invalid/"},str(path))
            if "new WebSocket(" in code: self.assertEqual(path.name,"main.cjs")


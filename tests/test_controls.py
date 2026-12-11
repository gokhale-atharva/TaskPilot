import asyncio
import unittest
from unittest.mock import AsyncMock,patch
from sidecar.desktop import choose_grounding
from sidecar.tasks import Tasks, STEP

class ControlTests(unittest.IsolatedAsyncioTestCase):
    def test_grounding_priority(self):
        self.assertEqual(choose_grounding([1],[2],[3]),("DOM",[1]))
        self.assertEqual(choose_grounding([],[2],[3]),("Accessibility",[2]))
        self.assertEqual(choose_grounding([],[],[3]),("OCR",[3]))
        self.assertEqual(choose_grounding([],[],[]),("Vision",[]))

    async def test_stop_invalidates_inflight_confirmation(self):
        t=Tasks()
        t.state="awaiting"
        t.ticket="first"
        generation=t.generation
        await t.stop()
        with self.assertRaises(ValueError):t.guard(generation)
        with self.assertRaises(ValueError):await t.call("step",{"ticket":"first"},{},[])
        self.assertEqual(t.state,"stopped")

    async def test_loop_is_paused_before_input(self):
        import json,hashlib
        t=Tasks()
        s={"action":"click","target":"Attendance","success":"Attendance opened","value":"","source":"inferred"}
        t.steps=[s]
        t.state="awaiting"
        t.ticket="one"
        before=[{"kind":"button","label":"Attendance"}]
        t.mark=hashlib.sha256(json.dumps([s,before],sort_keys=True).encode()).hexdigest()
        t.browser.observe=AsyncMock(return_value=before)
        t.browser.act=AsyncMock()
        with patch("sidecar.engine.structured",return_value={"target":"Attendance"}):
            view=await t.call("step",{"ticket":"one"},{"vision":"test:1b"},[])
        self.assertEqual(view["state"],"paused")
        t.browser.act.assert_not_awaited()


import unittest
from unittest.mock import patch, AsyncMock
from sidecar.tasks import Tasks, validate_steps, verified
STEP={"action":"click","target":"Attendance","value":"","success":"Attendance opened","source":"from description"}

class TaskTests(unittest.IsolatedAsyncioTestCase):
    async def test_gate(self):
        tasks=Tasks()
        with self.assertRaises(ValueError):await tasks.call("step",{"ticket":""},{},[])
        self.assertEqual(tasks.index,0)

    async def test_description_plan_without_early_action(self):
        tasks=Tasks()
        with patch("sidecar.engine.structured",return_value={"steps":[STEP]}):
            result=await tasks.call("plan",{"goal":"Open Attendance"},{"planner":"sample:1b"},[])
        self.assertEqual(result["state"],"review")
        self.assertIsNone(tasks.browser.page)

    async def test_verify(self):
        self.assertFalse(verified(STEP,[{"label":"Attendance"}]))
        self.assertTrue(verified(STEP,[{"label":"Attendance opened"}]))

    async def test_privacy(self):
        with self.assertRaises(ValueError):validate_steps([{**STEP,"target":"Password"}])


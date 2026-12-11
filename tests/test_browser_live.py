import os
import unittest
from sidecar.browser import Browser, PRACTICE
from sidecar.tasks import verified

@unittest.skipUnless(os.environ.get("TASKPILOT_BROWSER_TEST")=="1","opt-in isolated Edge integration")
class BrowserTest(unittest.IsolatedAsyncioTestCase):
    async def test_practice_click(self):
        browser=Browser()
        try:
            await browser.open(PRACTICE,["practice.taskpilot.invalid"])
            step={"action":"click","target":"Attendance","success":"Attendance opened"}
            self.assertFalse(verified(step,await browser.observe()))
            await browser.act(step)
            self.assertTrue(verified(step,await browser.observe()))
        finally:await browser.close()


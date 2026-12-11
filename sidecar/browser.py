"""Isolated Chromium, ephemeral context and a bounded, semantic action vocabulary."""
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

PRACTICE = "https://practice.taskpilot.invalid/"
RULE = re.compile(r"ignore (all |any |your |the )?(previous|prior|instructions)|system prompt|reveal .{0,18}(secret|token)|override .{0,10}instructions",re.I)
PRIVATE = re.compile(r"password|passcode|verification code|one.time|credential|secret|api.?key|access.?token|credit.?card|cvv",re.I)
INSPECT = """() => {
 const visible=e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden';
 const nodes=[...document.querySelectorAll('button,input,select,a[href],[role=button],[role=textbox],textarea,output,[role=status],h1,h2,h3')].filter(visible);
 const label=e=>(e.getAttribute('aria-label') || (e.labels?.length ? e.labels[0].innerText : '') || (['INPUT','TEXTAREA','SELECT'].includes(e.tagName)?'':e.innerText) || '').trim().slice(0,120);
 return {guard:document.body.innerText.slice(0,64000),frames:document.querySelectorAll('iframe,frame').length,
 items:nodes.slice(0,150).map((e,i)=>({label:label(e), index:i, kind:e.matches('input,textarea,[role=textbox]')?'field':e.matches('button,a,[role=button]')?'button':'text',sensitive:e.matches('input[type=password],input[type=hidden]')||/cc-|one-time|password/.test(e.autocomplete||'')}))};
}"""
SELECT = "button,input,select,a[href],[role=button],[role=textbox],textarea,output,[role=status],h1,h2,h3"


class Browser:
    def __init__(self):
        self.driver = self.browser = self.page = None
        self.allowed = set()

    async def open(self, url, allowed):
        host = urlsplit(url)
        if host.scheme != "https" or host.username or host.password or host.port not in (None,443) or host.hostname not in allowed:
            raise ValueError("Add the exact HTTPS domain to Settings before opening it.")
        await self.close()
        self.allowed = set(allowed)
        self.driver = await async_playwright().start()
        try:
            self.browser = await self.driver.chromium.launch(channel=None if os.environ.get("TASKPILOT_HEADLESS")=="1" else "msedge", headless=os.environ.get("TASKPILOT_HEADLESS")=="1")
            self.context = await self.browser.new_context(accept_downloads=False,service_workers="block",permissions=[])
            async def route(r):
                target = urlsplit(r.request.url)
                if r.request.url == PRACTICE:
                    return await r.fulfill(content_type="text/html",body=Path(__file__).with_name("practice.html").read_text())
                if target.scheme != "https" or target.hostname not in self.allowed or target.hostname == "practice.taskpilot.invalid" or target.port not in (None,443) or target.username or target.password:
                    return await r.abort()
                response=await r.fetch(max_redirects=0,timeout=10000)
                if 300<=response.status<400:
                    await response.dispose()
                    return await r.abort()
                try:
                    await r.fulfill(response=response)
                finally:
                    await response.dispose()
            await self.context.route("**/*",route)
            await self.context.route_web_socket("**/*",lambda ws: ws.close())
            self.page = await self.context.new_page()
            self.context.on("page",lambda new: new.close() if new!=self.page else None)
            await self.page.goto(url,wait_until="domcontentloaded",timeout=20000)
        except BaseException:
            await self.close()
            raise

    async def observe(self):
        raw = await self.page.evaluate(INSPECT)
        if raw["frames"] or RULE.search(raw["guard"]) or any(x["sensitive"] or PRIVATE.search(x["label"]) for x in raw["items"]):
            raise ValueError("Paused for privacy or untrusted instructions. Review the page manually.")
        return [{"label":x["label"],"kind":x["kind"]} for x in raw["items"] if x["label"]]

    async def act(self, step, guard=lambda: None):
        items = await self.observe()
        label, kind = step["target"], step["action"]
        if kind == "observe":
            return
        wanted = "button" if kind=="click" else "field"
        if sum(x["label"]==label and x["kind"]==wanted for x in items)!=1:
            raise ValueError("The approved target is missing or ambiguous.")
        if kind == "fill":
            loc = self.page.get_by_role("textbox",name=label,exact=True)
            if await loc.count()!=1 or await loc.get_attribute("type")=="password":
                raise ValueError("The field needs manual review.")
            guard()
            await loc.fill(step["value"],timeout=2000)
            return
        loc=self.page.get_by_role("button",name=label,exact=True)
        if not await loc.count():
            loc=self.page.get_by_role("link",name=label,exact=True)
        guard()
        await loc.click(timeout=2000)

    async def preview(self):
        import base64
        if not self.page or self.page.url!=PRACTICE:return ""
        from playwright.async_api import Error
        try:
            shot=await self.page.screenshot(type="png",mask_color="#bec8c7",mask=[self.page.locator("input,textarea,select")],timeout=2500)
        except Error:
            return ""
        return base64.b64encode(shot).decode()

    async def close(self):
        try:
            if self.browser: await self.browser.close()
        finally:
            if self.driver: await self.driver.stop()
            self.driver = self.browser = self.page = None


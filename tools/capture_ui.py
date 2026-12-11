"""Capture the production renderer with synthetic review data and a real isolated DOM click.
Run after npm run build; install Playwright's chromium headless shell. No real accounts.
"""
import argparse
import asyncio
import base64
import json
import mimetypes
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from sidecar.browser import Browser,PRACTICE
from sidecar.tasks import Tasks
from sidecar.engine import PROFILES

async def capture(output,video=False):
    output.mkdir(parents=True,exist_ok=True)
    fixture=Tasks()
    errors=[]
    step={"action":"click","target":"Attendance","value":"","success":"Attendance opened","source":"from description"}
    browser=Browser()
    async def rpc(op,args=None):
        args=args or {}
        if op=="status":return {"online":True,"hardware":{"ram":16,"available":10.5,"gpu":"Integrated graphics","vram":None,"recommended":"Standard"},"profiles":PROFILES,"installed":[{"name":n,"size":s} for n,s in zip(PROFILES["Standard"].values(),(3_800_000_000,3_300_000_000,1_300_000_000))],"roles":{}}
        if op=="settings":return {"domains":["practice.taskpilot.invalid"],"folders":[]}
        if op in {"recipes","history"}:return []
        if op=="runState":return fixture.view()
        if op=="assess":return {"complex":False,"question":"Which collection should open?" if args["goal"]=="Open a collection." else ""}
        if op=="plan":
            fixture.goal=args["goal"]
            fixture.steps=[step.copy()]
            fixture.state="review"
        if op=="approve":
            await browser.open(PRACTICE,["practice.taskpilot.invalid"])
            fixture.screen=await browser.observe()
            fixture.preview=await browser.preview()
            fixture.state="awaiting"
            fixture.ticket="fixture"
        if op=="step":
            await browser.act(step)
            fixture.screen=await browser.observe()
            if not any(x["label"]==step["success"] for x in fixture.screen):raise RuntimeError("Fixture verification failed")
            fixture.preview=await browser.preview()
            fixture.index=1
            fixture.state="done"
            fixture.log=["Attendance opened was observed in the DOM."]
        if op=="stop":fixture.reset()
        return fixture.view()

    async with async_playwright() as p:
        chrome=await p.chromium.launch(headless=True)
        ctx=await chrome.new_context(viewport={"width":1280,"height":900},device_scale_factor=1,color_scheme="light",reduced_motion="reduce")
        await ctx.expose_binding("callPilot",lambda _,op,args=None:rpc(op,args))
        await ctx.add_init_script("window.pilot={request:(op,args)=>window.callPilot(op,args),progress:()=>()=>{},onEmergency:()=>()=>{},emergency:()=>window.callPilot('stop'),filePath:f=>f.name};")
        async def serve(route):
            import urllib.parse
            parts=urllib.parse.urlsplit(route.request.url)
            root=ROOT/("apps/site" if parts.hostname=="site.taskpilot.test" else "dist")
            f=(root/(parts.path.strip("/") or "index.html")).resolve()
            if not f.is_relative_to(root.resolve()) or not f.is_file():return await route.fulfill(status=404,body="Missing")
            await route.fulfill(content_type=mimetypes.guess_type(str(f))[0] or "application/octet-stream",body=f.read_bytes())
        await ctx.route("**/*",serve)
        page=await ctx.new_page()
        page.on("pageerror",lambda err: errors.append(str(err)))
        async def shot(name):
            await page.screenshot(path=output/(name+".png"),full_page=True,animations="disabled")
            if await page.evaluate("document.documentElement.scrollWidth > innerWidth+1"):raise AssertionError(name+" overflows horizontally")
        await page.goto("http://app.taskpilot.test/")
        await page.get_by_text("16 GiB").wait_for()
        await shot("01-engine-setup")
        async def tab(name):await page.get_by_role("button",name=name,exact=True).first.click()
        await tab("Task desk")
        await shot("02-task-desk")
        field=page.get_by_label("Task description")
        await field.fill("Open a collection.")
        await tab("Check task")
        await page.get_by_label("Which collection should open?").wait_for()
        await shot("03-clarification")
        await field.fill("Open Attendance in the practice desk.")
        await tab("Check task")
        await tab("Create plan")
        await page.get_by_text("Review the plan.").wait_for()
        await shot("04-plan-review")
        await tab("Approve plan")
        await page.get_by_role("button",name="Confirm and step once").wait_for()
        await shot("05-live-run")
        await tab("Confirm and step once")
        await page.get_by_role("heading",name="Run complete.").wait_for()
        await shot("06-verified")
        for n,t in enumerate(("History","Recipes","Models","Settings"),7):
            await tab(t)
            await page.get_by_role("heading",name=t+".").wait_for()
            await shot(f"{n:02}-{t.lower()}")
        await page.set_viewport_size({"width":900,"height":720})
        await tab("Engine setup")
        await shot("11-setup-900")
        await page.goto("http://site.taskpilot.test/")
        await page.set_viewport_size({"width":1440,"height":900})
        await page.screenshot(path=output/"12-site-desktop.png")
        await page.set_viewport_size({"width":390,"height":844})
        await page.screenshot(path=output/"13-site-mobile.png")
        if await page.evaluate("document.documentElement.scrollWidth > innerWidth"):raise AssertionError("Mobile site overflow")
        await page.emulate_media(color_scheme="dark")
        await page.set_viewport_size({"width":1100,"height":800})
        await page.goto("http://app.taskpilot.test/")
        await page.get_by_text("16 GiB").wait_for()
        await shot("14-dark-setup")
        await ctx.close()
        await chrome.close()
    await browser.close()
    if errors:raise AssertionError(errors)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    os.environ["TASKPILOT_HEADLESS"]="1"
    asyncio.run(capture(args.output))

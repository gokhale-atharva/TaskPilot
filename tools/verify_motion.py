"""Assert motion gating, keyboard entry and site video playback in Chromium."""
import asyncio
import mimetypes
import sys
from pathlib import Path
from playwright.async_api import async_playwright

async def main(root):
    async with async_playwright() as p:
        browser=await p.chromium.launch()
        page=await browser.new_page(viewport={"width":820,"height":900},reduced_motion="no-preference")
        async def files(route):
            name=route.request.url.rsplit("/",1)[-1] or "index.html"
            path=root/name
            if not path.is_file():
                return await route.fulfill(status=404)
            await route.fulfill(body=path.read_bytes(),content_type=mimetypes.guess_type(path)[0])
        await page.route("**/*",files)
        await page.goto("https://taskpilot-ui.test/")
        hero=page.locator(".hero .wrap>div").first
        assert await hero.evaluate("(e)=>getComputedStyle(e).animationName")=="enter"
        await page.emulate_media(reduced_motion="reduce")
        assert await hero.evaluate("(e)=>getComputedStyle(e).animationName")=="none"
        await page.keyboard.press("Tab")
        assert await page.locator(":focus").inner_text()=="Skip to content"
        for width in (1440,1024,820,768,390,320):
            await page.set_viewport_size({"width":width,"height":900})
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth"),width
        video=page.locator("video")
        await video.evaluate("async (v)=>{await v.play();v.pause()}")
        assert await video.evaluate("(v)=>v.videoWidth")>0
        await browser.close()

if __name__=="__main__":
    asyncio.run(main(Path(sys.argv[1])))

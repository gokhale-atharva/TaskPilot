"""UI Automation on a process-owned native practice window."""
import asyncio
import subprocess
from pathlib import Path
from . import engine
from .vision import Marks

NATIVE = "desktop:practice"

def choose_grounding(dom,accessibility,ocr):
    for method,items in (("DOM",dom),("Accessibility",accessibility),("OCR",ocr)):
        if items:return method,items
    return "Vision",[]

class Desktop:
    method="Accessibility"
    def __init__(self):
        self.proc=None
        self.page=None
        self.marks=Marks()
        self.selected=None

    async def open(self,url,allowed):
        if url!=NATIVE:raise ValueError("Select the native practice desk.")
        self.proc=subprocess.Popen([str(Path(__file__).with_name("PracticeDesk.exe"))],
                                   stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        from pywinauto import Desktop as UIA
        for _ in range(50):
            wins=UIA(backend="uia").windows(process=self.proc.pid,title="TaskPilot practice desk")
            if wins:
                self.page=wins[0]
                return
            if self.proc.poll() is not None:break
            await asyncio.sleep(.1)
        await self.close()
        raise ValueError("Windows could not open the native practice desk.")

    def controls(self):
        if not self.proc or self.proc.poll() is not None or not self.page:
            raise ValueError("The native window has closed.")
        return [c for c in self.page.descendants() if c.process_id()==self.proc.pid and c.is_visible()]

    async def observe(self):
        items=[{"label":c.window_text(),"kind":"button" if c.element_info.control_type=="Button" else "text"} for c in self.controls() if c.element_info.control_type in {"Button","Text"} and c.window_text()]
        self.method,_=choose_grounding([],items,[])
        return items

    async def ground(self,step,model):
        items=await self.observe()
        self.selected=None
        if any(x["label"]==step["target"] and (step["action"]=="observe" or x["kind"]=="button") for x in items):return items
        from .native_image import capture
        image=capture(self.page.handle,self.proc.pid)
        boxes,overlay=await asyncio.to_thread(self.marks.detect,image)
        matches=[b for b in boxes if b["label"]==step["target"]]
        if len(matches)==1:
            found=matches[0]
            self.method="OCR"
        else:
            schema={"type":"object","required":["badge"],"properties":{"badge":{"type":"integer","minimum":0,"maximum":len(boxes)}}}
            reply=await asyncio.to_thread(engine.structured,model,"Select the numbered control matching the current approved step. Use zero when unsure.",{"step":step},schema,[overlay])
            found=next((b for b in boxes if b["id"]==reply["badge"]),None)
            if not found:raise ValueError("The marked window needs manual review.")
            self.method="Vision"
        self.selected=(found["box"],image.size,step["target"])
        return items+[{"kind":"button","label":step["target"]}]

    async def act(self,step,guard=lambda:None):
        if step["action"]=="observe":return
        if step["action"]!="click":raise ValueError("This native practice desk supports button actions.")
        if self.selected:
            import win32gui,win32process
            box,size,label=self.selected
            self.selected=None
            ratio=min(1,1024/size[0],768/size[1])
            point=(round((box[0]+box[2])/(2*ratio)),round((box[1]+box[3])/(2*ratio)))
            handle=self.page.handle
            for _ in range(5):
                child=win32gui.ChildWindowFromPointEx(handle,point,7)
                if not child or child==handle:break
                point=win32gui.ScreenToClient(child,win32gui.ClientToScreen(handle,point))
                handle=child
            if win32process.GetWindowThreadProcessId(handle)[1]!=self.proc.pid or "button" not in win32gui.GetClassName(handle).lower() or win32gui.GetWindowText(handle)!=label:
                raise ValueError("The marked control changed or could not be verified.")
            guard()
            win32gui.SendMessageTimeout(handle,0x00F5,0,0,2,500)
            return
        buttons=[c for c in self.controls() if c.element_info.control_type=="Button" and c.window_text()==step["target"]]
        if len(buttons)!=1:raise ValueError("The native target is missing or ambiguous.")
        guard()
        buttons[0].invoke()

    async def verify_view(self, criterion):
        items=await self.observe()
        if any(x["label"]==criterion for x in items):return items
        from .native_image import capture
        boxes,_=await asyncio.to_thread(self.marks.detect,capture(self.page.handle,self.proc.pid))
        return items+[{"label":b["label"],"kind":"text"} for b in boxes]

    async def close(self):
        if self.proc and self.proc.poll() is None:self.proc.terminate()
        self.page=self.proc=None


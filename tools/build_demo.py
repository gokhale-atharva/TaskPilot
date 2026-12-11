"""Assemble a silent, captioned UI walkthrough from the checked browser fixtures."""
import asyncio
import base64
import io
import sys
from pathlib import Path
from PIL import Image, ImageOps
from playwright.async_api import async_playwright

RECORD = """async frames => {
 const canvas=document.createElement("canvas");
 canvas.width=1280;canvas.height=800;
 const painter=canvas.getContext("2d");
 const images=await Promise.all(frames.map(src=>new Promise((resolve,reject)=>{
   const img=new Image();img.onload=()=>resolve(img);img.onerror=reject;img.src=src;
 })));
 const stream=canvas.captureStream(16);
 const writer=new MediaRecorder(stream,{mimeType:"video/webm;codecs=vp8"});
 const chunks=[];
 writer.ondataavailable=e=>chunks.push(e.data);
 const saved=new Promise(resolve=>writer.onstop=resolve);
 writer.start();
 for(const image of images){
   for(let i=0;i<80;i++){
     painter.drawImage(image,0,0);
     await new Promise(resolve=>setTimeout(resolve,60));
   }
 }
 writer.stop();await saved;stream.getTracks().forEach(track=>track.stop());
 return await new Promise(resolve=>{
   const file=new FileReader();file.onload=()=>resolve(file.result);
   file.readAsDataURL(new Blob(chunks,{type:"video/webm"}));
 });
}"""

async def build(source, target):
    files=["04-plan-review","05-live-run","06-verified"]
    frames=[]
    for name in files:
        with Image.open(source / (name+".png")) as original:
            frame=Image.new("RGB",(1280,800),"#141c20")
            thumbnail=ImageOps.contain(original.convert("RGB"),(1280,800))
            frame.paste(thumbnail,((1280-thumbnail.width)//2,(800-thumbnail.height)//2))
        if name==files[0]:
            frame.save(target/"demo-poster.png",optimize=True)
        out=io.BytesIO()
        frame.save(out,"PNG")
        frames.append("data:image/png;base64,"+base64.b64encode(out.getvalue()).decode())
    async with async_playwright() as p:
        browser=await p.chromium.launch()
        page=await browser.new_page()
        result=await page.evaluate(RECORD,frames)
        (target/"demo.webm").write_bytes(base64.b64decode(result.split(",",1)[1]))
        await browser.close()

if __name__=="__main__":
    asyncio.run(build(Path(sys.argv[1]),Path(sys.argv[2])))

"""OCR and numbered candidate marks for TaskPilot-owned, non-secret practice surfaces."""
import base64
import hashlib
import io
from PIL import ImageDraw

class Marks:
    def __init__(self):
        self.cache={}
        self.ocr=None

    def detect(self,image):
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
        if self.ocr is None:self.ocr=RapidOCR()
        scaled=image.copy()
        scaled.thumbnail((1024,768))
        key=hashlib.sha256(scaled.tobytes()).digest()
        if key in self.cache:return self.cache[key]
        def regions(img):
            return self.ocr(np.array(img.convert("RGB")))[0] or []
        boxes=[]
        for pts,name,score in regions(scaled):
            x0,y0=map(int,pts[0])
            x1,y1=map(int,pts[2])
            if float(score)<.85 and x1>x0 and y1>y0:
                crop=scaled.crop((max(0,x0-3),max(0,y0-3),min(scaled.width,x1+3),min(scaled.height,y1+3)))
                best=regions(crop.resize((crop.width*3,crop.height*3)))
                if len(best)==1 and float(best[0][2])>float(score):
                    name,score=best[0][1:]
            if float(score)>=.85:
                boxes.append({"id":len(boxes)+1,"label":name.strip(),"box":[x0,y0,x1,y1]})
        canvas=scaled.copy()
        draw=ImageDraw.Draw(canvas)
        for item in boxes:
            x,y,_,_=item["box"]
            draw.rectangle((x,max(0,y-15),x+26,y),fill="black")
            draw.text((x+2,max(0,y-14)),str(item["id"]),fill="white")
        out=io.BytesIO()
        canvas.save(out,"PNG")
        result=(boxes,base64.b64encode(out.getvalue()).decode())
        self.cache={key:result}
        return result


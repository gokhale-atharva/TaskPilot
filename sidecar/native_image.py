"""Capture only the owned HWND's client area, including occluded windows."""
import ctypes
from ctypes import wintypes
from PIL import Image

def capture(hwnd,pid):
    import win32gui
    import win32process
    import win32ui
    if win32process.GetWindowThreadProcessId(hwnd)[1]!=pid:raise ValueError("Native window ownership changed.")
    _,_,w,h=win32gui.GetClientRect(hwnd)
    if w<=0 or h<=0 or w*h>8_000_000:raise ValueError("Native window dimensions are unsupported.")
    dc=win32gui.GetDC(hwnd)
    src=win32ui.CreateDCFromHandle(dc)
    dst=src.CreateCompatibleDC()
    bmp=win32ui.CreateBitmap()
    try:
        bmp.CreateCompatibleBitmap(src,w,h)
        old=dst.SelectObject(bmp)
        try:
            if not ctypes.windll.user32.PrintWindow(wintypes.HWND(hwnd),wintypes.HDC(dst.GetSafeHdc()),1):
                raise ValueError("Windows could not capture the practice window.")
            return Image.frombytes("RGB",(w,h),bmp.GetBitmapBits(True),"raw","BGRX")
        finally:dst.SelectObject(old)
    finally:
        dst.DeleteDC()
        src.Detach()
        win32gui.ReleaseDC(hwnd,dc)
        if bmp.GetHandle():win32gui.DeleteObject(bmp.GetHandle())


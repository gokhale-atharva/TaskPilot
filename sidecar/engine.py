"""One direct HTTP connection to the local Ollama server. No proxies or redirects."""
import http.client
import json
import re
from pathlib import Path
from jsonschema import validate, ValidationError

PROFILES = json.loads((Path(__file__).resolve().parent.parent / "profiles.json").read_text())
ROLES = {"planner", "vision", "verifier"}


def model_tag(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,70}:[a-z0-9][a-zA-Z0-9_.-]{0,60}", name) or "cloud" in name.lower():
        raise ValueError("Choose a local library model with an explicit tag.")
    return name


def request(path, body=None, timeout=120):
    if path not in {"tags", "show", "chat", "pull", "delete"}:
        raise ValueError("Unknown local engine operation.")
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        method = "DELETE" if path == "delete" else "POST" if body is not None else "GET"
        conn.request(method, "/api/" + path, json.dumps(body) if body is not None else None,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Ollama returned HTTP {response.status}. Check the local engine and model tag.")
        for line in response:
            if line.strip():
                event = json.loads(line)
                if "error" in event:
                    raise ValueError("Ollama could not complete the request. Check model compatibility and disk space.")
                yield event
    finally:
        conn.close()


def local_manifest(name):
    info = next(request("show", {"model": model_tag(name)}))
    if info.get("remote_model") or info.get("remote_host") or info.get("details", {}).get("format") != "gguf":
        raise ValueError("This model requires a locally installed GGUF manifest.")
    return info


def structured(name, instruction, data, schema, images=()):
    local_manifest(name)
    user = {"role": "user", "content": json.dumps(data, ensure_ascii=False)}
    if images:
        user["images"] = list(images)
    messages = [{"role": "system", "content": instruction}, user]
    for attempt in range(2):
        result = next(request("chat", {"model": name, "messages": messages, "format": schema,
                                      "stream": False, "keep_alive": 0, "options": {"temperature": 0, "num_ctx": 4096}}))
        try:
            value = json.loads(result["message"]["content"])
            validate(value, schema)
            return value
        except (KeyError, TypeError, ValueError, ValidationError):
            if attempt:
                raise ValueError("The local model returned an invalid result twice.")
            messages = messages + [{"role": "user", "content": "Regenerate the answer as one JSON object matching the supplied schema exactly."}]


def hardware():
    import psutil
    import subprocess
    import shutil
    memory = psutil.virtual_memory()
    gpu, vram = "Detection unavailable", None
    try:
        result = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                                         timeout=3, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        gpu, amount = result.splitlines()[0].rsplit(",", 1)
        vram = round(float(amount) / 1024, 1)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        if shutil.which("powershell"):
            try:
                gpu = subprocess.check_output(["powershell","-NoProfile","-Command","(Get-CimInstance Win32_VideoController).Name -join ', '"], timeout=5, text=True, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW).strip() or gpu
            except (OSError, subprocess.SubprocessError):
                pass
    available = max(memory.available / 2**30, vram or 0)
    return {"ram": round(memory.total / 2**30, 1), "available": round(memory.available / 2**30, 1),
            "gpu": gpu, "vram": vram, "recommended": "Power" if available >= 15 else "Standard" if available >= 9 else "Lite"}


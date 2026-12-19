from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import sys
import time
import uuid
import urllib.parse
import urllib.request

ROOT = Path(__file__).parent
RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", ROOT))
DATA = Path(os.environ.get("LOCAL_AGENT_DATA", str(ROOT / "data")))
DATA.mkdir(exist_ok=True)
MEMORY_FILE = DATA / "memory.json"
EVENTS_FILE = DATA / "events.json"
SETTINGS_FILE = DATA / "settings.json"

DEFAULT_SETTINGS = {
    "provider": "ollama",
    "base_url": "http://localhost:11434",
    "model": "qwen2.5vl:7b",
    "vision": True,
    "hearing": False,
    "autonomy": "confirm",
    "safe_mode": True,
}

def http_json(url, method="GET", payload=None, timeout=1.5):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def detect_models():
    found = []
    try:
        data = http_json("http://localhost:11434/api/tags")
        found.extend({"id": m.get("name"), "name": m.get("name"), "provider": "ollama", "label": "Ollama · 本機"} for m in data.get("models", []) if m.get("name"))
    except Exception:
        pass
    for base in ("http://localhost:1234/v1", "http://localhost:8000/v1"):
        try:
            data = http_json(base + "/models")
            found.extend({"id": m.get("id"), "name": m.get("id"), "provider": "openai-compatible", "base_url": base, "label": "OpenAI 相容 · 本機"} for m in data.get("data", []) if m.get("id"))
        except Exception:
            pass
    return found

def chat_with_model(body):
    settings = load_json(SETTINGS_FILE, DEFAULT_SETTINGS)
    model = body.get("model") or settings.get("model")
    message = body.get("message", "").strip()
    models = detect_models()
    selected = next((m for m in models if m["id"] == model), None)
    if selected and selected.get("provider") == "ollama":
        payload = {"model": model, "messages": [{"role": "user", "content": message}], "stream": False}
        data = http_json("http://localhost:11434/api/chat", "POST", payload, timeout=120)
        return data.get("message", {}).get("content", "")
    base = (selected or {}).get("base_url") or settings.get("base_url", "http://localhost:1234/v1").rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    payload = {"model": model, "messages": [{"role": "user", "content": message}], "stream": False}
    data = http_json(base + "/chat/completions", "POST", payload, timeout=120)
    return data.get("choices", [{}])[0].get("message", {}).get("content", "")

def load_json(path, default):
    if not path.exists():
        path.write_text(json.dumps(default, ensure_ascii=False, indent=2), encoding="utf-8")
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def event(kind, message, meta=None):
    events = load_json(EVENTS_FILE, [])
    events.insert(0, {"id": str(uuid.uuid4()), "time": time.strftime("%H:%M:%S"), "kind": kind, "message": message, "meta": meta or {}})
    save_json(EVENTS_FILE, events[:100])


def try_desktop(action, **kwargs):
    try:
        import pyautogui
    except ImportError:
        return False, "尚未安裝 pyautogui，這次操作只記錄在預覽模式。"
    try:
        if action == "move":
            pyautogui.moveTo(int(kwargs["x"]), int(kwargs["y"]), duration=0.2)
        elif action == "click":
            pyautogui.click()
        elif action == "type":
            pyautogui.write(kwargs.get("text", ""), interval=0.02)
        elif action == "screenshot":
            shot = DATA / "latest-screen.png"
            pyautogui.screenshot(str(shot))
            return True, str(shot)
        return True, "操作已執行"
    except Exception as exc:
        return False, str(exc)


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, payload):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _file(self, path, content_type):
        if not path.exists():
            self.send_error(404)
            return
        raw = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            return self._file(RESOURCE_ROOT / "index.html", "text/html; charset=utf-8")
        if parsed.path == "/styles.css":
            return self._file(RESOURCE_ROOT / "styles.css", "text/css; charset=utf-8")
        if parsed.path == "/app.js":
            return self._file(RESOURCE_ROOT / "app.js", "application/javascript; charset=utf-8")
        if parsed.path.startswith("/data/"):
            return self._file(ROOT / parsed.path.lstrip("/"), "application/octet-stream")
        if parsed.path == "/api/status":
            settings = load_json(SETTINGS_FILE, DEFAULT_SETTINGS)
            self._json(200, {"ok": True, "service": "local-agent-runtime", "model": settings["model"], "provider": settings["provider"], "time": time.strftime("%Y-%m-%d %H:%M:%S")})
            return
        if parsed.path == "/api/settings":
            self._json(200, load_json(SETTINGS_FILE, DEFAULT_SETTINGS))
            return
        if parsed.path == "/api/memory":
            self._json(200, load_json(MEMORY_FILE, []))
            return
        if parsed.path == "/api/events":
            self._json(200, load_json(EVENTS_FILE, []))
            return
        if parsed.path == "/api/models":
            self._json(200, {"models": detect_models(), "selected": load_json(SETTINGS_FILE, DEFAULT_SETTINGS).get("model")})
            return
        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            body = {}

        if parsed.path == "/api/settings":
            settings = load_json(SETTINGS_FILE, DEFAULT_SETTINGS)
            settings.update({k: v for k, v in body.items() if k in DEFAULT_SETTINGS})
            save_json(SETTINGS_FILE, settings)
            event("設定", "模型與安全設定已更新")
            return self._json(200, settings)

        if parsed.path == "/api/memory":
            memories = load_json(MEMORY_FILE, [])
            item = {"id": str(uuid.uuid4()), "text": body.get("text", ""), "tag": body.get("tag", "偏好"), "created": time.strftime("%Y-%m-%d %H:%M")}
            memories.insert(0, item)
            save_json(MEMORY_FILE, memories[:200])
            event("記憶", f"新增記憶：{item['text'][:40]}")
            return self._json(200, item)

        if parsed.path == "/api/task":
            prompt = body.get("prompt", "")
            event("任務", f"收到任務：{prompt[:80]}", {"status": "queued"})
            return self._json(200, {"id": str(uuid.uuid4()), "status": "queued", "message": "任務已加入佇列；目前為安全預覽模式。"})

        if parsed.path == "/api/chat":
            message = body.get("message", "").strip()
            if not message:
                return self._json(400, {"message": "訊息不可為空"})
            try:
                reply = chat_with_model(body)
                if not reply:
                    raise RuntimeError("模型沒有回覆內容")
                event("對話", f"完成一輪對話：{message[:60]}")
                return self._json(200, {"reply": reply, "model": body.get("model")})
            except Exception as exc:
                event("對話", f"模型尚未連線：{str(exc)[:100]}")
                return self._json(200, {"reply": "我已收到你的訊息，但目前找不到可用的本機模型。請先啟動 Ollama 或 LM Studio，再按重新偵測。", "error": str(exc)})

        if parsed.path == "/api/desktop":
            action = body.get("action", "")
            settings = load_json(SETTINGS_FILE, DEFAULT_SETTINGS)
            if settings.get("safe_mode") and action in {"click", "type"} and not body.get("confirmed"):
                return self._json(409, {"ok": False, "requires_confirmation": True, "message": "安全模式要求先確認滑鼠/鍵盤操作。"})
            ok, message = try_desktop(action, **body)
            event("桌面操作", f"{action}: {message}", {"ok": ok})
            return self._json(200, {"ok": ok, "message": message})

        self.send_error(404)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    event("系統", f"Local Agent Runtime 啟動於 http://127.0.0.1:{port}")
    print(f"Local Agent Runtime: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

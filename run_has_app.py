import threading, webview
from approved_tasks import run_task

def trigger_tiktok():
    threading.Thread(target=lambda: print(run_task("tiktok")), daemon=True).start()

HTML = """<!doctype html><html><body style="font-family:sans-serif;background:#0f172a;color:#fff;display:flex;height:100vh;align-items:center;justify-content:center"><button onclick="pywebview.api.start_tiktok()" style="padding:16px 28px;font-size:18px;background:#2563eb;color:#fff;border:0;border-radius:10px;cursor:pointer">CONTINUE WITH TIKTOK -&gt;</button></body></html>"""

class Api:
    def start_tiktok(self):
        trigger_tiktok()
        return {"ok": True}

if __name__ == "__main__":
    api = Api()
    w = webview.create_window("HAS Automation", html=HTML, js_api=api, width=480, height=280)
    webview.start()

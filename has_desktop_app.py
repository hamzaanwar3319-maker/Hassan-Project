import os
import sys
import threading
from pathlib import Path
import webview

def resource_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent

ROOT = resource_root()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from approved_tasks import run_task  # noqa: E402

HTML = """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    body { font-family: Segoe UI, sans-serif; background: #0b1220; color: #f8fafc; margin: 0; display: flex; height: 100vh; align-items: center; justify-content: center; }
    .card { width: 440px; padding: 28px; border-radius: 14px; background: #111827; border: 1px solid #1f2937; text-align: center; }
    button { width: 100%; padding: 15px 22px; font-size: 16px; font-weight: 700; background: #2563eb; color: #fff; border: 0; border-radius: 10px; cursor: pointer; }
    button:disabled { opacity: 0.6; cursor: not-allowed; }
    #status { margin-top: 16px; font-size: 13px; color: #93c5fd; word-break: break-word; min-height: 36px; }
  </style>
</head>
<body>
  <div class="card">
    <h3>HAS Automation</h3>
    <input id="fileInput" type="file" style="margin-bottom:14px;color:#cbd5e1;" />
    <button id="btn" onclick="startTask()">CONTINUE WITH TIKTOK -&gt;</button>
    <div id="status">Ready</div>
  </div>
  <script>
    async function startTask() {
      const btn = document.getElementById("btn");
      const status = document.getElementById("status");
      let filePath = window.__selectedFilePath || null;
      if (!filePath) {
        filePath = await window.pywebview.api.pick_file();
        window.__selectedFilePath = filePath;
      }
      if (!filePath) {
        status.textContent = "Numbers file select karna zaroori hai.";
        btn.disabled = false;
        return;
      }
      btn.disabled = true;
      status.textContent = "Starting TikTok automation...";
      try {
        const res = await window.pywebview.api.start_tiktok(filePath);
        status.textContent = JSON.stringify(res);
      } catch (err) {
        status.textContent = "Error: " + err;
      } finally {
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>"""

class DesktopApi:
    def __init__(self):
        self._last = {"status": "idle"}
        self._selected_file = None

    def pick_file(self):
        win = webview.windows[0] if webview.windows else None
        if not win:
            return None
        dialog_type = getattr(webview, "FileDialog", None)
        if dialog_type is not None:
            files = win.create_file_dialog(dialog_type.OPEN, allow_multiple=False)
        else:
            files = win.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False)
        if not files:
            return None
        self._selected_file = files[0]
        return self._selected_file

    def start_tiktok(self, input_file=None):
        chosen = input_file or getattr(self, "_selected_file", None)
        if not chosen:
            return {"status": "error", "message": "Pehle numbers file select karein."}
        def _worker():
            try:
                self._last = run_task("tiktok", input_file)
            except TypeError:
                self._last = run_task("tiktok")
            except Exception as exc:
                self._last = {"status": "error", "message": str(exc)}
        threading.Thread(target=_worker, daemon=True).start()
        return {"status": "triggered", "input_file": input_file}

if __name__ == "__main__":
    api = DesktopApi()
    webview.create_window("HAS Automation", html=HTML, js_api=api, width=520, height=340)
    webview.start()

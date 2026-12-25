import threading, time, webview
from app import app

def _run_server():
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

if __name__ == "__main__":
    threading.Thread(target=_run_server, daemon=True).start()
    time.sleep(1.5)
    webview.create_window("HAS Automation", "http://127.0.0.1:5000", width=1200, height=800)
    webview.start()

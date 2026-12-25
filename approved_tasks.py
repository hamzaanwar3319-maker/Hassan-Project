from pathlib import Path
import threading
from automation.tiktok_automation import run_tiktok

ALLOWED_EXTENSIONS = {".csv", ".txt", ".json", ".mp4"}

def _safe_runner(file_path: str):
    try:
        run_tiktok(input_file=file_path)
    except Exception as exc:
        print(f"TikTok task error: {exc}")

def start_tiktok(input_file: str | None = None):
    if not input_file:
        return {"status": "error", "message": "Pehle required file upload karein."}
    path = Path(input_file)
    if not path.exists() or not path.is_file():
        return {"status": "error", "message": "Uploaded file maujogd nahi hai."}
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return {"status": "error", "message": f"Unsupported file type: {path.suffix}"}
    worker = threading.Thread(target=_safe_runner, args=(str(path),), daemon=True)
    worker.start()
    return {"status": "started", "task": "tiktok", "file": str(path)}

APPROVED_TASKS = {
    "tiktok": start_tiktok,
}

def run_task(task_name, *args, **kwargs):
    if task_name not in APPROVED_TASKS:
        raise KeyError(f"Unknown approved task: {task_name}")
    handler = APPROVED_TASKS[task_name]
    try:
        return handler(*args, **kwargs)
    except TypeError:
        return handler()

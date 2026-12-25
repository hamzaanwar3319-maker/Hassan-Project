from pathlib import Path

def run_tiktok(input_file=None):
    if not input_file:
        return {"status": "error", "code": "NO_FILE", "message": "Pehle required file upload karein."}
    path = Path(input_file)
    if not path.exists() or not path.is_file():
        return {"status": "error", "code": "FILE_NOT_FOUND", "message": f"File nahi mili: {path}"}
    url = "https://www.tiktok.com/signup"
    return {"status": "ready", "url": url, "file": str(path)}

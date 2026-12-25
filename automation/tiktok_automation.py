from pathlib import Path

def run_tiktok(input_file: str | None = None):
    if not input_file:
        raise ValueError("Required file select nahi ki gayi.")
    path = Path(input_file)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"File nahi mili: {path}")
    print(f"TikTok automation started with file: {path}")
    return {"status": "completed", "file": str(path)}

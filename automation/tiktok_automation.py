from pathlib import Path
import re

def load_phone_numbers(input_file):
    if not input_file:
        raise ValueError("Numbers file required hai.")
    path = Path(input_file)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Numbers file nahi mili: {path}")

    raw_text = path.read_text(encoding="utf-8", errors="replace")
    numbers = []
    for line in raw_text.splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.lower() in {"phone", "number", "numbers", "mobile"}:
            continue
        # CSV/comma-separated values bhi support karein
        for token in re.split(r"[,;\t]+", cleaned):
            token = token.strip().strip('"').strip("'")
            digits = re.sub(r"[^0-9+]", "", token)
            if len(re.sub(r"\D", "", digits)) >= 7 and digits not in numbers:
                numbers.append(digits)

    if not numbers:
        raise ValueError("Uploaded file mein koi valid phone number nahi mila.")
    return numbers

def run_tiktok(input_file=None):
    numbers = load_phone_numbers(input_file)
    url = "https://www.tiktok.com/signup"
    # Apna actual browser/Selenium signup flow yahan `numbers` list ke saath chalayein
    return {
        "status": "started",
        "url": url,
        "count": len(numbers),
        "numbers": numbers,
        "file": str(Path(input_file)),
    }

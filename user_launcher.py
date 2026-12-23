"""Open the HAS user workspace hosted by the Admin PC."""
import json, os, sys, webbrowser
from pathlib import Path
from urllib.parse import urlparse

def folder():
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent

def valid_url(value):
    value = value.strip().rstrip("/")
    parsed = urlparse(value)
    return value if parsed.scheme in ("http", "https") and parsed.netloc else None

def main():
    config = folder() / "has_user_config.json"
    saved = ""
    if config.exists():
        try:
            saved = json.loads(config.read_text(encoding="utf-8")).get("server_url", "")
        except Exception:
            pass
    server = valid_url(os.getenv("HAS_SERVER_URL", "")) or valid_url(saved)
    if not server:
        print("HAS — Hassan Automation System")
        print("Enter the Admin PC Tailscale address, e.g. http://100.x.y.z:5000")
        server = valid_url(input("HAS server URL: "))
        if not server:
            print("Invalid URL.")
            input("Press Enter to exit...")
            return
        try:
            config.write_text(json.dumps({"server_url": server}, indent=2), encoding="utf-8")
        except OSError:
            pass
    webbrowser.open(server + "/login")

if __name__ == "__main__":
    main()

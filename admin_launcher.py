"""Run the HAS server on the Admin PC's Tailscale interface."""
import os, subprocess, threading, webbrowser
from app import app, db
from waitress import serve

PORT = int(os.getenv("HAS_PORT", "5000"))

def get_tailscale_ip():
    commands = [
        ["tailscale", "ip", "-4"],
        [r"C:\Program Files\Tailscale\tailscale.exe", "ip", "-4"],
    ]
    for command in commands:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=5, check=True)
            ip = result.stdout.strip().splitlines()[0]
            if ip.startswith("100."):
                return ip
        except Exception:
            continue
    return None

def main():
    ip = get_tailscale_ip()
    if not ip:
        print("Tailscale IPv4 not found. Install/sign in to Tailscale and restart HAS Admin.")
        input("Press Enter to exit...")
        return
    with app.app_context():
        db.create_all()
    url = f"http://{ip}:{PORT}"
    print("HAS Admin server is running at:", url)
    print("Keep this PC on and HAS Admin running while users connect.")
    threading.Timer(1.2, lambda: webbrowser.open(url + "/login")).start()
    serve(app, host=ip, port=PORT, threads=8)

if __name__ == "__main__":
    main()

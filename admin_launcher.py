"""Run the HAS server on the Admin PC's Tailscale interface."""
import os
import subprocess
import threading
import webbrowser
import sys
from pathlib import Path
from dotenv import load_dotenv

_env_path = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent) / ".env"
load_dotenv(_env_path)

from app import app, db, User
from waitress import serve
from werkzeug.security import generate_password_hash

PORT = int(os.getenv("HAS_PORT", "5000"))


def show_error(title, message):
    """Show an error in a GUI build without relying on stdin/stdout."""
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message, parent=root)
        root.destroy()
    except Exception:
        # In case the GUI subsystem is unavailable, fail gracefully.
        pass


def get_tailscale_ip():
    commands = [
        ["tailscale", "ip", "-4"],
        [r"C:\\Program Files\\Tailscale\\tailscale.exe", "ip", "-4"],
    ]
    for command in commands:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=5, check=True)
            lines = result.stdout.strip().splitlines()
            if lines:
                ip = lines[0].strip()
                if ip.startswith("100."):
                    return ip
        except Exception:
            continue
    return None


def main():
    ip = get_tailscale_ip()
    if not ip:
        show_error(
            "HAS Admin - Tailscale not connected",
            "Tailscale IPv4 address nahi mila. Tailscale install/sign in karein, "
            "connection check karein, phir HAS-Admin dobara start karein."
        )
        return

    with app.app_context():
        db.create_all()
        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "")
        if admin_email and admin_password and not User.query.filter_by(email=admin_email).first():
            db.session.add(User(
                name="HAS Administrator",
                email=admin_email,
                password_hash=generate_password_hash(admin_password),
                is_admin=True
            ))
            db.session.commit()
        elif not admin_email or not admin_password:
            show_error(
                "HAS Admin - Configuration required",
                ".env file mein ADMIN_EMAIL aur ADMIN_PASSWORD set karein, "
                "phir HAS-Admin dobara start karein."
            )
            return

    url = f"http://{ip}:{PORT}"
    threading.Timer(1.2, lambda: webbrowser.open(url + "/login")).start()
    serve(app, host=ip, port=PORT, threads=8)


if __name__ == "__main__":
    main()

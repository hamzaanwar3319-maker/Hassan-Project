"""Run the HAS server on the Admin PC's Tailscale interface."""
import os
import secrets
import shutil
import subprocess
import threading
import webbrowser
import sys
from pathlib import Path
from dotenv import load_dotenv

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
ENV_PATH = APP_DIR / ".env"


def env_quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "") + '"'


def show_message(title, message, kind="error"):
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        if kind == "info":
            messagebox.showinfo(title, message, parent=root)
        else:
            messagebox.showerror(title, message, parent=root)
        root.destroy()
    except Exception:
        pass


def first_run_setup():
    """Collect admin credentials on first launch and write a private .env file."""
    try:
        import tkinter as tk
        from tkinter import messagebox
    except Exception:
        show_message("HAS Admin setup", "Tkinter setup window could not be opened.")
        return False

    root = tk.Tk()
    root.title("HAS Admin - First-time setup")
    root.geometry("480x440")
    root.resizable(True, True)
    root.minsize(480, 440)
    root.configure(bg="#0d1b2d")
    frame = tk.Frame(root, bg="#0d1b2d", padx=28, pady=22)
    frame.pack(fill="both", expand=True)
    root.update_idletasks()
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = max(0, (screen_width - 480) // 2)
    y = max(0, (screen_height - 440) // 2)
    root.geometry(f"480x440+{x}+{y}")
    tk.Label(frame, text="Set up HAS Administrator", bg="#0d1b2d", fg="white",
             font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 8))
    tk.Label(frame, text="Create the email and password used to sign in to the Admin panel.",
             bg="#0d1b2d", fg="#b9c9da", wraplength=370, justify="left").pack(anchor="w", pady=(0, 16))
    tk.Label(frame, text="Admin email", bg="#0d1b2d", fg="white").pack(anchor="w")
    email_entry = tk.Entry(frame, font=("Segoe UI", 10))
    email_entry.pack(fill="x", ipady=6, pady=(4, 10))
    tk.Label(frame, text="Admin password (at least 12 characters)", bg="#0d1b2d", fg="white").pack(anchor="w")
    password_entry = tk.Entry(frame, show="*", font=("Segoe UI", 10))
    password_entry.pack(fill="x", ipady=6, pady=(4, 10))
    tk.Label(frame, text="Confirm password", bg="#0d1b2d", fg="white").pack(anchor="w")
    confirm_entry = tk.Entry(frame, show="*", font=("Segoe UI", 10))
    confirm_entry.pack(fill="x", ipady=6, pady=(4, 14))
    result = {"saved": False}

    def save():
        email = email_entry.get().strip().lower()
        password = password_entry.get()
        confirm = confirm_entry.get()
        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            messagebox.showerror("Invalid email", "Enter a valid email address.", parent=root)
            return
        if len(password) < 12:
            messagebox.showerror("Weak password", "Use at least 12 characters.", parent=root)
            return
        if password != confirm:
            messagebox.showerror("Password mismatch", "The passwords do not match.", parent=root)
            return
        secret_key = secrets.token_urlsafe(48)
        data = (
            f"SECRET_KEY={env_quote(secret_key)}\n"
            f"ADMIN_EMAIL={env_quote(email)}\n"
            f"ADMIN_PASSWORD={env_quote(password)}\n"
        )
        try:
            ENV_PATH.write_text(data, encoding="utf-8")
            try:
                os.chmod(ENV_PATH, 0o600)
            except OSError:
                pass
        except OSError as exc:
            messagebox.showerror("Cannot save setup", f"Could not write .env beside HAS-Admin.exe: {exc}", parent=root)
            return
        result["saved"] = True
        root.destroy()

    tk.Button(frame, text="SAVE AND START HAS", command=save, bg="#267bd1", fg="white",
              relief="flat", font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", ipady=9)
    root.mainloop()
    return result["saved"]


load_dotenv(ENV_PATH, override=True)
from app import app, db, User
from waitress import serve
from werkzeug.security import generate_password_hash

PORT = int(os.getenv("HAS_PORT", "5000"))


def get_tailscale_ip():
    commands = []
    executable = shutil.which("tailscale")
    if executable:
        commands.append([executable, "ip", "-4"])
    commands.append([r"C:\Program Files\Tailscale\tailscale.exe", "ip", "-4"])
    for command in commands:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=8, check=True)
            lines = result.stdout.strip().splitlines()
            if lines:
                ip = lines[0].strip()
                if ip.startswith("100."):
                    return ip
        except Exception:
            continue
    return None


def main():
    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "")
    if not admin_email or not admin_password:
        if not first_run_setup():
            return
        load_dotenv(ENV_PATH, override=True)
        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "")

    ip = get_tailscale_ip()
    if not ip:
        show_message(
            "HAS Admin - Tailscale not connected",
            "Tailscale IPv4 address nahi mila. Tailscale install/sign in karein, "
            "connection check karein, phir HAS-Admin dobara start karein."
        )
        return

    with app.app_context():
        db.create_all()
        existing = User.query.filter_by(email=admin_email).first()
        if not existing:
            db.session.add(User(
                name="HAS Administrator",
                email=admin_email,
                password_hash=generate_password_hash(admin_password),
                is_admin=True
            ))
            db.session.commit()
        elif not existing.is_admin:
            show_message(
                "HAS Admin - Email already registered",
                "Ye email pehle normal user ke taur par registered hai. Admin setup ke liye doosra email use karein."
            )
            return

    url = f"http://{ip}:{PORT}"
    threading.Timer(1.2, lambda: webbrowser.open(url + "/login")).start()
    serve(app, host=ip, port=PORT, threads=8)


if __name__ == "__main__":
    main()

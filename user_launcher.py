"""HAS User desktop launcher with a user-PC local task engine."""
import json, os, sys, webbrowser, threading
from pathlib import Path
from urllib.parse import urlparse
import tkinter as tk
from tkinter import messagebox
from local_worker import serve_local_worker

def folder():
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent

def valid_url(value):
    value = value.strip().rstrip("/")
    parsed = urlparse(value)
    if parsed.scheme in ("http", "https") and parsed.netloc and not parsed.username and not parsed.password:
        return value
    return None

def main():
    config = folder() / "has_user_config.json"
    saved = ""
    if config.exists():
        try:
            saved = json.loads(config.read_text(encoding="utf-8")).get("server_url", "")
        except Exception:
            pass
    initial = valid_url(os.getenv("HAS_SERVER_URL", "")) or valid_url(saved) or ""

    root = tk.Tk()
    root.title("HAS | Hassan Automation System")
    root.geometry("470x310")
    root.resizable(False, False)
    root.configure(bg="#07111f")
    card = tk.Frame(root, bg="#0d1b2d", padx=30, pady=27)
    card.pack(fill="both", expand=True, padx=18, pady=18)
    tk.Label(card, text="HAS", bg="#0d1b2d", fg="#5aa7ff",
             font=("Segoe UI", 24, "bold")).pack(anchor="w")
    tk.Label(card, text="HASSAN AUTOMATION SYSTEM", bg="#0d1b2d", fg="#edf5ff",
             font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 18))
    tk.Label(card, text="Admin server address", bg="#0d1b2d", fg="#a9bdd3",
             font=("Segoe UI", 10)).pack(anchor="w")
    entry = tk.Entry(card, bg="#081524", fg="#edf5ff", insertbackground="white",
                     relief="flat", font=("Segoe UI", 11))
    entry.pack(fill="x", ipady=10, pady=(7, 8))
    entry.insert(0, initial)
    tk.Label(card, text="Example: http://100.x.y.z:5000 | Tailscale must be connected",
             bg="#0d1b2d", fg="#8fa4bd", font=("Segoe UI", 8)).pack(anchor="w")

    def connect():
        server = valid_url(entry.get())
        if not server:
            messagebox.showerror("Invalid address", "Enter the Admin PC address, including http:// and port.")
            return
        try:
            config.write_text(json.dumps({"server_url": server}, indent=2), encoding="utf-8")
        except OSError:
            messagebox.showwarning("Not saved", "Could not save the address. It will still open this time.")
        try:
            threading.Thread(target=serve_local_worker, args=(server,), daemon=True).start()
        except OSError as exc:
            messagebox.showerror("Local engine error", f"Could not start local task engine: {exc}")
            return
        webbrowser.open(server + "/login")
        root.destroy()

    tk.Button(card, text="CONNECT TO HAS  →", command=connect, bg="#267bd1", fg="white",
              activebackground="#4ca4ff", activeforeground="white", relief="flat",
              font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", ipady=9, pady=(18, 0))
    root.mainloop()

if __name__ == "__main__":
    main()

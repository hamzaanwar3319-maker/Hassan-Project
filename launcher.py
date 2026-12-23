"""HAS Windows launcher: starts the installed client and opens the online workspace.
Set HAS_URL to your deployed HTTPS site before building the EXE.
"""
import os, sys, webbrowser
from tkinter import Tk, messagebox

APP_URL = os.getenv("HAS_URL", "https://YOUR-HAS-DOMAIN.example/login")

def main():
    if "YOUR-HAS-DOMAIN" in APP_URL:
        root = Tk(); root.withdraw()
        messagebox.showwarning("HAS setup required", "HAS online URL is not configured yet. Set HAS_URL to your deployed HTTPS address, then rebuild the launcher.")
        root.destroy()
        return
    webbrowser.open(APP_URL, new=2)

if __name__ == "__main__":
    main()

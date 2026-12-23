# HAS Option B — separate computers over Tailscale

No purchased domain or public hosting is needed. The Admin PC is the private server; user PCs connect through Tailscale.

## 1. Connect the computers
1. Install Tailscale on the Admin PC and every User PC.
2. Sign in all devices to the same Tailscale network (tailnet).
3. Authorize each device in the Tailscale admin console. Only invite/authorize people and devices you trust.
4. Keep Tailscale running on all computers.

## 2. Build the applications
On a Windows PC with Python 3.11+ installed, open this project folder and run build_exe.bat. It creates:
- dist\HAS-Admin.exe
- dist\HAS-User.exe

## 3. Admin PC
1. Copy HAS-Admin.exe and a privately configured .env file to the Admin PC.
2. Create .env from .env.example. Set a long random SECRET_KEY, ADMIN_EMAIL and unique strong ADMIN_PASSWORD.
3. Install the Python requirements in the source folder and initialize the database once with: flask --app app init-db.
4. Install/sign in to Tailscale, then run HAS-Admin.exe.
5. The app prints the Admin PC's Tailscale IPv4 address and opens the login page.

Keep the Admin PC powered on, connected to the internet, and HAS-Admin running whenever users need access.

## 4. User PCs
1. Install/sign in to Tailscale and authorize each device in the same tailnet.
2. Copy and run HAS-User.exe.
3. On first launch, enter the Admin PC address printed by HAS-Admin, for example http://100.x.y.z:5000.
4. The launcher opens the login/key page in the user's default browser.

## Important
- All devices must be authorized in the same Tailscale network. Tailscale access is separate from HAS access keys.
- Password reset emails require valid SMTP settings. Set APP_URL in .env to the Admin PC Tailscale URL so the reset link is reachable.
- Traffic is encrypted by Tailscale. Do not expose port 5000 publicly or router-port-forward it.
- This is an early starter, not hardened commercial software. Add CSRF protection, rate limiting, audit logs, backups, and concurrency testing before real users.
- Automation is a placeholder for permitted workflows; no bulk TikTok account creation or platform restriction bypass is included.

# HAS — Hassan Automation System

HAS is designed as two separate Windows applications for different computers:
- **HAS-Admin.exe** runs the private server and admin workspace on the Admin PC.
- **HAS-User.exe** opens the user workspace in the user's browser on each User PC.

The computers connect through a private Tailscale network. No purchased domain or public hosting is required. Internet access and Tailscale are required, and the Admin PC must stay powered on while users connect.

## Features in this starter
- Admin can generate 1–10 unique one-time keys per request.
- Users redeem a key and register with name, email, and password.
- Admin can revoke/restore user access and disable unused keys.
- Password reset links can be emailed (SMTP configuration required).
- Passwords and reset tokens are stored as hashes.
- Responsive dark-blue interface and HAS monogram branding.

## Build on Windows
1. Install Python 3.11+.
2. Run `build_exe.bat`.
3. Find `dist\\HAS-Admin.exe` and `dist\\HAS-User.exe`.

## Network and first setup
Follow [TAILSCALE_SETUP.md](TAILSCALE_SETUP.md). All computers must be authorized in the same Tailscale tailnet. Configure a private `.env` file on the Admin PC with a strong SECRET_KEY, ADMIN_EMAIL, ADMIN_PASSWORD, and SMTP credentials if password reset email is needed. Never commit the real `.env` file.

## Security and scope
This is an early starter, not a production-hardened commercial release. Before real users, add CSRF protection, rate limiting, audit logs, backups, stronger key-redemption concurrency controls, and deployment testing. Do not expose port 5000 publicly or router-port-forward it. The automation workspace is a placeholder for permitted workflows; it does not include bulk TikTok account creation or platform restriction bypass.

# HAS — Hassan Automation System

HAS is a two-part Windows workspace:
- **HAS-Admin.exe** runs the private server and admin controls on the Admin PC.
- **HAS-User.exe** is a small launcher for the User PC and opens the secure workspace in the browser.

The computers connect over a private Tailscale network. No purchased domain or public hosting is required. Internet access and Tailscale are required, and the Admin PC must remain on while users connect.

## Included features
- Admin can generate 1–10 unique one-time access keys per request.
- Users redeem a key and register with name, email, and password.
- Admin can disable/restore user access and unused keys.
- Password reset links by email (SMTP configuration required).
- TXT/CSV number-file upload (UTF-8; max 2 MB and 10,000 entries).
- Upload first, then press **Start Processing** to run local number-format checks and duplicate detection.
- Downloadable masked CSV reports and processing history.
- Admin can view recent file-check summaries.
- Passwords and reset tokens are stored as hashes.

## Important scope boundary
The file workspace currently performs local file validation only. The Start Processing button runs the built-in format and duplicate checks; it does not contact phone numbers, send verification codes, create social-media accounts, or automate third-party signup flows. The original user-supplied Selenium snippet remains separate and is not included as an executable automation task.

## Build on Windows
1. Install Python 3.11+.
2. Run `build_exe.bat`.
3. Find `dist\\HAS-Admin.exe` and `dist\\HAS-User.exe`.

## Network and first setup
Follow [TAILSCALE_SETUP.md](TAILSCALE_SETUP.md). All computers must be authorized in the same Tailscale tailnet. Configure a private `.env` file on the Admin PC with a strong `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`. Add SMTP settings if password-reset email is required. Never commit the real `.env` file.

## Security notes
This is an early release, not a security-audited commercial product. Use only with trusted Tailscale devices. Before handling sensitive or high-volume data, add CSRF protection, rate limiting, audit logging, automated backups, and independent security testing. Do not expose port 5000 publicly or router-port-forward it.

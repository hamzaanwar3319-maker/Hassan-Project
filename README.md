# HAS — Hassan Automation System

A starter implementation for online key-based access management, an admin dashboard, user registration, account activation/revocation, and email password reset. The Windows launcher opens the hosted workspace; authentication and user data remain online.

## Features
- Admin can generate 1–10 unique one-time keys per request.
- Users redeem a key, then register with name, email, and password.
- Admin can revoke/restore user access and disable unused keys.
- Password reset links are emailed and expire after 30 minutes.
- Passwords and reset tokens are stored as hashes.
- Responsive dark-blue interface and original HAS monogram.

## Local development
1. Install Python 3.11+.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`; set a strong `SECRET_KEY`, admin email, and admin password.
4. Initialize the database: `flask --app app init-db`.
5. Run `python app.py` and open http://127.0.0.1:5000.

## Deployment before real users
Deploy behind HTTPS with a production WSGI server, PostgreSQL, persistent secret environment variables, SMTP credentials, backups, rate limiting, CSRF protection, and monitoring. Set `APP_URL` to the public HTTPS URL. Do not use development defaults in production. This is a starter, not a hardened production deployment.

## Windows launcher
Set `HAS_URL` to the deployed HTTPS login URL, then run `build_exe.bat`. The generated `dist/HAS.exe` opens the online login page. The EXE is a launcher, not a local automation engine.

## Automation scope
The workspace intentionally contains no TikTok bulk-account-creation or platform-restriction-bypass code. A permitted automation module can be integrated once its authorized target and workflow are defined.

import os, secrets, string, sys, csv, io, re, hashlib, base64
from pathlib import Path
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import urljoin, urlencode
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from cryptography.fernet import Fernet
import requests

load_dotenv()
# PyInstaller stores bundled templates/static in _MEIPASS; keep writable data beside the EXE.
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(RESOURCE_DIR / "templates"), static_folder=str(RESOURCE_DIR / "static"))
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-me")
_default_db = (APP_DIR / "has.db").as_posix()
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///" + _default_db)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER", "localhost"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", "587")),
    MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "true").lower() == "true",
    MAIL_USERNAME=os.getenv("MAIL_USERNAME") or None,
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD") or None,
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", "HAS Support <support@example.com>"),
)
db = SQLAlchemy(app)
mail = Mail(app)

def token_cipher():
    digest = hashlib.sha256(app.config["SECRET_KEY"].encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))

def encrypt_token(value):
    return token_cipher().encrypt(value.encode("utf-8")).decode("ascii")


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class AccessKey(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    active = db.Column(db.Boolean, default=True, nullable=False)
    used_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class NumberJob(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    total = db.Column(db.Integer, default=0, nullable=False)
    valid = db.Column(db.Integer, default=0, nullable=False)
    invalid = db.Column(db.Integer, default=0, nullable=False)
    duplicates = db.Column(db.Integer, default=0, nullable=False)
    report = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class StagedUpload(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class TikTokAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False, index=True)
    open_id = db.Column(db.String(128), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(255), nullable=True)
    avatar_url = db.Column(db.Text, nullable=True)
    access_token_encrypted = db.Column(db.Text, nullable=False)
    refresh_token_encrypted = db.Column(db.Text, nullable=False)
    access_token_expires_at = db.Column(db.Integer, nullable=True)
    refresh_token_expires_at = db.Column(db.Integer, nullable=True)
    connected_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class ResetToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    token_hash = db.Column(db.String(255), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False, nullable=False)

def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        u = current_user()
        if not u or not u.active:
            session.clear()
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        u = current_user()
        if not u or not u.active or not u.is_admin:
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def make_key():
    alphabet = string.digits
    return "KEY" + "".join(secrets.choice(alphabet) for _ in range(12))

@app.get("/")
def home():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        key = request.form.get("access_key", "").strip().upper()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if key:
            item = AccessKey.query.filter_by(code=key, active=True, used_by=None).first()
            if not item:
                flash("Key invalid, inactive, or already used.", "error")
            else:
                session["pending_key"] = item.code
                return redirect(url_for("register"))
        else:
            user = User.query.filter_by(email=email).first()
            if user and user.active and check_password_hash(user.password_hash, password):
                session["user_id"] = user.id
                return redirect(url_for("admin" if user.is_admin else "dashboard"))
            flash("Email or password is incorrect, or access is disabled.", "error")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    code = session.get("pending_key")
    item = AccessKey.query.filter_by(code=code, active=True, used_by=None).first() if code else None
    if not item:
        session.pop("pending_key", None)
        flash("Please enter a valid unused access key first.", "error")
        return redirect(url_for("login"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(name) < 2 or "@" not in email or len(password) < 10:
            flash("Enter a valid name/email and a password of at least 10 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("This email is already registered.", "error")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.flush()
            item.used_by = user.id
            db.session.commit()
            session.pop("pending_key", None)
            session["user_id"] = user.id
            return redirect(url_for("dashboard"))
    return render_template("register.html", key=code)

@app.get("/dashboard")
@login_required
def dashboard():
    u = current_user()
    if u.is_admin:
        return redirect(url_for("admin"))
    tiktok_account = TikTokAccount.query.filter_by(user_id=u.id).first()
    return render_template("dashboard.html", user=u, tiktok_account=tiktok_account)

@app.get("/auth/tiktok")
@login_required
def tiktok_login():
    u = current_user()
    if u.is_admin:
        return redirect(url_for("admin"))
    client_key = os.getenv("TIKTOK_CLIENT_KEY", "").strip()
    redirect_uri = os.getenv("TIKTOK_REDIRECT_URI", "").strip()
    if not client_key or not redirect_uri:
        flash("TikTok Login is not configured yet. Admin must set TIKTOK_CLIENT_KEY and the HTTPS TIKTOK_REDIRECT_URI.", "error")
        return redirect(url_for("dashboard"))
    state = secrets.token_urlsafe(32)
    session["tiktok_oauth_state"] = state
    params = {
        "client_key": client_key,
        "response_type": "code",
        "scope": "user.info.basic",
        "redirect_uri": redirect_uri,
        "state": state,
    }
    return redirect("https://www.tiktok.com/v2/auth/authorize/?" + urlencode(params))


@app.get("/auth/tiktok/callback")
@login_required
def tiktok_callback():
    u = current_user()
    if u.is_admin:
        return redirect(url_for("admin"))
    expected_state = session.pop("tiktok_oauth_state", None)
    returned_state = request.args.get("state", "")
    if not expected_state or not secrets.compare_digest(expected_state, returned_state):
        flash("TikTok login could not be verified. Please try again.", "error")
        return redirect(url_for("dashboard"))
    if request.args.get("error"):
        flash("TikTok authorization was not completed: " + request.args.get("error_description", request.args.get("error")), "error")
        return redirect(url_for("dashboard"))

    code = request.args.get("code", "")
    client_key = os.getenv("TIKTOK_CLIENT_KEY", "").strip()
    client_secret = os.getenv("TIKTOK_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("TIKTOK_REDIRECT_URI", "").strip()
    if not code or not client_key or not client_secret or not redirect_uri:
        flash("TikTok login configuration or authorization response is incomplete.", "error")
        return redirect(url_for("dashboard"))

    try:
        token_response = requests.post(
            "https://open.tiktokapis.com/v2/oauth/token/",
            data={
                "client_key": client_key,
                "client_secret": client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=20,
        )
        token_data = token_response.json()
        if token_response.status_code != 200 or token_data.get("error", "ok") != "ok":
            app.logger.warning("TikTok token exchange failed: %s", token_data.get("error_description", token_response.status_code))
            flash("TikTok could not complete login. Please try again.", "error")
            return redirect(url_for("dashboard"))

        access_token = token_data["access_token"]
        profile_response = requests.get(
            "https://open.tiktokapis.com/v2/user/info/",
            params={"fields": "open_id,display_name,avatar_url"},
            headers={"Authorization": "Bearer " + access_token},
            timeout=20,
        )
        profile_data = profile_response.json()
        if profile_response.status_code != 200 or profile_data.get("error", {}).get("code") != "ok":
            app.logger.warning("TikTok profile request failed: %s", profile_data.get("error", {}).get("message", profile_response.status_code))
            flash("TikTok login succeeded, but the basic profile could not be read.", "error")
            return redirect(url_for("dashboard"))

        profile = profile_data.get("data", {}).get("user", {})
        open_id = profile.get("open_id")
        if not open_id:
            flash("TikTok did not return a user identifier.", "error")
            return redirect(url_for("dashboard"))
        linked_elsewhere = TikTokAccount.query.filter_by(open_id=open_id).first()
        if linked_elsewhere and linked_elsewhere.user_id != u.id:
            flash("This TikTok account is already linked to another HAS user.", "error")
            return redirect(url_for("dashboard"))

        account = TikTokAccount.query.filter_by(user_id=u.id).first()
        if not account:
            account = TikTokAccount(user_id=u.id, open_id=open_id)
            db.session.add(account)
        account.open_id = open_id
        account.display_name = profile.get("display_name", "")
        account.avatar_url = profile.get("avatar_url", "")
        account.access_token_encrypted = encrypt_token(access_token)
        account.refresh_token_encrypted = encrypt_token(token_data.get("refresh_token", ""))
        account.access_token_expires_at = int(datetime.now(timezone.utc).timestamp()) + int(token_data.get("expires_in", 0))
        account.refresh_token_expires_at = int(datetime.now(timezone.utc).timestamp()) + int(token_data.get("refresh_expires_in", 0))
        db.session.commit()
        flash("TikTok account connected successfully.", "success")
    except (requests.RequestException, ValueError, KeyError):
        app.logger.exception("TikTok Login Kit callback failed")
        flash("TikTok login could not be completed due to a connection or response error.", "error")
    return redirect(url_for("dashboard"))


@app.route("/jobs", methods=["GET", "POST"])
@login_required
def jobs():
    u = current_user()
    if u.is_admin:
        return redirect(url_for("admin"))
    if request.method == "POST":
        upload = request.files.get("numbers_file")
        if not upload or not upload.filename:
            flash("Choose a TXT or CSV file first.", "error")
            return redirect(url_for("jobs"))
        filename = secure_filename(upload.filename)
        if not filename or not filename.lower().endswith((".txt", ".csv")):
            flash("Only TXT and CSV files are supported.", "error")
            return redirect(url_for("jobs"))
        raw = upload.read(2 * 1024 * 1024 + 1)
        if len(raw) > 2 * 1024 * 1024:
            flash("File is too large. Maximum size is 2 MB.", "error")
            return redirect(url_for("jobs"))
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            flash("Save the file as UTF-8 and upload it again.", "error")
            return redirect(url_for("jobs"))
        staged = StagedUpload(user_id=u.id, filename=filename, content=content)
        db.session.add(staged)
        db.session.commit()
        flash("File uploaded. Review it below, then press Start Processing.", "success")
        return redirect(url_for("jobs"))

    history = NumberJob.query.filter_by(user_id=u.id).order_by(NumberJob.created_at.desc()).limit(50).all()
    pending = StagedUpload.query.filter_by(user_id=u.id).order_by(StagedUpload.created_at.desc()).limit(20).all()
    return render_template("jobs.html", user=u, jobs=history, pending=pending)


@app.post("/jobs/<int:upload_id>/start")
@login_required
def start_file_processing(upload_id):
    u = current_user()
    if u.is_admin:
        abort(403)
    staged = db.session.get(StagedUpload, upload_id) or abort(404)
    if staged.user_id != u.id:
        abort(403)

    content = staged.content
    filename = staged.filename
    if filename.lower().endswith(".csv"):
        rows = list(csv.reader(io.StringIO(content)))
        values = [cell.strip() for row in rows for cell in row if cell.strip()]
    else:
        values = [line.strip() for line in content.splitlines() if line.strip()]

    if len(values) > 10000:
        flash("A file can contain at most 10,000 entries. This upload was removed.", "error")
        db.session.delete(staged)
        db.session.commit()
        return redirect(url_for("jobs"))

    seen, report_rows = set(), []
    valid = invalid = duplicates = 0
    for value in values:
        allowed = bool(re.fullmatch(r"\+?[0-9\s().-]+", value))
        candidate = re.sub(r"[\s().-]", "", value) if allowed else ""
        if candidate.startswith("+"):
            candidate = "+" + re.sub(r"\D", "", candidate[1:])
        else:
            candidate = re.sub(r"\D", "", candidate)
        if allowed and candidate in seen:
            duplicates += 1
            status = "DUPLICATE"
        elif allowed and re.fullmatch(r"\+?[0-9]{7,15}", candidate or ""):
            seen.add(candidate)
            valid += 1
            status = "VALID FORMAT"
        else:
            invalid += 1
            status = "INVALID FORMAT"
        masked = (candidate[:3] + "••••" + candidate[-2:]) if len(candidate) >= 7 else "••••"
        report_rows.append(f"{masked},{status}")

    report = "masked_number,status\n" + "\n".join(report_rows)
    job = NumberJob(user_id=u.id, filename=filename, total=len(values), valid=valid,
                    invalid=invalid, duplicates=duplicates, report=report)
    db.session.add(job)
    db.session.delete(staged)
    db.session.commit()
    flash("File processing completed. No messages, signups, or verification requests were sent.", "success")
    return redirect(url_for("jobs"))

@app.get("/jobs/<int:job_id>/report")
@login_required
def job_report(job_id):
    u = current_user()
    job = db.session.get(NumberJob, job_id) or abort(404)
    if not u.is_admin and job.user_id != u.id:
        abort(403)
    from flask import Response
    response = Response(job.report, mimetype="text/csv")
    response.headers["Content-Disposition"] = f'attachment; filename="HAS-report-{job.id}.csv"'
    return response

@app.get("/admin")
@admin_required
def admin():
    return render_template("admin.html", users=User.query.order_by(User.created_at.desc()).all(),
                           keys=AccessKey.query.order_by(AccessKey.created_at.desc()).all(),
                           jobs=NumberJob.query.order_by(NumberJob.created_at.desc()).limit(100).all())

@app.post("/admin/keys")
@admin_required
def generate_keys():
    try:
        count = int(request.form.get("count", "1"))
    except ValueError:
        count = 0
    if not 1 <= count <= 10:
        flash("Generate between 1 and 10 keys per request.", "error")
    else:
        created = []
        while len(created) < count:
            code = make_key()
            if not AccessKey.query.filter_by(code=code).first():
                db.session.add(AccessKey(code=code))
                created.append(code)
        db.session.commit()
        flash("Generated keys: " + ", ".join(created), "success")
    return redirect(url_for("admin"))

@app.post("/admin/user/<int:user_id>/toggle")
@admin_required
def toggle_user(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if not user.is_admin:
        user.active = not user.active
        db.session.commit()
    return redirect(url_for("admin"))

@app.post("/admin/key/<int:key_id>/toggle")
@admin_required
def toggle_key(key_id):
    item = db.session.get(AccessKey, key_id) or abort(404)
    if item.used_by is None:
        item.active = not item.active
        db.session.commit()
    return redirect(url_for("admin"))

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email, active=True).first()
        # Always show the same message to avoid revealing registered accounts.
        if user:
            raw = secrets.token_urlsafe(32)
            token = ResetToken(token_hash=generate_password_hash(raw), user_id=user.id,
                               expires_at=datetime.now(timezone.utc) + timedelta(minutes=30))
            db.session.add(token)
            db.session.commit()
            link = urljoin(os.getenv("APP_URL", request.url_root), url_for("reset_password", token=raw))
            try:
                mail.send(Message("HAS password reset", recipients=[user.email],
                                  body=f"Use this link within 30 minutes to reset your password:\n{link}\n\nIf you did not request this, ignore this email."))
            except Exception:
                app.logger.exception("Password reset email could not be sent")
        flash("If the account exists, a password-reset email has been sent.", "success")
        return redirect(url_for("login"))
    return render_template("forgot.html")

@app.route("/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    candidates = ResetToken.query.filter_by(used=False).all()
    record = next((r for r in candidates if r.expires_at.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc)
                   and check_password_hash(r.token_hash, token)), None)
    if not record:
        flash("This reset link is invalid or expired.", "error")
        return redirect(url_for("forgot_password"))
    if request.method == "POST":
        password = request.form.get("password", "")
        if len(password) < 10:
            flash("Password must contain at least 10 characters.", "error")
        else:
            user = db.session.get(User, record.user_id)
            user.password_hash = generate_password_hash(password)
            record.used = True
            db.session.commit()
            flash("Password updated. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("reset.html")

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.cli.command("init-db")
def init_db():
    db.create_all()
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    if email and password and not User.query.filter_by(email=email.lower()).first():
        db.session.add(User(name="HAS Administrator", email=email.lower(),
                            password_hash=generate_password_hash(password), is_admin=True))
        db.session.commit()
        print("Admin account created from environment.")
    print("Database initialized.")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    from waitress import serve
    serve(app, host="127.0.0.1", port=5000)

@app.post("/api/run-tiktok")
def api_run_tiktok():
    from flask import jsonify, request
    from approved_tasks import run_task
    data = request.get_json(silent=True) or {}
    return jsonify(run_task("tiktok", data.get("input_file"))), 200

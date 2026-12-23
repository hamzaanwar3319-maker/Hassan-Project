import os, secrets, string, sys, csv, io, re
from pathlib import Path
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import urljoin
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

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
    return render_template("dashboard.html", user=u)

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

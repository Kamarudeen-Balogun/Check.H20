# app.py
from dotenv import load_dotenv
load_dotenv()

import os
import json
import hashlib
import datetime
import uuid
from functools import wraps
from flask import (Flask, render_template, request, jsonify,
                   send_file, redirect, url_for, session, g, make_response)
import io
import csv
import secrets
from logic import (analyze_batch, generate_comprehensive_pdf_bytes,
                   get_parameter_names, get_db_version, load_data)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "wq-suite-secret-key-2025-change-in-prod")

# Fix for Render's postgres:// URLs (SQLAlchemy requires postgresql://)
database_url = os.environ.get('DATABASE_URL', 'sqlite:///watercheck.db')
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

from models import db, User, Parameter, Standard, Record
db.init_app(app)

# Create all database tables automatically on first run
with app.app_context():
    db.create_all()

# ─────────────────────────────────────────────
# USER STORE
# ─────────────────────────────────────────────

# Helper for passwords temporarily handling old hashes if necessary,
# but we are upgrading them or invalidating them.
from werkzeug.security import generate_password_hash, check_password_hash

def check_auth_password(user, password):
    # Backward compatibility with unmigrated SHA256 hashes if any
    if len(user.password_hash) == 64 and not '$' in user.password_hash:
        return user.password_hash == hashlib.sha256(password.encode()).hexdigest()
    return user.check_password(password)


# ─────────────────────────────────────────────
# DATABASE HELPERS (admin writes)
# ─────────────────────────────────────────────

def read_db_raw():
    """Read the full database.json payload (dict with _metadata + parameters)."""
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def write_db_raw(payload):
    """Write payload back to database.json and clear the LRU cache."""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    load_data.cache_clear()


# ─────────────────────────────────────────────
# AUTH DECORATORS
# ─────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login", next=request.path))
        if session.get("role") != "admin":
            return jsonify({"error": "Admin access required."}), 403
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("index"))

    error   = None
    prefill = None

    if request.method == "POST":
        honeypot = request.form.get("website", "")
        if honeypot:
            return "Bot detected", 400

        username_input = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        prefill  = username_input
        
        user = User.query.filter((db.func.lower(User.username) == username_input.lower()) | (db.func.lower(User.email) == username_input.lower())).first()

        if user and check_auth_password(user, password):
            # If user has weak hash, upgrade it transparently while they log in
            if len(user.password_hash) == 64 and not '$' in user.password_hash:
                user.set_password(password)
                db.session.commit()
            session.clear()
            session["username"] = user.username
            session["role"]     = user.role
            next_page = request.form.get("next") or url_for("index")
            return redirect(next_page)
        else:
            error = "Invalid username or password. Please try again."

    message = request.args.get("message")
    return render_template("login.html", error=error, prefill=prefill, message=message)


@app.route("/register", methods=["GET", "POST"])
def register():
    if "username" in session:
        return redirect(url_for("index"))

    error = None
    if request.method == "POST":
        honeypot = request.form.get("website", "")
        if honeypot:
            return "Bot detected", 400

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        email = request.form.get("email", "").strip() or None
        
        if User.query.count() >= 10:
            error = "Oops, WaterCheck is at capacity and not taking new users right now."
        elif User.query.filter((db.func.lower(User.username) == username.lower())).first():
            error = "Username is already taken."
        elif email and User.query.filter((db.func.lower(User.email) == email.lower())).first():
            error = "Email is already registered."
        elif len(username) < 3:
            error = "Username must be at least 3 characters."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        else:
            user = User(username=username, email=email, role="viewer")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            
            session.clear()
            session["username"] = username
            session["role"] = "viewer"
            return redirect(url_for("index"))

    return render_template("register.html", error=error)


@app.route("/api/check-capacity")
def check_capacity():
    return jsonify({"at_capacity": User.query.count() >= 10})

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = User.query.filter_by(email=email).first()
        if user:
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            db.session.commit()
            
            # Simulated Email Send
            reset_url = url_for("reset_password", token=token, _external=True)
            print(f"\\n{'='*50}")
            print(f"EMAIL MOCK: Password Reset Delivery")
            print(f"To: {email}")
            print(f"Link: {reset_url}")
            print(f"{'='*50}\\n")
            
        return render_template("forgot_password.html", success=True)
    return render_template("forgot_password.html")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user:
        return render_template("reset_password.html", error="Invalid or expired reset token.")
        
    error = None
    if request.method == "POST":
        new_pw = request.form.get("password", "")
        if len(new_pw) < 6:
            error = "Password must be at least 6 characters."
        else:
            user.set_password(new_pw)
            user.reset_token = None
            db.session.commit()
            return redirect(url_for("login", message="Password reset successfully. Please log in."))
            
    return render_template("reset_password.html", error=error, token=token)


@app.route("/owner-login", methods=["GET", "POST"])
def admin_login():
    """
    Secret admin login page — not linked anywhere in the UI.
    Accessible via:
      - Desktop: Ctrl+Shift+A (or Win+Shift+A)
      - Mobile:  5 taps on the WaterCheck logo
    """
    # Already logged in as admin — go straight to dashboard
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    error = None
    if request.method == "POST":
        honeypot = request.form.get("website", "")
        if honeypot:
            return "Bot detected", 400

        username_input = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter((db.func.lower(User.username) == username_input.lower()) | (db.func.lower(User.email) == username_input.lower())).first()
        if user and user.role == "admin" and check_auth_password(user, password):
            session.clear()
            session["username"] = user.username
            session["role"]     = "admin"
            return redirect(url_for("admin_dashboard"))
        else:
            error = "Invalid administrator credentials."

    return render_template("admin_login.html", error=error)



# ─────────────────────────────────────────────
# MAIN ROUTES
# ─────────────────────────────────────────────

@app.route("/")
@login_required
def index():
    """Serve the single-page frontend."""
    return render_template(
        "index.html",
        username=session.get("username"),
        role=session.get("role"),
    )


@app.route("/api/parameters", methods=["GET"])
@login_required
def api_parameters():
    """Return all parameter names + units for the frontend selector."""
    # load_data from logic will be rewritten to use DB, but for now we directly hit DB
    params_db = Parameter.query.all()
    params = [{"name": p.name, "unit": p.unit} for p in params_db]

    payload = {"parameters": params}

    show_version = False
    if app.debug:
        show_version = True
    else:
        remote = (request.remote_addr or "")
        host   = (request.host or "")
        if remote.startswith("127.") or remote == "::1" or host.startswith("localhost"):
            show_version = True

    if show_version:
        # Instead of getting db version from json, just use a dummy or skip
        payload["db_version"] = "v2.0 (SQL Database)"

    return jsonify(payload)


@app.route("/api/analyze", methods=["POST"])
@login_required
def api_analyze():
    """
    Accept a JSON batch of {name, value} pairs.
    Validate, analyse, return structured JSON for the frontend.
    """
    body = request.get_json(silent=True)

    if not body or "batch" not in body:
        return jsonify({"error": "Request must include a 'batch' array."}), 400

    batch_data = body["batch"]
    if not isinstance(batch_data, list) or len(batch_data) == 0:
        return jsonify({"error": "Batch must be a non-empty array."}), 400

    try:
        gui_text, pdf_results, val_errors, warnings = analyze_batch(batch_data)
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500

    if val_errors:
        return jsonify({"validation_errors": val_errors}), 422

    response_results = []
    for res in pdf_results:
        overall = "FAIL" if any(s["status"] == "FAIL" for s in res["standards"]) else "PASS"
        response_results.append({
            "parameter": res["parameter"],
            "value":     res["value"],
            "unit":      res["unit"],
            "status":    overall,
            "standards": [
                {
                    "authority":   s["authority"],
                    "status":      s["status"],
                    "limit":       s["limit"],
                    "violation":   s.get("violation", ""),
                    "consequence": s.get("consequence", ""),
                    "solution":    s.get("solution", ""),
                }
                for s in res["standards"]
            ]
        })

    return jsonify({"results": response_results, "warnings": warnings})


@app.route("/api/report", methods=["POST"])
@login_required
def api_report():
    """Generate a PDF from the submitted batch and return it as a download."""
    body = request.get_json(silent=True)

    if not body or "batch" not in body:
        return jsonify({"error": "Request must include a 'batch' array."}), 400

    try:
        _, pdf_results, val_errors, warnings = analyze_batch(body["batch"])

        if val_errors:
            return jsonify({"validation_errors": val_errors}), 422

        pdf_bytes = generate_comprehensive_pdf_bytes(pdf_results, warnings)
        if not pdf_bytes:
            return jsonify({"error": "PDF generation failed."}), 500

        buf = io.BytesIO(pdf_bytes)
        buf.seek(0)
        filename = f"Analysis_Report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        return send_file(buf, as_attachment=True,
                         download_name=filename, mimetype="application/pdf")
    except Exception as e:
        return jsonify({"error": f"PDF generation failed: {str(e)}"}), 500

@app.route("/api/records", methods=["POST"])
@login_required
def save_record():
    data = request.json
    if not data or "batch" not in data:
        return jsonify({"success": False, "error": "No batch data provided"}), 400
        
    now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
    username = session["username"]
    
    # Determine overall status
    overall = "PASS"
    for item in data["batch"]:
        if item.get("status") in ["FAIL", "FLAGGED"]:
            overall = "FLAGGED"
            
    record = Record(
        id=str(uuid.uuid4()),
        username=username,
        timestamp=now,
        source=data.get("source", ""),
        project=data.get("project", ""),
        overall_status=overall,
        parameters=data["batch"]
    )
    
    db.session.add(record)
    db.session.commit()
    return jsonify({"success": True})

@app.route("/records")
@login_required
def view_records():
    user_records = Record.query.filter_by(username=session["username"]).order_by(Record.timestamp.desc()).all()
    # Serialize to dictionary for the template if needed, though template can iterate over sqlalchemy objects if adjusted.
    # The existing template expects dictionaries. Let's provide dicts.
    records_list = []
    for r in user_records:
        records_list.append({
            "id": r.id,
            "timestamp": r.timestamp,
            "source": r.source,
            "project": r.project,
            "overall_status": r.overall_status,
            "parameters": r.parameters
        })
    return render_template("records.html", records=records_list, username=session["username"])

@app.route("/api/records/<record_id>", methods=["DELETE"])
@login_required
def delete_record(record_id):
    r = Record.query.filter_by(id=record_id, username=session["username"]).first()
    if not r:
        return jsonify({"error": "Record not found."}), 404
    db.session.delete(r)
    db.session.commit()
    return jsonify({"success": True})

@app.route("/api/export-csv")
@login_required
def export_csv():
    username = session["username"]
    user_records = Record.query.filter_by(username=username).order_by(Record.timestamp.desc()).all()
    
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(["Date", "Time", "Source", "Project", "Parameter", "Value", "Unit", "Status", "Limit", "Authority"])
    
    for r in user_records:
        date_str = f' {r.timestamp[:10]}'
        time_str = f' {r.timestamp[11:16]}'
        source = r.source or ""
        project = r.project or ""
        
        for p in r.parameters:
            cw.writerow([
                date_str, time_str, source, project,
                p.get("name", ""), p.get("value", ""), p.get("unit", ""), 
                p.get("status", ""), p.get("limitStr", ""), p.get("authority", "")
            ])
            
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename={username}_watercheck_history.csv"
    output.headers["Content-type"] = "text/csv"
    return output

@app.route("/profile")
@login_required
def profile_page():
    return render_template("profile.html")

@app.route("/api/profile/change-password", methods=["POST"])
@login_required
def profile_change_password():
    data = request.json
    old_pw = data.get("old_password")
    new_pw = data.get("new_password")
    
    user = User.query.filter_by(username=session["username"]).first()
    if not user:
        return jsonify({"error": "User not found."}), 404
        
    if not check_auth_password(user, old_pw):
        return jsonify({"error": "Incorrect old password."}), 401
        
    user.set_password(new_pw)
    db.session.commit()
    return jsonify({"success": True})

@app.route("/api/profile/wipe-history", methods=["POST"])
@login_required
def profile_wipe_history():
    username = session["username"]
    Record.query.filter_by(username=username).delete()
    db.session.commit()
    
    return jsonify({"success": True})

@app.route("/api/profile/delete-account", methods=["POST"])
@login_required
def profile_delete_account():
    username = session["username"]
    Record.query.filter_by(username=username).delete()
    user = User.query.filter_by(username=username).first()
    if user:
        db.session.delete(user)
    db.session.commit()
    session.clear()
    return jsonify({"success": True})

# ─────────────────────────────────────────────
# ADMIN DASHBOARD
# ─────────────────────────────────────────────

@app.route("/api/owner/metrics", methods=["GET"])
@login_required
def admin_metrics():
    if session.get("role") != "admin":
        return jsonify({"error": "Unauthorized"}), 403
        
    total_users = User.query.filter(User.role != "admin").count()
    total_tests = Record.query.count()
    
    records = Record.query.all()
    
    param_fails = {}
    param_total = {}
    
    for r in records:
        for p in r.parameters:
            name = p.get("name", "")
            param_total[name] = param_total.get(name, 0) + 1
            if p.get("status") in ["FAIL", "FLAGGED"]:
                param_fails[name] = param_fails.get(name, 0) + 1
                
    most_dangerous = "N/A"
    highest_rate = -1
    dangerous_amount = 0
    for name, total in param_total.items():
        fails = param_fails.get(name, 0)
        rate = fails / total
        if rate > highest_rate:
            highest_rate = rate
            most_dangerous = name
            dangerous_amount = fails
            
    return jsonify({
        "total_users": total_users,
        "total_sessions": total_tests,
        "most_dangerous": most_dangerous,
        "dangerous_amount": dangerous_amount,
        "highest_rate": highest_rate
    })

@app.route("/owner")
@login_required
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("index"))
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    return render_template(
        "admin.html",
        username=session.get("username"),
        role=session.get("role"),
        today=today,
    )


# ── Admin API ────────────────────────────────

@app.route("/api/owner/parameters", methods=["GET"])
@admin_required
def admin_get_parameters():
    params_db = Parameter.query.all()
    params = []
    for p in params_db:
        params.append({
            "id": p.id,
            "name": p.name,
            "unit": p.unit,
            "physical_min": p.physical_min,
            "physical_max": p.physical_max,
            "standards": [{
               "authority": s.authority,
               "standard_date": s.standard_date,
               "max_limit": s.max_limit,
               "min_limit": s.min_limit,
               "consequence": s.consequence,
               "solution": s.solution
            } for s in p.standards]
        })
    return jsonify({"parameters": params})


@app.route("/api/owner/parameters", methods=["POST"])
@admin_required
def admin_add_parameter():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON body."}), 400

    name = (data.get("name") or "").strip()
    unit = (data.get("unit") or "").strip()
    if not name or not unit:
        return jsonify({"error": "name and unit are required."}), 400

    if Parameter.query.filter(db.func.lower(Parameter.name) == name.lower()).first():
        return jsonify({"error": f"Parameter '{name}' already exists."}), 409

    param_id = f"custom_{uuid.uuid4().hex[:8]}"
    new_param = Parameter(
        id=param_id,
        name=name,
        unit=unit,
        physical_min=float(data.get("physical_min", 0)),
        physical_max=float(data.get("physical_max", 99999))
    )
    db.session.add(new_param)
    
    standards = _parse_standards(data.get("standards", []))
    for s in standards:
        std = Standard(
            parameter_id=param_id,
            authority=s["authority"],
            standard_date=s["standard_date"],
            consequence=s["consequence"],
            solution=s["solution"],
            max_limit=s.get("max_limit"),
            min_limit=s.get("min_limit")
        )
        db.session.add(std)
        
    db.session.commit()
    return jsonify({"success": True, "parameter": {
        "id": param_id,
        "name": name,
        "unit": unit,
        "physical_min": new_param.physical_min,
        "physical_max": new_param.physical_max,
        "standards": standards
    }}), 201


@app.route("/api/owner/parameters/<param_id>", methods=["PUT"])
@admin_required
def admin_update_parameter(param_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON body."}), 400

    p = Parameter.query.get(param_id)
    if p is None:
        return jsonify({"error": "Parameter not found."}), 404

    if "name"         in data: p.name         = data["name"].strip()
    if "unit"         in data: p.unit         = data["unit"].strip()
    if "physical_min" in data: p.physical_min = float(data["physical_min"])
    if "physical_max" in data: p.physical_max = float(data["physical_max"])
    
    if "standards" in data:
        Standard.query.filter_by(parameter_id=param_id).delete()
        new_standards = _parse_standards(data["standards"])
        for s in new_standards:
            std = Standard(
                parameter_id=param_id,
                authority=s["authority"],
                standard_date=s["standard_date"],
                consequence=s["consequence"],
                solution=s["solution"],
                max_limit=s.get("max_limit"),
                min_limit=s.get("min_limit")
            )
            db.session.add(std)
            
    db.session.commit()
    
    p = Parameter.query.get(param_id)
    return jsonify({"success": True, "parameter": {
        "id": p.id,
        "name": p.name,
        "unit": p.unit,
        "physical_min": p.physical_min,
        "physical_max": p.physical_max,
        "standards": [{
           "authority": s.authority,
           "standard_date": s.standard_date,
           "max_limit": s.max_limit,
           "min_limit": s.min_limit,
           "consequence": s.consequence,
           "solution": s.solution
        } for s in p.standards]
    }})


@app.route("/api/owner/parameters/<param_id>", methods=["DELETE"])
@admin_required
def admin_delete_parameter(param_id):
    p = Parameter.query.get(param_id)
    if not p:
        return jsonify({"error": "Parameter not found."}), 404

    db.session.delete(p)
    db.session.commit()
    return jsonify({"success": True})


# ── Admin: change own password ────────────────
@app.route("/api/owner/change-password", methods=["POST"])
@login_required
def change_password():
    data     = request.get_json(silent=True) or {}
    old_pw   = data.get("old_password", "")
    new_pw   = data.get("new_password", "")

    if not old_pw or not new_pw:
        return jsonify({"error": "old_password and new_password required."}), 400
    if len(new_pw) < 8:
        return jsonify({"error": "New password must be at least 8 characters."}), 400

    user = User.query.filter_by(username=session["username"]).first()
    if not user or not check_auth_password(user, old_pw):
        return jsonify({"error": "Current password is incorrect."}), 403

    user.set_password(new_pw)
    db.session.commit()
    return jsonify({"success": True})


def _parse_standards(raw_list):
    """Convert admin form standards list into the DB standards format."""
    standards = []
    for s in raw_list:
        authority = (s.get("authority") or "").strip()
        if not authority:
            continue
        entry = {
            "authority":     authority,
            "standard_date": s.get("standard_date", datetime.datetime.now().strftime("%Y-%m-%d")),
            "consequence":   (s.get("consequence") or "").strip(),
            "solution":      (s.get("solution") or "").strip(),
        }
        if s.get("max_limit") not in (None, "", "null"):
            entry["max_limit"] = float(s["max_limit"])
        if s.get("min_limit") not in (None, "", "null"):
            entry["min_limit"] = float(s["min_limit"])
        standards.append(entry)
    return standards


# ─────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, port=5000)

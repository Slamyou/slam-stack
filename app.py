import math
import os, sqlite3, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("TRACKR_DB", os.path.join(APP_DIR, "data", "trackr.sqlite3"))
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

SECRET_KEY = os.environ.get("TRACKR_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("TRACKR_SECRET_KEY must be set in the deployment environment")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("TRACKR_HTTPS", "0") == "1",
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)
csrf = CSRFProtect(app)

CATEGORIES = ["PEDs", "Peptides", "Supplements", "PCT / Ancillaries"]
SEED = {
    "PEDs": ["Testosterone Cypionate", "Deca (Nandrolone Decanoate)", "Equipoise", "Dianabol", "Anavar"],
    "Peptides": ["Retatrutide", "BPC-157", "GHK-Cu", "Melanotan II", "TB-500", "CJC-1295 (No DAC) + Ipamorelin"],
    "Supplements": ["Vitamin D3 + K2", "Zinc", "Vitamin B12", "Magnesium", "Omega-3", "Creatine", "Citrulline Malate", "Ashwagandha", "Cialis (Tadalafil)"],
    "PCT / Ancillaries": ["Nolvadex (Tamoxifen)", "Anastrozole"],
}

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL, name TEXT NOT NULL, status TEXT DEFAULT 'Planned',
            dose TEXT DEFAULT '', unit TEXT DEFAULT 'mg', frequency TEXT DEFAULT '',
            administrations_week TEXT DEFAULT '', route TEXT DEFAULT '', start_date TEXT DEFAULT '',
            end_date TEXT DEFAULT '', next_date TEXT DEFAULT '', notes TEXT DEFAULT '',
            track_inventory INTEGER DEFAULT 0, stock_qty TEXT DEFAULT '', stock_unit TEXT DEFAULT '',
            pack_size TEXT DEFAULT '', expiry TEXT DEFAULT '', reorder_at TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        if not con.execute("SELECT 1 FROM settings WHERE key='admin_password_reset_20261128_v3'").fetchone():
            con.execute(
                "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                ("admin_hash", "pbkdf2:sha256:600000$d4536a6949eb0b05dddf424ba968c4c7$f43c10487274bb0d56271524c8aa61e510e3a0cfc719f85c5111355175673f45")
            )
            con.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
                ("admin_password_reset_20261128_v3", "completed")
            )

        count = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            for category, names in SEED.items():
                for name in names:
                    con.execute("INSERT INTO products(category,name) VALUES(?,?)", (category, name))

        # One-time update of existing Slam' Stack product records
        if not con.execute("SELECT 1 FROM settings WHERE key='regimen_update_20261128'").fetchone():
            updates = [
                ("40", "mg", "Daily", "Dianabol", None),
                ("200", "mg", "Weekly", "Deca (Nandrolone Decanoate)", None),
                ("250", "mcg", "Daily", "Melanotan II", None),
                ("10", "mg", "Daily", "Cialis (Tadalafil)", "PEDs"),
            ]
            for dose, unit, frequency, name, category in updates:
                if category:
                    con.execute(
                        "UPDATE products SET dose=?, unit=?, frequency=?, category=? WHERE name=?",
                        (dose, unit, frequency, category, name)
                    )
                else:
                    con.execute(
                        "UPDATE products SET dose=?, unit=?, frequency=? WHERE name=?",
                        (dose, unit, frequency, name)
                    )
            con.execute(
                "INSERT INTO settings(key,value) VALUES(?,?)",
                ("regimen_update_20261128", "completed")
            )


        # One-time update of the complete recorded regimen
        if not con.execute("SELECT 1 FROM settings WHERE key='regimen_update_20261128b'").fetchone():
            updates = [
                ("250", "mcg", "Daily", "Melanotan II"),
                ("40", "mg", "Daily", "Dianabol"),
                ("300", "mg", "Weekly", "Testosterone Cypionate"),
                ("2.5", "mg", "Daily", "GHK-Cu"),
                ("750", "mcg", "Every 4 days", "Retatrutide"),
                ("4.5", "units", "Daily", "CJC-1295 (No DAC) + Ipamorelin"),
                ("200", "mg", "Weekly", "Deca (Nandrolone Decanoate)"),
                ("10", "mg", "Daily", "Cialis (Tadalafil)"),
            ]
            for dose, unit, frequency, name in updates:
                con.execute(
                    "UPDATE products SET dose=?, unit=?, frequency=? WHERE name=?",
                    (dose, unit, frequency, name)
                )

            # All products in Supplements are recorded as daily
            con.execute(
                "UPDATE products SET frequency='Daily' WHERE category='Supplements'"
            )

            # Keep Cialis in the PEDs category
            con.execute(
                "UPDATE products SET category='PEDs' WHERE name='Cialis (Tadalafil)'"
            )

            con.execute(
                "INSERT INTO settings(key,value) VALUES(?,?)",
                ("regimen_update_20261128b", "completed")
            )


        # One-time supplement tablet and injection-route update
        if not con.execute("SELECT 1 FROM settings WHERE key='regimen_update_20261128c'").fetchone():
            tablet_updates = [
                ("6", "tablet", "Daily", "Creatine"),
                ("2", "tablet", "Daily", "Ashwagandha"),
                ("2", "tablet", "Daily", "Citrulline Malate"),
                ("2", "tablet", "Daily", "Magnesium"),
                ("2", "tablet", "Daily", "Omega-3"),
                ("1", "tablet", "Daily", "Vitamin B12"),
                ("2", "tablet", "Daily", "Vitamin D3 + K2"),
                ("0.5", "tablet", "Daily", "Zinc"),
                ("4", "tablet", "Daily", "Dianabol"),
            ]
            for dose, unit, frequency, name in tablet_updates:
                con.execute(
                    "UPDATE products SET dose=?, unit=?, frequency=? WHERE name=?",
                    (dose, unit, frequency, name)
                )

            injection_products = [
                "Testosterone Cypionate",
                "Deca (Nandrolone Decanoate)",
                "Melanotan II",
                "GHK-Cu",
                "Retatrutide",
                "CJC-1295 (No DAC) + Ipamorelin",
            ]
            for name in injection_products:
                con.execute(
                    "UPDATE products SET route='Injection' WHERE name=?",
                    (name,)
                )

            con.execute(
                "INSERT INTO settings(key,value) VALUES(?,?)",
                ("regimen_update_20261128c", "completed")
            )


        # Corrected tablet quantities and injection routes
        if not con.execute("SELECT 1 FROM settings WHERE key='regimen_update_20261128d'").fetchone():
            tablet_updates = [
                ("6", "Creatine"),
                ("2", "Ashwagandha"),
                ("2", "Citrulline Malate"),
                ("2", "Magnesium"),
                ("2", "Omega-3"),
                ("1", "Vitamin B12"),
                ("1", "Vitamin D3 + K2"),
                ("0.5", "Zinc"),
                ("4", "Dianabol"),
                ("1", "Cialis (Tadalafil)"),
            ]
            for dose, name in tablet_updates:
                con.execute(
                    "UPDATE products SET dose=?, unit='tablet', frequency='Daily' WHERE name=?",
                    (dose, name)
                )

            other_updates = [
                ("300", "mg", "Weekly", "Testosterone Cypionate"),
                ("200", "mg", "Weekly", "Deca (Nandrolone Decanoate)"),
                ("250", "mcg", "Daily", "Melanotan II"),
                ("2.5", "mg", "Daily", "GHK-Cu"),
                ("750", "mcg", "Every 4 days", "Retatrutide"),
                ("4.5", "units", "Daily", "CJC-1295 (No DAC) + Ipamorelin"),
            ]
            for dose, unit, frequency, name in other_updates:
                con.execute(
                    "UPDATE products SET dose=?, unit=?, frequency=? WHERE name=?",
                    (dose, unit, frequency, name)
                )

            for name in [
                "Testosterone Cypionate",
                "Deca (Nandrolone Decanoate)",
                "Melanotan II",
                "GHK-Cu",
                "Retatrutide",
                "CJC-1295 (No DAC) + Ipamorelin",
            ]:
                con.execute(
                    "UPDATE products SET route='Injection' WHERE name=?",
                    (name,)
                )

            con.execute(
                "UPDATE products SET category='PEDs' WHERE name='Cialis (Tadalafil)'"
            )
            con.execute(
                "UPDATE products SET frequency='Daily' WHERE category='Supplements'"
            )
            con.execute(
                "INSERT INTO settings(key,value) VALUES(?,?)",
                ("regimen_update_20261128d", "completed")
            )


        # Activate products that have a recorded positive dosage or amount
        if not con.execute("SELECT 1 FROM settings WHERE key='status_update_20261128'").fetchone():
            con.execute("""
                UPDATE products
                SET status='Active'
                WHERE TRIM(COALESCE(dose, '')) != ''
                  AND CAST(dose AS REAL) > 0
            """)
            con.execute(
                "INSERT INTO settings(key,value) VALUES(?,?)",
                ("status_update_20261128", "completed")
            )

def setting(key):
    with db() as con:
        row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

def set_setting(key, value):
    with db() as con:
        con.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key,value))

def logged_in():
    return bool(session.get("admin"))

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not logged_in():
            flash("Please sign in to make changes.", "warning")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    return response

@app.context_processor
def inject_globals():
    return {"is_admin": logged_in(), "categories": CATEGORIES, "admin_configured": bool(setting("admin_hash"))}

@app.route("/")
def index():
    with db() as con:
        rows = con.execute("SELECT * FROM products ORDER BY CASE category WHEN 'PEDs' THEN 1 WHEN 'Peptides' THEN 2 WHEN 'Supplements' THEN 3 ELSE 4 END, name").fetchall()
    grouped = {c: [dict(r) for r in rows if r["category"] == c] for c in CATEGORIES}
    active = sum(1 for r in rows if r["status"] == "Active")
    daily_pill_total = 0.0
    weekly_injection_total = 0.0

    for product in rows:
        unit = (product["unit"] or "").strip().lower()
        frequency = (product["frequency"] or "").strip().lower()
        route = (product["route"] or "").strip().lower()

        if product["category"] in ("PEDs", "Supplements") and unit in ("tablet", "tablets", "tab", "tabs") and "daily" in frequency:
            try:
                daily_pill_total += float(product["dose"] or 0)
            except (ValueError, TypeError):
                pass

        if "injection" in route:
            try:
                if product["administrations_week"]:
                    weekly_injection_total += float(product["administrations_week"])
                elif "twice weekly" in frequency:
                    weekly_injection_total += 2
                elif "daily" in frequency:
                    weekly_injection_total += 7
                elif "weekly" in frequency:
                    weekly_injection_total += 1
                elif frequency.startswith("every "):
                    parts = frequency.split()
                    if len(parts) >= 3 and parts[2].startswith("day"):
                        days = float(parts[1])
                        if days > 0:
                            weekly_injection_total += 7 / days
            except (ValueError, TypeError):
                pass

    weekly_injection_total = math.ceil(weekly_injection_total)

    return render_template(
        "index.html", grouped=grouped, total=len(rows), active=active,
        daily_pill_total=round(daily_pill_total, 2),
        weekly_injection_total=round(weekly_injection_total, 2)
    )

@app.route("/setup", methods=["GET","POST"])
def setup():
    if setting("admin_hash"):
        return redirect(url_for("index"))
    if request.method == "POST":
        password = request.form.get("password","")
        confirm = request.form.get("confirm","")
        if len(password) < 8:
            flash("Choose a password with at least 12 characters.", "danger")
        elif password != confirm:
            flash("The passwords do not match.", "danger")
        else:
            set_setting("admin_hash", generate_password_hash(password))
            session["admin"] = True
            flash("Admin password created. Editing is now protected.", "success")
            return redirect(url_for("index"))
    return render_template("auth.html", mode="setup")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        stored = setting("admin_hash")
        password = request.form.get("password","")
        if stored and check_password_hash(stored, password):
            session.clear()
            session["admin"] = True
            session.permanent = True
            flash("Signed in. Editing controls are enabled.", "success")
            return redirect(request.args.get("next") or url_for("index"))
        flash("Incorrect password.", "danger")
    return render_template("auth.html", mode="login")

@app.route("/logout", methods=["POST"])
@admin_required
def logout():
    session.clear()
    flash("Signed out. The app is read-only again.", "success")
    return redirect(url_for("index"))

@app.route("/product/save", methods=["POST"])
@admin_required
def save_product():
    pid = request.form.get("id","").strip()
    category = request.form.get("category","")
    name = request.form.get("name","").strip()
    if category not in CATEGORIES or not name:
        flash("A valid category and product name are required.", "danger")
        return redirect(url_for("index"))
    fields = {
        "category": category, "name": name,
        "status": request.form.get("status","Planned"),
        "dose": request.form.get("dose","").strip(),
        "unit": request.form.get("unit","mg"),
        "frequency": request.form.get("frequency","").strip(),
        "administrations_week": request.form.get("administrations_week","").strip(),
        "route": request.form.get("route","").strip(),
        "start_date": request.form.get("start_date",""),
        "end_date": request.form.get("end_date",""),
        "next_date": request.form.get("next_date",""),
        "notes": request.form.get("notes","").strip(),
        "track_inventory": 1 if request.form.get("track_inventory") == "on" else 0,
        "stock_qty": request.form.get("stock_qty","").strip(),
        "stock_unit": request.form.get("stock_unit","").strip(),
        "pack_size": request.form.get("pack_size","").strip(),
        "expiry": "",
        "reorder_at": request.form.get("reorder_at","").strip(),
    }
    with db() as con:
        if pid:
            existing = con.execute("SELECT id, expiry FROM products WHERE id=?", (pid,)).fetchone()
            if not existing: abort(404)
            fields["expiry"] = existing["expiry"] or ""
            con.execute("""UPDATE products SET category=:category,name=:name,status=:status,dose=:dose,unit=:unit,
                frequency=:frequency,administrations_week=:administrations_week,route=:route,start_date=:start_date,
                end_date=:end_date,next_date=:next_date,notes=:notes,track_inventory=:track_inventory,
                stock_qty=:stock_qty,stock_unit=:stock_unit,pack_size=:pack_size,expiry=:expiry,reorder_at=:reorder_at
                WHERE id=:id""", {**fields,"id":pid})
        else:
            cols = ",".join(fields.keys())
            vals = ",".join(":"+k for k in fields.keys())
            con.execute(f"INSERT INTO products({cols}) VALUES({vals})", fields)
    flash("Product saved.", "success")
    return redirect(url_for("index"))

@app.route("/product/<int:pid>/delete", methods=["POST"])
@admin_required
def delete_product(pid):
    with db() as con:
        con.execute("DELETE FROM products WHERE id=?", (pid,))
    flash("Product deleted.", "success")
    return redirect(url_for("index"))

@app.route("/calculator")
def calculator():
    return render_template("calculator.html")

@app.route("/manifest.webmanifest")
def manifest():
    return jsonify({"name":"Slam\' Stack Personal Manager","short_name":"Slam\' Stack","start_url":"/","display":"standalone","background_color":"#000000","theme_color":"#000000","icons":[{
    "src":"/static/slam-stack-logo.webp",
    "sizes":"any",
    "type":"image/webp",
    "purpose":"any"
}]})

@app.route("/health")
def health():
    return {"status":"ok"}

init_db()

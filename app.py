from functools import wraps
import os
import re

from dotenv import load_dotenv
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

from forms import PemesananForm, TiketForm

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
if not app.config["SECRET_KEY"] or not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY dan JWT_SECRET_KEY wajib diatur melalui .env atau environment variable.")
csrf = CSRFProtect(app)
jwt = JWTManager(app)

TIKET = [
    {"id": 1, "nama": "Early Bird", "kategori": "Festival Pass", "harga": 175000, "kuota": 500, "deskripsi": "Akses festival satu hari dengan harga presale."},
    {"id": 2, "nama": "Regular Pass", "kategori": "Festival Pass", "harga": 250000, "kuota": 1200, "deskripsi": "Akses festival satu hari untuk menikmati seluruh panggung."},
    {"id": 3, "nama": "Weekend Pass", "kategori": "2-Day Pass", "harga": 425000, "kuota": 600, "deskripsi": "Akses dua hari festival dengan satu tiket."},
    {"id": 4, "nama": "VIP Experience", "kategori": "VIP", "harga": 650000, "kuota": 150, "deskripsi": "Area menonton khusus dan jalur masuk prioritas."}
]
USERS = {
    "admin": {"username": "admin", "password": generate_password_hash(os.getenv("ADMIN_PASSWORD", "admin123")), "role": "admin"},
    "customer": {"username": "customer", "password": generate_password_hash(os.getenv("CUSTOMER_PASSWORD", "customer123")), "role": "customer"},
}
USERNAME_TERDAFTAR = ["farid", "andhika", "kholil"]
PEMESANAN_TERAKHIR = None

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            flash("Silakan login terlebih dahulu.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped

def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

@app.context_processor
def inject_current_user():
    return {"current_user": session.get("username"), "current_role": session.get("role")}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = USERS.get(username)
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["username"], session["role"] = user["username"], user["role"]
            flash("Login berhasil.", "success")
            return redirect(url_for("admin_tiket" if user["role"] == "admin" else "pesan"))
        flash("Username atau password tidak sesuai.", "error")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("Kamu berhasil logout.", "success")
    return redirect(url_for("index"))

@app.route("/api/token", methods=["POST"])
@csrf.exempt
def api_token():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))
    user = USERS.get(username)
    if not user or not check_password_hash(user["password"], password):
        return jsonify(message="Username atau password salah."), 401
    return jsonify(access_token=create_access_token(identity=username), token_type="Bearer"), 200

@app.route("/api/profile", methods=["GET"])
@jwt_required()
def api_profile():
    return jsonify(status="success", username=get_jwt_identity()), 200

@app.route("/tentang")
def tentang():
    return render_template("tentang.html")

@app.route("/tiket")
def tiket():
    return render_template("tiket.html", tiket=TIKET)

@app.route("/tiket/<int:id>")
def detail_tiket(id):
    item = next((t for t in TIKET if t["id"] == id), None)
    if item is None:
        return render_template("404.html"), 404
    return render_template("detail_tiket.html", item=item)

@app.route("/kontak")
def kontak():
    return render_template("kontak.html")

@app.route("/cek", methods=["GET", "POST"])
def cek_username():
    username, hasil = "", None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if not re.fullmatch(r"[A-Za-z0-9_]{4,20}", username):
            hasil = "tidak_valid"
        elif username.lower() in USERNAME_TERDAFTAR:
            hasil = "dipakai"
        else:
            hasil = "tersedia"
    return render_template("cek.html", username=username, hasil=hasil)

@app.route("/pesan", methods=["GET", "POST"])
@login_required
@role_required("customer")
def pesan():
    global PEMESANAN_TERAKHIR
    form = PemesananForm()
    form.jenis_tiket.choices = [(t["id"], f'{t["nama"]} — Rp{t["harga"]:,}'.replace(",", ".")) for t in TIKET if t["kuota"] > 0]
    if form.validate_on_submit():
        item = next(t for t in TIKET if t["id"] == form.jenis_tiket.data)
        if form.jumlah.data > item["kuota"]:
            form.jumlah.errors.append(f'Kuota {item["nama"]} tersisa {item["kuota"]} tiket.')
        else:
            PEMESANAN_TERAKHIR = {"nama": form.nama.data.strip(), "email": form.email.data.strip(), "jenis_tiket": item["nama"], "jumlah": form.jumlah.data, "catatan": (form.catatan.data or "").strip()}
            flash("Pemesanan simulasi berhasil dikirim. Tidak ada pembayaran sungguhan.", "success")
            return redirect(url_for("konfirmasi"))
    return render_template("pesan.html", form=form)

@app.route("/konfirmasi")
@login_required
@role_required("customer")
def konfirmasi():
    return render_template("konfirmasi.html", data=PEMESANAN_TERAKHIR)

@app.route("/admin/tiket", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_tiket():
    form = TiketForm()
    if form.validate_on_submit():
        item = {"id": max((t["id"] for t in TIKET), default=0) + 1, "nama": form.nama.data.strip(), "kategori": form.kategori.data, "harga": form.harga.data, "kuota": form.kuota.data, "deskripsi": form.deskripsi.data.strip()}
        TIKET.append(item)
        flash(f'Tiket "{item["nama"]}" berhasil ditambahkan ke katalog.', "success")
        return redirect(url_for("admin_tiket"))
    return render_template("admin_tiket.html", form=form, tiket=TIKET)

@app.errorhandler(403)
def forbidden(error):
    return render_template("404.html"), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")

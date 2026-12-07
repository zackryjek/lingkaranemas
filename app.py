import os
import re
import socket
import sys
import threading
import webbrowser

import pandas as pd
from flask import Flask, render_template, request, jsonify
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

# Bila dibungkus tanpa konsol (--noconsole), stdout/stderr bernilai None dan bisa membuat Flask error
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")


def resource_path(rel_path):
    """Path file yang benar, baik saat dijalankan biasa maupun saat dibungkus PyInstaller (.exe)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)


app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static"),
)

# --- JUDUL PROYEK (satu tempat saja; semua halaman memakai {{ JUDUL }}) ---
JUDUL_PROYEK = "Sistem Klasifikasi Spektrum dan Fase Evolusi Bintang Berbasis Suhu dengan Random Forest"
NAMA_APLIKASI = "AstroClass"
KODE_PROYEK = "A07"


@app.context_processor
def sisipkan_judul():
    """Membuat JUDUL, NAMA_APP, dan KODE tersedia di semua template Jinja."""
    return {"JUDUL": JUDUL_PROYEK, "NAMA_APP": NAMA_APLIKASI, "KODE": KODE_PROYEK}


TIPE_BINTANG = {
    0: "Brown Dwarf (Katai Cokelat - Tidak tersedia di katalog HYG)",
    1: "Red Dwarf (Katai Merah)",
    2: "White Dwarf (Katai Putih)",
    3: "Main Sequence (Deret Utama)",
    4: "Supergiant (Maharaksasa)",
    5: "Hypergiant (Hiperraksasa)"
}

# Nilai standar Matahari (dipakai bila pengguna hanya mengisi suhu)
DEFAULT_SURYA = {"luminositas": 1.0, "radius": 1.0, "magnitudo": 4.83}

# --- 1. MEMUAT DATASET & MELATIH MODEL MACHINE LEARNING ---
df = pd.read_csv(resource_path("Stars.csv"))

X = df[["Temperature", "L", "R", "A_M"]]
y_kelas = df["Spectral_Class"]
y_tipe = df["Type"]

X_train, X_test, y_train, y_test, yt_train, yt_test = train_test_split(
    X, y_kelas, y_tipe, test_size=0.2, random_state=42
)

model_kelas = RandomForestClassifier(n_estimators=100, random_state=42)
model_kelas.fit(X_train, y_train)
akurasi_model = round(accuracy_score(y_test, model_kelas.predict(X_test)) * 100, 1)

model_tipe = RandomForestClassifier(n_estimators=100, random_state=42)
model_tipe.fit(X_train, yt_train)
akurasi_tipe = round(accuracy_score(yt_test, model_tipe.predict(X_test)) * 100, 1)

# Latih ulang pada seluruh data agar prediksi produksi lebih maksimal
model_kelas.fit(X, y_kelas)
model_tipe.fit(X, y_tipe)

# Data tabel "roster" bintang
STAR_DATASET = []
for idx, row in df.iterrows():
    jenis = TIPE_BINTANG.get(int(row["Type"]), "Unknown")
    STAR_DATASET.append({
        "nama": f"STAR-{idx+1:03d} [{row['Spectral_Class']} - {jenis.split(' (')[0]}]",
        "suhu": int(row["Temperature"]),
        "luminositas": float(row["L"]),
        "radius": round(float(row["R"]), 4),
        "magnitudo": float(row["A_M"]),
        "kelas": str(row["Spectral_Class"]).strip(),
        "warna": str(row["Color"]).strip(),
        "jenis": jenis
    })


def proses_fisika_dan_ml(suhu, luminositas, radius, magnitudo):
    # A. Fisika teoretis (Hukum Wien & batas Harvard)
    lambda_max_nm = 2897771.955 / suhu

    if suhu > 30000:
        kelas_teori, warna_hex = "O", "#41a6f6"
    elif suhu >= 10000:
        kelas_teori, warna_hex = "B", "#9be0ff"
    elif suhu >= 7500:
        kelas_teori, warna_hex = "A", "#f4f4f4"
    elif suhu >= 6000:
        kelas_teori, warna_hex = "F", "#fff0a8"
    elif suhu >= 5200:
        kelas_teori, warna_hex = "G", "#ffcd75"
    elif suhu >= 3700:
        kelas_teori, warna_hex = "K", "#ef7d57"
    else:
        kelas_teori, warna_hex = "M", "#b13e53"

    # B. Prediksi Random Forest
    fitur = pd.DataFrame([{
        "Temperature": suhu, "L": luminositas, "R": radius, "A_M": magnitudo
    }])
    prediksi_kelas = str(model_kelas.predict(fitur)[0])
    probabilitas = round(float(max(model_kelas.predict_proba(fitur)[0])) * 100, 1)
    tipe_kode = int(model_tipe.predict(fitur)[0])
    tipe_nama = TIPE_BINTANG.get(tipe_kode, "Unknown")
    probabilitas_tipe = round(float(max(model_tipe.predict_proba(fitur)[0])) * 100, 1)

    cocok = prediksi_kelas == kelas_teori
    return {
        "suhu": suhu,
        "kelas_teori": kelas_teori,
        "ml_kelas": prediksi_kelas,
        "ml_confidence": probabilitas,
        "ml_fase": tipe_nama,
        "ml_fase_confidence": probabilitas_tipe,
        "akurasi_sistem": akurasi_model,
        "akurasi_tipe": akurasi_tipe,
        "warna_hex": warna_hex,
        "lambda_max": round(lambda_max_nm, 2),
        "cocok": cocok,
        "deskripsi": (
            f"Scan selesai! Teori Harvard: Kelas {kelas_teori}. "
            f"Prediksi AI: Kelas {prediksi_kelas} (keyakinan {probabilitas}%), "
            f"fase evolusi {tipe_nama}. "
            + ("Keduanya SEPAKAT." if cocok else "Teori dan AI BERBEDA, cek parameter luminositas/radius.")
        )
    }


# --- FONT OFFLINE (opsional) ---
FONTS_CSS = resource_path(os.path.join("static", "css", "fonts.css"))
_POLA_LINK_GOOGLE = re.compile(r"<link[^>]+fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*", re.I)


@app.after_request
def pakai_font_lokal(resp):
    if not os.path.exists(FONTS_CSS):
        return resp
    if resp.mimetype != "text/html" or resp.direct_passthrough:
        return resp
    html = resp.get_data(as_text=True)
    html = _POLA_LINK_GOOGLE.sub("", html)
    tag = '<link rel="stylesheet" href="/static/css/fonts.css">\n'
    html = html.replace("</head>", tag + "</head>", 1)
    resp.set_data(html)
    return resp


# --- RUTE HALAMAN ---
@app.route("/")
def menu_awal():
    return render_template("menu.html")


@app.route("/scanner")
def index():
    return render_template("index.html", dataset=STAR_DATASET, akurasi=akurasi_model)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/teori")
def teori():
    return render_template("teori.html")


@app.route("/api/klasifikasi", methods=["POST"])
def api_klasifikasi():
    data = request.get_json(silent=True) or {}
    try:
        suhu = float(data.get("suhu"))
        if suhu <= 0:
            return jsonify({"error": "Suhu Kelvin harus lebih besar dari 0!"}), 400

        nilai, default_dipakai = {}, []
        for kunci, standar in DEFAULT_SURYA.items():
            mentah = data.get(kunci)
            if mentah in (None, ""):
                nilai[kunci] = standar
                default_dipakai.append(kunci)
            else:
                nilai[kunci] = float(mentah)

        hasil = proses_fisika_dan_ml(suhu, **nilai)
        hasil["default_dipakai"] = default_dipakai
        return jsonify(hasil)
    except (ValueError, TypeError):
        return jsonify({"error": "Input angka tidak valid!"}), 400


@app.route("/api/source-code")
def api_source_code():
    """Mengirimkan isi berkas kode proyek secara langsung untuk ditampilkan di System Blueprint."""
    allowed_files = {
        "app.py": {"path": "app.py", "desc": "Backend Flask & Model Random Forest"},
        "stars_hyg.py": {"path": "stars_hyg.py", "desc": "Pipeline Dataset HYG v4.2 -> Stars.csv"},
        "terapkan_judul.py": {"path": "terapkan_judul.py", "desc": "Utilitas Pembaruan Judul Template"},
        "templates/index.html": {"path": os.path.join("templates", "index.html"), "desc": "Halaman Utama Scanner & Grafik"},
        "templates/about.html": {"path": os.path.join("templates", "about.html"), "desc": "Halaman Crew, Comm-Link & Blueprint"},
        "templates/teori.html": {"path": os.path.join("templates", "teori.html"), "desc": "Halaman Landasan Teori Astrofisika"},
        "templates/menu.html": {"path": os.path.join("templates", "menu.html"), "desc": "Halaman Menu Utama 16-Bit"},
        "static/css/style.css": {"path": os.path.join("static", "css", "style.css"), "desc": "Stylesheet Utama Retro 16-Bit"},
        "static/css/menu.css": {"path": os.path.join("static", "css", "menu.css"), "desc": "Stylesheet Halaman Menu Utama"},
        "static/css/teori.css": {"path": os.path.join("static", "css", "teori.css"), "desc": "Stylesheet Halaman Landasan Teori"},
        "static/css/about-dialog.css": {"path": os.path.join("static", "css", "about-dialog.css"), "desc": "Stylesheet Modal Comm-Link Visual Novel"},
        "static/css/js/script.js": {"path": os.path.join("static", "css", "js", "script.js"), "desc": "Logika Interaktif Scanner & Grafik"},
        "static/css/bgm.js": {"path": os.path.join("static", "css", "bgm.js"), "desc": "Synthesizer Backsound 16-Bit Web Audio"},
    }

    result = {}
    for key, info in allowed_files.items():
        full_path = resource_path(info["path"])
        if os.path.exists(full_path):
            with open(full_path, "r", encoding="utf-8") as f:
                code_text = f.read()
            result[key] = {
                "meta": f"{key} • {info['desc']} ({len(code_text.splitlines())} baris)",
                "code": code_text,
            }

    return jsonify(result)


# --- MENJALANKAN APLIKASI ---
def cari_port_kosong(awal=5000, akhir=5050):
    """Cari port lokal yang bebas (berguna bila aplikasi dibuka dua kali)."""
    for port in range(awal, akhir + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Tidak ada port kosong pada rentang 5000-5050.")


if __name__ == "__main__":
    if getattr(sys, "frozen", False):
        port = cari_port_kosong()
        alamat = f"http://127.0.0.1:{port}/"
        print("=" * 56)
        print(f" {NAMA_APLIKASI} ({KODE_PROYEK}) sedang berjalan")
        print(f" {JUDUL_PROYEK}")
        print(f" Alamat : {alamat}")
        print(" Tutup jendela ini untuk menghentikan aplikasi.")
        print("=" * 56)
        threading.Timer(1.2, lambda: webbrowser.open(alamat)).start()
        app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
    else:
        app.run(debug=True)
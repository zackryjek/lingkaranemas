import pandas as pd
from flask import Flask, render_template, request, jsonify
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

app = Flask(__name__)

TIPE_BINTANG = {
    0: "Brown Dwarf (Katai Cokelat)",
    1: "Red Dwarf (Katai Merah)",
    2: "White Dwarf (Katai Putih)",
    3: "Main Sequence (Deret Utama)",
    4: "Supergiant (Maharaksasa)",
    5: "Hypergiant (Hiperraksasa)"
}

# Nilai standar Matahari (dipakai bila pengguna hanya mengisi suhu)
DEFAULT_SURYA = {"luminositas": 1.0, "radius": 1.0, "magnitudo": 4.83}

# --- 1. MEMUAT DATASET & MELATIH MODEL MACHINE LEARNING ---
df = pd.read_csv("Stars.csv")

X = df[["Temperature", "L", "R", "A_M"]]
y_kelas = df["Spectral_Class"]
y_tipe = df["Type"]

X_train, X_test, y_train, y_test = train_test_split(X, y_kelas, test_size=0.2, random_state=42)

model_kelas = RandomForestClassifier(n_estimators=100, random_state=42)
model_kelas.fit(X_train, y_train)
akurasi_model = round(accuracy_score(y_test, model_kelas.predict(X_test)) * 100, 1)

# Latih ulang pada seluruh data, lalu latih model fase evolusi
model_kelas.fit(X, y_kelas)
model_tipe = RandomForestClassifier(n_estimators=100, random_state=42)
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
    tipe_nama = TIPE_BINTANG.get(int(model_tipe.predict(fitur)[0]), "Unknown")

    cocok = prediksi_kelas == kelas_teori
    return {
        "suhu": suhu,
        "kelas_teori": kelas_teori,
        "ml_kelas": prediksi_kelas,
        "ml_confidence": probabilitas,
        "ml_fase": tipe_nama,
        "akurasi_sistem": akurasi_model,
        "warna_hex": warna_hex,
        "lambda_max": round(lambda_max_nm, 2),
        "cocok": cocok,
        "deskripsi": (
            f"Scan selesai! Teori Harvard: Kelas {kelas_teori}. "
            f"Prediksi AI: Kelas {prediksi_kelas} (keyakinan {probabilitas}%), "
            f"fase evolusi {tipe_nama}. "
            + ("Keduanya SEPAKAT." if cocok else "Teori dan AI BERBEDA, cek label dataset.")
        )
    }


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

# BARU: halaman teori stellar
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


if __name__ == "__main__":
    app.run(debug=True)

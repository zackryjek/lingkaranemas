"""Menerapkan judul proyek ke semua template HTML.

Judul: "Sistem Klasifikasi Spektrum dan Fase Evolusi Bintang Berbasis Suhu dengan Random Forest"

Cara pakai (dari folder project, sejajar dengan app.py):
    python terapkan_judul.py
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(BASE, "templates")

PERUBAHAN = {
    "menu.html": [
        ("<title>Stellar Temperature Classifier (A07) - Menu Awal</title>",
         "<title>{{ JUDUL }} - Menu Awal</title>"),
        ('<p class="start-sub">Klasifikasi Temperatur &amp; Fase Evolusi Bintang</p>',
         '<p class="start-sub">{{ JUDUL }}</p>'),
    ],
    "index.html": [
        ("<title>Stellar Temperature Classifier (A07) - 16-Bit Edition</title>",
         "<title>{{ JUDUL }}</title>"),
        ("<p>Hukum Wien + Klasifikasi Harvard + Random Forest &mdash; model terlatih dari",
         "<p>{{ JUDUL }} &mdash; model terlatih dari"),
    ],
    "about.html": [
        ("<title>About Us - Stellar Temperature Classifier (A07)</title>",
         "<title>About Us - {{ JUDUL }}</title>"),
        ("<strong>Stellar Temperature Classifier (A07)</strong> adalah",
         "<strong>{{ JUDUL }}</strong> (<em>{{ NAMA_APP }}, {{ KODE }}</em>) adalah"),
    ],
    "teori.html": [
        ("<title>Teori Stellar - Stellar Temperature Classifier (A07)</title>",
         "<title>Teori Stellar - {{ JUDUL }}</title>"),
        ("di balik <strong>Stellar Classifier (A07)</strong>",
         "di balik <strong>{{ JUDUL }}</strong>"),
    ],
}


def main():
    ada_masalah = False
    for nama, daftar in PERUBAHAN.items():
        path = os.path.join(TPL, nama)
        if not os.path.exists(path):
            print(f"[LEWAT]  {nama}: file tidak ditemukan di {TPL}")
            ada_masalah = True
            continue

        with open(path, "r", encoding="utf-8", newline="") as f:
            isi = f.read()
        asli = isi
        hasil = []
        for lama, baru in daftar:
            if baru in isi:
                hasil.append("sudah")
            elif lama in isi:
                isi = isi.replace(lama, baru, 1)
                hasil.append("diganti")
            else:
                hasil.append("TIDAK DITEMUKAN")
                ada_masalah = True
                print(f"[PERIKSA] {nama}: teks ini tidak ditemukan, ganti manual:\n          {lama}")

        if isi != asli:
            with open(path + ".bak", "w", encoding="utf-8", newline="") as f:
                f.write(asli)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(isi)
        print(f"[OK]     {nama}: " + ", ".join(hasil))

    print()
    if ada_masalah:
        print("Selesai dengan catatan di atas. Pastikan app.py versi terbaru sudah dipakai.")
        sys.exit(1)
    print("Selesai. Jalankan ulang aplikasi (python app.py) lalu tekan Ctrl+F5 di browser.")


if __name__ == "__main__":
    main()
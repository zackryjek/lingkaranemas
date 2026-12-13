# Stellar Temperature Classifier (A07)

Aplikasi web interaktif bertema retro 16-bit untuk mengklasifikasikan **kelas spektral bintang (O–M)** dan **fase evolusi bintang** berdasarkan **Hukum Pergeseran Wien**, **Klasifikasi Harvard**, dan **Random Forest**. Dikembangkan oleh **Tim Lingkaran Emas** — Program Studi Fisika, **Universitas Pendidikan Indonesia (UPI)**[cite: 20].

## Fitur Utama

* **Menu Awal Retro 16-Bit (`/`):** Latar bintang bergerak sesuai spektrum O–M, *sprite* animasi, bar skor ala *arcade*, navigasi *keyboard* & *mouse*, efek suara, serta *flowchart* alur penggunaan[cite: 20].
* **Scanner & Klasifikasi Bintang:** Prediksi kelas spektral dan tipe evolusi bintang menggunakan model *Random Forest* yang dilatih pada dataset `Stars.csv` serta dukungan konversi/eksplorasi dataset HYG (`stars_hyg.py`).
* **Halaman Teori Stellar (`/teori`):** Materi dan penjelasan konsep klasifikasi spektral, Hukum Pergeseran Wien, dan evolusi bintang.
* **About Us (`/about`):** Profil anggota tim pengembang beserta *sprite* karakter dan layar dialog interaktif.

## Struktur Proyek

```text
lingkaranemas/
├── app.py              # Aplikasi utama Flask & endpoint klasifikasi
├── stars_hyg.py        # Utilitas pemrosesan / konversi dataset HYG ke format Stars.csv
├── Stars.csv           # Dataset bintang untuk pelatihan/pengujian model
├── req.txt             # Daftar dependensi Python
├── Procfile            # Konfigurasi proses deployment
├── static/
│   └── css/            # Stylesheet, script (bgm.js, script.js), dan aset gambar (images/)
└── templates/
    ├── menu.html       # Halaman menu awal
    ├── index.html      # Halaman scanner / klasifikasi
    ├── teori.html      # Halaman teori stellar
    ├── about.html      # Halaman profil tim
    └── _howto.html     # Komponen panduan / modal bantuan

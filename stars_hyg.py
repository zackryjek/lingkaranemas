"""Konversi HYG v4.2 -> Stars.csv (format sama dengan dataset lama).
Pemakaian: python stars_hyg.py hygdata_v42_csv.gz
Sumber data: HYG Database (astronexus.com/hyg), lisensi CC BY-SA 4.0 - cantumkan atribusi.
"""
import re
import sys
import numpy as np
import pandas as pd

SUMBER = sys.argv[1] if len(sys.argv) > 1 else "hygdata_v42_csv.gz"
UKURAN_PER_GRUP = 120   # maks. bintang per grup (tipe / kelas) agar seimbang
SEED = 42

h = pd.read_csv(SUMBER, low_memory=False)
h["spect"] = h["spect"].fillna("").astype(str).str.strip()
h = h.dropna(subset=["ci", "lum", "absmag"])
h = h[h["lum"] > 0].copy()

# --- Kelas spektral, sub-kelas, & kelas luminositas dari tipe MK ---
pola = re.compile(
    r"^([OBAFGKM])\s*([\d.]*)(?:[-/][\d.]*)?\s*:?\s*"
    r"(Ia\+|Iab|Ia|Ib|III|II|IV|I|VII|VI|V|0)(?![A-Za-z])"
)

def urai(s):
    m = pola.match(s)
    if m:
        sub = float(m.group(2)) if m.group(2) else 5.0
        return (m.group(1), sub, m.group(3))
    return (s[:1], 5.0, None)

h[["kelas_mk", "sub_kelas", "lc"]] = h["spect"].apply(lambda s: pd.Series(urai(s)))
h = h[h["kelas_mk"].isin(list("OBAFGKM")) | h["spect"].str.startswith("D")]

# --- Suhu: kalibrasi MK untuk bintang O/B0 (mengatasi batas atas B-V & kemerahan antarbintang),
#     rumus Ballesteros (2012) untuk kelas B1 hingga M ---
bv = h["ci"].clip(-0.4, 2.0)
h["t_ball"] = 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62))

def hitung_suhu(r):
    if r["kelas_mk"] == "O":
        # Kalibrasi Pecaut & Mamajek: O3 (~44.500 K) hingga O9.5 (~31.000 K)
        sub = np.clip(r["sub_kelas"], 2.0, 9.5)
        return 48500 - (sub * 1850)
    if r["kelas_mk"] == "B" and r["sub_kelas"] <= 1.0:
        # B0 - B1 (~25.500 - 30.000 K)
        return 30000 - (r["sub_kelas"] * 4500)
    return r["t_ball"]

h["Temperature"] = h.apply(hitung_suhu, axis=1)
h["L"] = h["lum"]
h["A_M"] = h["absmag"]

# --- Radius dari Stefan-Boltzmann (satuan surya, T_sun = 5772 K IAU 2015) ---
h["R"] = np.sqrt(h["L"]) / (h["Temperature"] / 5772) ** 2

# --- Tipe bintang (skema 1-5 dari katalog HYG), dengan filter kewajaran fisika ---
def tipe(r):
    s, lc, L, R = r["spect"], r["lc"], r["L"], r["R"]
    if s.startswith("D"):
        return 2                                   # white dwarf
    if lc in ("Ia+", "Ia", "0") and 1e5 <= L <= 1e7 and 200 <= R <= 2500:
        return 5                                   # hypergiant
    if lc in ("Ia", "Iab", "Ib", "I") and 1e3 <= L <= 1e6 and 20 <= R <= 800:
        return 4                                   # supergiant
    if lc == "V" and r["kelas_mk"] == "M" and L <= 0.2:
        return 1                                   # red dwarf
    if lc == "V" and r["kelas_mk"] != "M" and 1e-3 <= L <= 1e6 and R <= 30:
        return 3                                   # main sequence
    return None                                    # raksasa (II/III/IV) / data janggal: dibuang

h["Type"] = h.apply(tipe, axis=1)
h = h.dropna(subset=["Type"]).copy()
h["Type"] = h["Type"].astype(int)

# Rentang suhu wajar
h = h[(h["Temperature"] >= 2000) & (h["Temperature"] <= 60000)]

# Buang baris yang suhu B-V-nya bertentangan jauh dengan kelas MK
URUT = "OBAFGKM"
def kelas_suhu(t):
    return (
        "O" if t > 30000 else
        "B" if t >= 10000 else
        "A" if t >= 7500 else
        "F" if t >= 6000 else
        "G" if t >= 5200 else
        "K" if t >= 3700 else "M"
    )

selisih = (
    h["Temperature"].apply(kelas_suhu).map(URUT.index)
    - h["kelas_mk"].map(lambda k: URUT.index(k) if k in URUT else 3)
).abs()
h = h[(h["Type"] == 2) | (selisih <= 1)]

# Kelas spektral: gunakan kelas dari tipe MK; WD pakai kelas dari suhu
h["Spectral_Class"] = np.where(
    h["Type"] == 2,
    h["Temperature"].apply(kelas_suhu),
    h["kelas_mk"]
)

WARNA = {
    "O": "Blue",
    "B": "Blue-white",
    "A": "White",
    "F": "Yellow-white",
    "G": "Yellow",
    "K": "Orange",
    "M": "Red"
}
h["Color"] = h["Spectral_Class"].map(WARNA)

# --- Seimbangkan: pertahankan semua kelas O & Hypergiant yang langka, sisanya sampling ---
rng = np.random.RandomState(SEED)
potongan = []
for (t, k), g in h.groupby(["Type", h["Spectral_Class"].where(h["Type"] == 3, "-")]):
    if k == "O" or t == 5:
        potongan.append(g)  # ambil semua sampel langka agar Random Forest mengenali polanya
    else:
        batas = 60 if t == 3 else UKURAN_PER_GRUP
        potongan.append(g.sample(min(len(g), batas), random_state=rng))

out = pd.concat(potongan).sample(frac=1, random_state=SEED)

kolom = ["Temperature", "L", "R", "A_M", "Color", "Spectral_Class", "Type"]
out = out[kolom].copy()
out["Temperature"] = out["Temperature"].round(0).astype(int)
out["L"] = out["L"].round(6)
out["R"] = out["R"].round(4)
out["A_M"] = out["A_M"].round(3)
out.to_csv("Stars.csv", index=False)

print("Total baris:", len(out))
print("\nDistribusi Tipe Evolusi:")
print(out["Type"].value_counts().sort_index().to_string())
print("\nDistribusi Kelas Spektral:")
print(out["Spectral_Class"].value_counts().to_string())
"""
Gabungkan hasil semua laptop + Colab (file di folder results/) menjadi satu tabel dan grafik.

Cara pakai: kumpulkan semua file summary_*.csv dan spec_*.json dari tiap anggota
ke folder results/, lalu jalankan:
    python compare_results.py
"""
import glob
import json
import os
import sys

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder = sys.argv[1] if len(sys.argv) > 1 else "results"

frames, specs = [], []
for p in sorted(glob.glob(os.path.join(folder, "summary_*.csv"))):
    tag = os.path.basename(p)[len("summary_"):-len(".csv")]
    d = pd.read_csv(p)
    d["mesin"] = tag
    frames.append(d)
    sp = os.path.join(folder, f"spec_{tag}.json")
    if os.path.exists(sp):
        s = json.load(open(sp))
        specs.append({"mesin": tag, "hostname": s["hostname"], "cpu": s["cpu"],
                      "core_fisik": s["core_fisik"], "core_logis": s["core_logis"],
                      "ram_gb": s["ram_gb"], "os": s["os"], "tanggal": s["tanggal"]})

if not frames:
    sys.exit(f"Tidak ada summary_*.csv di folder '{folder}'.")

all_df = pd.concat(frames)
all_df.to_csv(os.path.join(folder, "gabungan_semua_mesin.csv"), index=False)
pd.DataFrame(specs).to_csv(os.path.join(folder, "gabungan_spesifikasi.csv"), index=False)

print("\n== Spesifikasi ==")
print(pd.DataFrame(specs).to_string(index=False))

# Tabel pivot: waktu rata-rata, tugas x pool x worker per mesin
for task in ["hitung", "menunggu"]:
    sub = all_df[(all_df.task == task) & (all_df.pool == "process")]
    print(f"\n== Waktu rata-rata (detik), tugas {task}, ProcessPool ==")
    print(sub.pivot(index="workers", columns="mesin", values="mean_s").round(3))
    print(f"\n== Speedup, tugas {task}, ProcessPool ==")
    print(sub.pivot(index="workers", columns="mesin", values="speedup").round(2))

# Grafik speedup semua mesin (ProcessPool)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
for ax, task in zip(axes, ["hitung", "menunggu"]):
    for mesin, d in all_df[(all_df.task == task) & (all_df.pool == "process")].groupby("mesin"):
        d = d.sort_values("workers")
        ax.plot(d.workers, d.speedup, "o-", label=mesin)
    ws = sorted(all_df.workers.unique())
    ax.plot(ws, ws, ":", color="gray", label="ideal")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log", base=2)
    ax.set_xticks(ws)
    ax.set_xticklabels(ws)
    ax.set_yticks(ws)
    ax.set_yticklabels(ws)
    ax.set_xlabel("Jumlah worker")
    ax.set_ylabel("Speedup (T1 / Tw)")
    ax.set_title(f"Tugas {task} (ProcessPool)")
    ax.grid(alpha=0.3)
    ax.legend()
fig.tight_layout()
out = os.path.join(folder, "grafik_perbandingan.png")
fig.savefig(out, dpi=150)
print(f"\nGrafik perbandingan: {out}")

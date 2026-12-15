"""
UAS AKSO - Studi Kasus C: "Menambah worker, makin cepat?"

N = 139 (3 digit terakhir NIM ketua kelompok). N dipakai sebagai:
  - jumlah tugas (job) yang dikerjakan para worker, dan
  - seed acak: random.seed(139) untuk menentukan ukuran tiap tugas hitung.

Yang diukur (sesuai soal):
  - Waktu dengan 1, 2, 4, 8 worker
  - untuk tugas HITUNG (CPU-bound) dan tugas MENUNGGU (I/O-bound, disimulasikan sleep)
  - tiap pengukuran diulang 3 kali, diambil rata-ratanya

Eksplorasi bawaan (nilai tambah):
  - ProcessPool (proses) vs ThreadPool (thread)  -> kaitan dengan GIL
  - baseline serial tanpa pool                   -> biaya pembuatan pool
  - opsi --extra-workers 16 32                   -> worker di atas jumlah core

Pemakaian:
    python experiment_c.py                      # semua default (N=139, 3 ulangan)
    python experiment_c.py --label ASUS-SAMI    # nama laptop untuk nama file hasil
    python experiment_c.py --extra-workers 16   # tambah titik 16 worker
"""
import argparse
import datetime
import json
import os
import platform
import random
import socket
import statistics
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

N = 139                      # 3 digit terakhir NIM ketua kelompok
CPU_LOOP_MIN = 400_000       # ukuran tugas hitung: jumlah iterasi loop
CPU_LOOP_MAX = 600_000
WAIT_SECONDS = 0.03          # lama satu tugas menunggu (simulasi baca jaringan/disk)
REPEATS = 3
WORKERS = [1, 2, 4, 8]


# --------------------------------------------------------------------------
# Tugas (harus ada di level modul supaya bisa dikirim ke proses lain / spawn)
# --------------------------------------------------------------------------
def cpu_task(loops):
    """Tugas hitung: murni memakai CPU, tidak ada waktu tunggu."""
    s = 0
    for i in range(loops):
        s += (i * i) % 7
    return s


def wait_task(seconds):
    """Tugas menunggu: CPU hampir tidak dipakai (contoh: menunggu respons I/O)."""
    time.sleep(seconds)
    return seconds


def make_jobs(n=N):
    """Buat n tugas dengan seed = n, sehingga hasil bisa direproduksi di semua laptop."""
    random.seed(n)
    cpu_jobs = [random.randint(CPU_LOOP_MIN, CPU_LOOP_MAX) for _ in range(n)]
    wait_jobs = [WAIT_SECONDS] * n
    return cpu_jobs, wait_jobs


# --------------------------------------------------------------------------
# Pengukuran
# --------------------------------------------------------------------------
def run_once(fn, jobs, pool, workers):
    """Ukur waktu satu kali menyelesaikan semua job. Pembuatan pool ikut dihitung."""
    start = time.perf_counter()
    if pool == "serial":
        for j in jobs:
            fn(j)
    elif pool == "process":
        with ProcessPoolExecutor(max_workers=workers) as ex:
            list(ex.map(fn, jobs, chunksize=1))
    elif pool == "thread":
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(fn, jobs))
    else:
        raise ValueError(pool)
    return time.perf_counter() - start


def run_experiment(n=N, repeats=REPEATS, workers=None, extra_workers=None, verbose=True):
    """Kembalikan list of dict: task, pool, workers, rep, seconds."""
    import pandas as pd

    workers = list(workers or WORKERS)
    if extra_workers:
        workers += [w for w in extra_workers if w not in workers]
    cpu_jobs, wait_jobs = make_jobs(n)
    tasks = {"hitung": (cpu_task, cpu_jobs), "menunggu": (wait_task, wait_jobs)}

    rows = []
    for task, (fn, jobs) in tasks.items():
        configs = [("serial", 1)] + [(p, w) for p in ("process", "thread") for w in workers]
        for pool, w in configs:
            for rep in range(1, repeats + 1):
                sec = run_once(fn, jobs, pool, w)
                rows.append(dict(task=task, pool=pool, workers=w, rep=rep, seconds=sec))
                if verbose:
                    print(f"[{task:8s}] {pool:7s} workers={w:2d} ulangan {rep}: {sec:7.3f} s", flush=True)
    return pd.DataFrame(rows)


def summarize(df):
    """Rata-rata 3 ulangan, speedup (terhadap 1 worker pada pool yang sama), efisiensi."""
    g = df.groupby(["task", "pool", "workers"])["seconds"]
    out = g.agg(mean_s="mean", std_s="std").reset_index()
    base = out[out.workers == 1].set_index(["task", "pool"])["mean_s"]
    out["speedup"] = out.apply(lambda r: base[(r.task, r.pool)] / r.mean_s, axis=1)
    out["efficiency"] = out["speedup"] / out["workers"]
    return out.round(4)


# --------------------------------------------------------------------------
# Spesifikasi mesin
# --------------------------------------------------------------------------
def _read_cpu_model():
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "isi manual"


def _read_caches():
    """Cache dari lscpu (Linux/Colab/Docker). Di Windows isi manual (lihat README)."""
    try:
        txt = subprocess.run(["lscpu"], capture_output=True, text=True, timeout=5).stdout
        keep = ("L1d", "L1i", "L2", "L3")
        return {l.split(":")[0].strip(): l.split(":", 1)[1].strip()
                for l in txt.splitlines() if l.split(":")[0].strip().startswith(keep)}
    except Exception:
        return {"cache": "isi manual (Windows: Task Manager > Performance > CPU)"}


def get_specs(label=None):
    import psutil
    return {
        "label": label or os.environ.get("LAPTOP_NAME") or socket.gethostname(),
        "hostname": socket.gethostname(),
        "tanggal": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cpu": _read_cpu_model(),
        "core_fisik": psutil.cpu_count(logical=False),
        "core_logis": os.cpu_count(),
        "ram_gb": round(psutil.virtual_memory().total / 1024**3, 1),
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "cache": _read_caches(),
    }


def print_header(specs, n=N):
    print("=" * 64)
    print(f"Hostname : {specs['hostname']}   (label: {specs['label']})")
    print(f"Tanggal  : {specs['tanggal']}")
    print(f"N (seed) : {n}")
    print(f"CPU      : {specs['cpu']}")
    print(f"Core     : {specs['core_fisik']} fisik / {specs['core_logis']} logis")
    print(f"RAM      : {specs['ram_gb']} GB | OS: {specs['os']} | Python {specs['python']}")
    for k, v in specs["cache"].items():
        print(f"{k:9s}: {v}")
    print("=" * 64)


def plot_summary(summary, specs, path=None):
    import matplotlib
    if path:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, task in zip(axes, ["hitung", "menunggu"]):
        sub = summary[(summary.task == task) & (summary.pool != "serial")]
        for pool, mk in [("process", "o-"), ("thread", "s--")]:
            d = sub[sub.pool == pool].sort_values("workers")
            ax.errorbar(d.workers, d.mean_s, yerr=d.std_s.fillna(0), fmt=mk, capsize=3, label=pool)
        ax.axvline(specs["core_logis"], color="gray", ls=":", label=f"{specs['core_logis']} core logis")
        ax.set_xscale("log", base=2)
        ax.set_xticks(sorted(sub.workers.unique()))
        ax.set_xticklabels(sorted(sub.workers.unique()))
        ax.set_xlabel("Jumlah worker")
        ax.set_ylabel("Waktu rata-rata (detik)")
        ax.set_title(f"Tugas {task}")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.suptitle(f"{specs['label']} ({specs['hostname']}) - {specs['tanggal']}  | N={N}")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
        plt.close(fig)
    return fig


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=N, help="N = 3 digit terakhir NIM ketua (default 139)")
    ap.add_argument("--repeats", type=int, default=REPEATS)
    ap.add_argument("--workers", type=int, nargs="+", default=WORKERS)
    ap.add_argument("--extra-workers", type=int, nargs="*", default=[], help="eksplorasi, mis. 16 32")
    ap.add_argument("--label", default=None, help="nama laptop untuk nama file (default: hostname)")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()

    specs = get_specs(a.label)
    print_header(specs, a.n)
    os.makedirs(a.out, exist_ok=True)

    df = run_experiment(a.n, a.repeats, a.workers, a.extra_workers)
    summary = summarize(df)
    print("\nRINGKASAN (rata-rata dari", a.repeats, "ulangan)")
    print(summary.to_string(index=False))

    tag = "".join(c if c.isalnum() or c in "-_" else "_" for c in specs["label"])
    df.to_csv(f"{a.out}/raw_{tag}.csv", index=False)
    summary.to_csv(f"{a.out}/summary_{tag}.csv", index=False)
    with open(f"{a.out}/spec_{tag}.json", "w") as f:
        json.dump(specs, f, indent=2, ensure_ascii=False)
    plot_summary(summary, specs, f"{a.out}/grafik_{tag}.png")
    print(f"\nTersimpan di folder '{a.out}/' (raw, summary, spec, grafik) dengan label '{tag}'.")


if __name__ == "__main__":
    main()

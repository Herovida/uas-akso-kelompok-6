# UAS AKSO - Studi Kasus C: Menambah worker, makin cepat?

**N = 139** (3 digit terakhir NIM ketua kelompok).
N dipakai dua kali: (1) jumlah tugas = 139 per eksperimen, (2) `random.seed(139)` untuk ukuran tiap tugas hitung.

## Isi folder

| File | Fungsi |
|---|---|
| `experiment_c.py` | Kode eksperimen (dipakai notebook dan Docker) |
| `notebook_C.ipynb` | Notebook untuk laptop dan Colab (output sengaja dikosongkan: jalankan sendiri) |
| `compare_results.py` | Menggabungkan hasil semua laptop + Colab menjadi tabel dan grafik |
| `requirements.txt` | Versi library (untuk Docker / laptop lain) |
| `Dockerfile` | Menjalankan ulang eksperimen di mesin mana pun |
| `results/` | Tempat file hasil (`raw_*`, `summary_*`, `spec_*`, `grafik_*`) |
| `screenshots/` | Taruh screenshot di sini (hostname + tanggal harus terlihat) |

## Apa yang diukur

- **Tugas hitung** (CPU-bound): 139 tugas, tiap tugas loop 400-600 ribu iterasi.
- **Tugas menunggu** (I/O-bound): 139 tugas, tiap tugas `sleep` 0,03 detik (meniru menunggu disk/jaringan).
- Jumlah worker: **1, 2, 4, 8**. Tiap pengukuran diulang **3 kali**, dilaporkan rata-ratanya.
- Eksplorasi bawaan: ProcessPool vs ThreadPool, baseline serial, opsi worker di atas jumlah core.
- Waktu pembuatan pool ikut dihitung (itu biaya nyata menambah worker).

## Langkah untuk setiap anggota (laptop)

1. Install Python 3.11+ lalu: `pip install -r requirements.txt` (tambah `jupyter` bila ingin memakai notebook).
2. Tutup aplikasi berat (browser, game, dll.), colokkan charger, dan jangan pakai mode hemat daya. Syaratnya sama di semua pengukuran.
3. Jalankan salah satu:
   - Terminal: `python experiment_c.py --label NAMA-LAPTOP` (contoh `ASUS-SAMI`), atau
   - Notebook: buka `notebook_C.ipynb`, ganti `LABEL`, jalankan semua sel.
4. **Screenshot**: header yang memuat hostname dan tanggal, tabel ringkasan, dan grafik.
5. Cache CPU: di Linux otomatis terbaca. Di Windows lihat Task Manager > Performance > CPU (L1/L2/L3), lalu isi manual di laporan.
6. Kirim isi folder `results/` ke ketua kelompok.

## Langkah Colab

1. Buka Colab, upload `notebook_C.ipynb`, jalankan sel 1 (upload `experiment_c.py`), ubah `LABEL = "COLAB"`.
2. Jalankan semua sel, screenshot, lalu unduh folder `results` (`!zip -r results.zip results`).
3. Catat jumlah core Colab (tampil di header) dan sadari bahwa Colab adalah mesin virtual yang dipakai bersama.

## Langkah Docker (Dockerfile harus bisa dijalankan ulang di laptop lain)

```bash
docker build -t uas-c-139 .
# --hostname dan LAPTOP_NAME supaya hostname di screenshot sesuai nama laptop, bukan ID container
docker run --rm --hostname NAMA-LAPTOP -e LAPTOP_NAME=NAMA-LAPTOP \
    -v "$(pwd)/results:/app/results" uas-c-139
```

Windows PowerShell: ganti `$(pwd)` dengan `${PWD}`.
Contoh eksplorasi: batasi CPU container dengan `--cpus=2` lalu lihat apakah 4 dan 8 worker masih mempercepat.

## Setelah semua hasil terkumpul

Taruh semua `summary_*.csv` dan `spec_*.json` di `results/`, lalu:

```bash
python compare_results.py results
```

Hasil: tabel spesifikasi, tabel waktu dan speedup per mesin, serta `results/grafik_perbandingan.png`.

## Catatan penting

- `--extra-workers 16 32` menambah titik di atas jumlah core (eksplorasi yang menarik). Kalau ada kelompok lain di kasus C, pastikan eksplorasi kalian berbeda dari mereka.
- Angka yang tidak ada di output atau screenshot dianggap tidak ada: jangan menulis angka yang tidak kamu ukur.
- Penggunaan AI (kerangka kode dan draf laporan) wajib ditulis di lampiran laporan.
- Kode diuji dengan Python 3.13 dan versi library di `requirements.txt`. Di Colab cukup pakai library bawaan.

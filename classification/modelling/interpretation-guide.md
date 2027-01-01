# Interpretasi fitur dan laporan perbandingan E1

Script dan pengujian disiapkan untuk dijalankan pengguna; belum dijalankan oleh asisten.

Dari root proyek:

```text
python classification/modelling/logistic-regression-interpretation.py
```

Jika sudah berada di `classification/modelling`:

```text
python logistic-regression-interpretation.py
```

Dependensi tetap memakai `classification/modelling/requirements.txt`. Script menggunakan fungsi dari script test, training, dan threshold yang sudah ada di folder yang sama. Memuat fungsi tersebut tidak menjalankan training, tuning, atau evaluasi test kembali.

## Input

- Model, koefisien CSV, dan metadata di `output/#2-LR-train/`.
- Policy threshold di `output/#3-LR-threshold/selected-threshold.json`.
- Hasil diagnosis kalibrasi di `output/#4-LR-calibration/calibration-results.json`.
- Hasil evaluasi test di `output/#5-LR-test/test-results.json`.
- Kontrak fitur dan summary preprocessing di `classification/outputs/`.
- `classification/datasets/model-ready/X_train.npz`, hanya untuk jumlah observasi kategori dan variasi fitur.

Script memeriksa bahwa model, kontrak, metadata, policy, koefisien CSV, dan matriks train sesuai dengan sumber evaluasi yang sudah dilakukan. Tidak membaca X/y test untuk membuat prediksi baru; hasil test hanya dirangkum dari JSON yang tersimpan. Tidak ada retraining, pemilihan fitur, perubahan threshold, atau pemasangan kalibrator.

## Cara membaca interpretasi

| Kelompok | Cara interpretasi | Batasan |
| --- | --- | --- |
| Maskapai/bandara | Bandingkan selisih koefisien terhadap kategori paling sering di train. Odds ratio = exp(selisih koefisien). | Bukan ranking tingkat delay aktual atau bukti kausal. Jumlah train ditampilkan; kurang dari 100 ditandai sebagai dukungan kecil. |
| Durasi/jarak | Odds ratio = exp(koefisien) untuk kenaikan satu unit standardisasi; satuan aslinya ditampilkan. | Hubungannya kondisional. Durasi dan jarak saling berkaitan sehingga tidak boleh ditafsirkan sebagai efek sebab-akibat. |
| Kalender/jadwal | Gabungkan pasangan sin/cos untuk melihat kontribusi terhadap skor log-odds sepanjang siklus. | Grid jadwal 15 menit waktu lokal; puncak model bukan tingkat delay aktual atau rekomendasi jadwal. |
| Indikator missing | Periksa apakah fitur memiliki variasi pada train. | Bobot nol ketika indikator selalu nol tidak membuktikan missing tidak berkaitan dengan delay. |

Odds adalah `p/(1-p)`; odds ratio bukan rasio probabilitas. Tidak ada peringkat kepentingan global berdasarkan besar koefisien mentah karena jenis dan skala fiturnya berbeda. Laporan tidak menyajikan uji signifikansi atau interval kepercayaan.

Semua kategori one-hot dipakai dalam training, sehingga tanda koefisien kategori mentah terhadap nol tidak mempunyai acuan kategori yang langsung bermakna. Selisih antar-koefisien membuat acuan perbandingan eksplisit. Dukungan kategori dihitung hanya dari X_train, bukan test.

## Keluaran

Folder `classification/modelling/output/#6-LR-interpretation/`:

| File | Isi |
| --- | --- |
| `interpretation-report.md` | Penjelasan fitur, hasil MB-LR, manfaat, keterbatasan, dan ringkasan presentasi. |
| `interpretation-results.json` | Data analisis, identitas input, dan catatan reproduksibilitas. |
| `feature-coefficients.csv` | Seluruh koefisien, variasi fitur train, dan catatan interpretasi. |
| `category-comparisons.csv` | Selisih koefisien, odds ratio, dan dukungan kategori terhadap acuan train. |
| `numeric-effects.csv` | Interpretasi durasi/jarak dalam satuan standardisasi dan satuan asli. |
| `cyclic-profiles.csv` | Kontribusi log-odds sin/cos untuk setiap titik kalender/jadwal. |
| `cyclic-summary.csv` | Titik kontribusi tertinggi/terendah pada grid. |
| `model-comparison.csv` | Metrik MB, LR threshold 0,5, dan LR threshold validation pada validation/test. |
| `category-effects.png` | Contoh kontras kategori terhadap acuan. |
| `cyclic-effects.png` | Grafik gabungan sin/cos. |

CSV memakai UTF-8 dengan BOM dan pemisah koma untuk spreadsheet. Rerun memperbarui sepuluh file hasil; sumber model dan hasil evaluasi sebelumnya tetap.

Laporan menyebut konfigurasi LR dengan F1 validation terpilih, bukan model terbaik di antara semua algoritma. Setelah test dibuka, hasil ini digunakan untuk interpretasi dan pelaporan; pengembangan model berikutnya memerlukan rancangan evaluasi yang menjaga pemisahan data.

## Uji opsional dengan fixture sintetis

Belum dijalankan oleh asisten. Dari root:

```text
python -m unittest discover -s classification/modelling/tests -p test_logistic_regression_interpretation.py
```

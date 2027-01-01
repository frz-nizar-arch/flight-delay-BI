# Pemeriksaan kalibrasi probabilitas LR

Script `logistic-regression-calibration.py` memeriksa apakah kelompok skor prediksi sesuai dengan frekuensi keterlambatan aktual pada validation 2022. Script dan pengujiannya belum dijalankan oleh asisten.

Contoh: pada kelompok dengan rata-rata prediksi 30%, proporsi delay aktual sekitar 30% berarti skor kelompok tersebut sesuai. Proporsi aktual 50% menunjukkan risiko diremehkan; proporsi 10% menunjukkan risiko dilebihkan.

## Menjalankan

Dari root proyek, pada PowerShell Windows atau terminal Linux:

```text
python classification/modelling/logistic-regression-calibration.py
```

Jika sudah berada di folder `classification/modelling`:

```text
python logistic-regression-calibration.py
```

Jika dependensi modelling belum terpasang, dari root jalankan:

```text
python -m pip install -r classification/modelling/requirements.txt
```

Input yang sudah ada:

```text
classification/modelling/output/#2-LR-train/
  logistic-regression-validation-predictions.npz
  logistic-regression-results.json
```

Script juga menggunakan fungsi pemeriksaan input dari `logistic-regression-threshold.py` di folder yang sama. Memuat fungsi tersebut tidak menjalankan analisis threshold. Pertahankan kedua script jika memindahkan file ke perangkat lain.

Tidak diperlukan dataset X, model joblib, atau hasil pemilihan threshold. Probabilitas yang diperiksa sama pada semua threshold keputusan.

## Metode dan cara membaca hasil

| Ukuran/tampilan | Arti |
| --- | --- |
| Uniform bins | Sepuluh rentang tetap: 0-10%, 10-20%, dan seterusnya sampai 100%. |
| Quantile bins | Batas kelompok berdasarkan kuantil skor, untuk jumlah observasi kurang lebih seimbang. Skor sama tidak dipecah; batas berulang digabung. |
| Mean probability | Rata-rata probabilitas LR pada kelompok. |
| Observed delay rate | Proporsi penerbangan berlabel 1 pada kelompok. |
| Observed minus predicted | Nilai positif berarti risiko diremehkan; nilai negatif berarti dilebihkan. |
| Brier score | Rata-rata kuadrat selisih probabilitas dengan label 0/1. Lebih kecil lebih baik; 0 terbaik. Mengukur kualitas probabilitas keseluruhan, bukan hanya kalibrasi. |
| Log loss | Ukuran kualitas probabilitas yang menghukum prediksi yakin tetapi salah; lebih kecil lebih baik. |
| ECE | Rata-rata gap absolut per bin, dibobot jumlah observasi; bergantung pada pengelompokan. |
| Reliability diagram | X = rata-rata prediksi; Y = proporsi delay aktual. Diagonal berarti keduanya sesuai. |

Batas kiri bin termasuk, batas kanan tidak termasuk, kecuali bin terakhir mencakup 1. Contoh pada uniform: skor 0,20 masuk bin [0,20; 0,30), bukan [0,10; 0,20). Batas tepat disimpan sebagai kolom numerik CSV.

Bin kosong tetap ada di tabel: count=0 dan statistik probabilitas kosong, bukan nol. Bin terisi kurang dari 50 observasi ditandai `low_count`; angka 50 hanya penanda deskriptif, bukan jaminan statistik. Nilai ECE tidak diberi label otomatis baik/buruk.

Pembanding menggunakan probabilitas konstan dari proporsi label 1 pada train. Ini berbeda dari Majority Baseline yang selalu memprediksi kelas 0. Proporsi label validation tidak digunakan untuk menentukan probabilitas pembanding.

## Keluaran setelah dijalankan

Folder `classification/modelling/output/#4-LR-calibration/`:

| File | Isi |
| --- | --- |
| `calibration-report.md` | Ringkasan, tabel kedua strategi, interpretasi dan batasan. |
| `calibration-bins-uniform.csv` | Rata-rata prediksi, kejadian aktual, gap dan jumlah baris per rentang. |
| `calibration-bins-quantile.csv` | Statistik yang sama untuk kelompok kuantil. |
| `calibration-metrics.csv` | Ringkasan LR dan pembanding probabilitas konstan dari train. |
| `calibration-reliability.png` | Diagram kalibrasi serta histogram jumlah penerbangan. |
| `calibration-results.json` | Hasil lengkap, aturan pengelompokan, versi dan identitas input. |

CSV menggunakan UTF-8 dengan BOM dan pemisah koma. Rerun memperbarui enam file hasil tersebut.

Tahap ini tidak mengubah probabilitas, koefisien, intercept, threshold, atau preprocessing. Tidak ada pelatihan kalibrator maupun pembacaan test. Hasilnya merupakan pemeriksaan validation; jika ingin memperbaiki kalibrasi, diperlukan rancangan data fit/evaluasi yang terpisah secara waktu.

Setelah Anda menjalankan script, laporan lokal dapat dibaca langsung untuk dibahas.

## Uji opsional dengan data sintetis

Belum dijalankan oleh asisten. Dari root:

```text
python -m unittest discover -s classification/modelling/tests -p test_logistic_regression_calibration.py
```

Pengujian memeriksa metrik, batas bin, skor sama, bin kosong, ekspor artefak, dan kesesuaian sumber dengan fixture sintetis. Tidak membaca dataset proyek atau test split.

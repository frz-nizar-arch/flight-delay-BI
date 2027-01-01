# Evaluasi test Logistic Regression - E1

Script dan pengujiannya disiapkan untuk dijalankan oleh pengguna; belum dijalankan oleh asisten.

Evaluasi memakai model LR hasil train 2019-2021, kemudian menerapkan threshold yang sudah dipilih pada validation 2022. Test proyek adalah Januari-Agustus 2023. Model tidak dilatih ulang pada gabungan train+validation dan threshold tidak dipilih ulang dari test.

## Menjalankan

Dari root proyek, pada PowerShell Windows atau terminal Linux:

```text
python classification/modelling/logistic-regression-test.py
```

Jika terminal sudah berada di `classification/modelling`:

```text
python logistic-regression-test.py
```

Dependensi menggunakan `classification/modelling/requirements.txt` yang sama. Jika belum terpasang, dari root:

```text
python -m pip install -r classification/modelling/requirements.txt
```

## Input yang sudah tersedia

| Input | Lokasi dari root |
| --- | --- |
| Model LR tersimpan | `classification/modelling/output/#2-LR-train/logistic-regression-model.joblib` |
| Metadata training | `classification/modelling/output/#2-LR-train/logistic-regression-results.json` |
| Arsip prediksi validation | `classification/modelling/output/#2-LR-train/logistic-regression-validation-predictions.npz` |
| Threshold tetap | `classification/modelling/output/#3-LR-threshold/selected-threshold.json` |
| Kontrak fitur | `classification/outputs/feature_contract.json` |
| Verifikasi validation | `classification/datasets/model-ready/X_validation.npz` dan `y_validation.npy` |
| Evaluasi test | `classification/datasets/model-ready/X_test.npz` dan `y_test.npy` |

Script mengambil fungsi dari `logistic-regression-train.py` dan `logistic-regression-threshold.py`, tanpa menjalankan blok training atau tuning-nya. Pertahankan kedua script tersebut di folder yang sama.

Threshold diambil dengan presisi penuh dari policy JSON, bukan angka pembulatan pada grafik. Pada hasil validation proyek saat dokumen ditulis, nilainya `0.16221063848697995`.

## Pemeriksaan sebelum evaluasi

1. Metadata training dan arsip probabilitas validation harus sesuai dengan hash sumber pada policy threshold.
2. Kontrak fitur dan X/y validation harus sesuai dengan identitas yang dicatat saat training. Path pada metadata boleh berasal dari perangkat lain; pembandingan memakai isi file melalui hash.
3. Model harus LR biner dengan kelas `[0,1]`, dimensi fitur, parameter, serta intercept yang cocok.
4. Model tersimpan harus mereproduksi probabilitas validation, dengan toleransi numerik rtol=1e-7 dan atol=1e-10. Langkah ini hanya pemeriksaan identitas, tidak memilih threshold lagi.
5. Baru setelah pemeriksaan lulus, script menghitung prediksi test. X/y test harus sejajar, finite, dan memiliki kedua kelas untuk ROC-AUC.

Probabilitas dihitung langsung dari koefisien dan intercept tersimpan dengan rumus LR biner `sigmoid(X @ koefisien + intercept)`. Rumus tersebut tidak mempelajari bobot baru dan harus mereproduksi arsip probabilitas validation sebelum digunakan pada test. Pemeriksaan parameter memakai atribut yang dicatat saat training, tanpa bergantung pada parameter tambahan versi library lain.

Jika artefak training, metadata, atau kontrak berbeda, proses berhenti sebelum menulis hasil. Jangan menjalankan ulang preprocessing/training hanya untuk melewati pemeriksaan, karena perubahan tersebut dapat memutus hubungan dengan threshold yang sudah dipilih.

Versi library saat memuat model dicatat bersama warning dan selisih probabilitas validation. Jika pemuatan/verifikasi tidak kompatibel, gunakan lingkungan yang sesuai artefak training; script tidak otomatis melakukan retraining.

## Metode yang dibandingkan

| Metode | Aturan |
| --- | --- |
| Majority Baseline | Selalu memprediksi kelas mayoritas train, yang diambil dari metadata training. |
| LR threshold 0,5 | Probabilitas kelas 1 >=0,5 menjadi prediksi 1. |
| LR threshold validation | Probabilitas kelas 1 >=threshold pada policy menjadi prediksi 1. |

Accuracy, precision, recall, F1, confusion matrix, dan jumlah peringatan dihitung untuk ketiganya. ROC-AUC, AP, dan PR-AUC dihitung untuk skor LR yang sama, sehingga identik pada kedua threshold. Brier score dan log loss juga disimpan sebagai ukuran kualitas probabilitas. Tidak ada pemasangan kalibrator.

## Keluaran setelah Anda menjalankan script

Folder `classification/modelling/output/#5-LR-test/`:

| File | Isi |
| --- | --- |
| `test-report.md` | Laporan hasil akhir dan perbandingan validation-test. |
| `test-results.json` | Metrik, policy tetap, versi, identitas input, dan pemeriksaan model. |
| `test-metrics.csv` | Metrik tiga metode pada test. |
| `validation-test-comparison.csv` | Perbandingan konfigurasi yang sama pada kedua periode. |
| `test-confusion-matrices.csv` | Jumlah TN/FP/FN/TP dalam bentuk tabel. |
| `test-confusion-matrices.png` | Confusion matrix ketiga metode. |
| `test-curves.png` | Kurva ROC dan precision-recall LR pada test. |
| `test-predictions.npz` | Semua probabilitas dan prediksi test dalam format NumPy. |
| `test-predictions.csv` | Data yang sama untuk dilihat di spreadsheet. |

`dataset_row` pada ekspor dimulai dari 1 dan sejajar dengan baris prepared test serta X/y test. Label 0 berarti delay kurang dari 15 menit; label 1 berarti minimal 15 menit. CSV menggunakan UTF-8 dengan BOM dan pemisah koma.

Rerun memperbarui sembilan file hasil. Sumber model, dataset, metadata, dan policy tidak diubah. Setelah hasil test dibaca, tahap berikutnya adalah interpretasi fitur dan laporan perbandingan; hindari tuning berdasarkan test lalu menyatakan hasil pada test yang sama sebagai evaluasi independen baru.

## Uji opsional dengan fixture sintetis

Belum dijalankan oleh asisten. Dari root:

```text
python -m unittest discover -s classification/modelling/tests -p test_logistic_regression_test.py
```

Fixture membuat model kecil sendiri di direktori sementara. Pengujian memeriksa prediksi, konsistensi model, policy, metrik, artefak, dan memastikan fungsi evaluasi tidak memanggil `fit()`. Dataset penerbangan proyek tidak dipakai.

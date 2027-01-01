# Analisis threshold Logistic Regression (E1)

Script: `logistic-regression-threshold.py`. Script ini belum dijalankan oleh asisten; hasil analisis belum dibuat.

Tujuan: mencari batas probabilitas yang memberikan F1 kelas terlambat tertinggi pada validation 2022. Contoh: threshold 0,20 berarti probabilitas >=20% diprediksi sebagai `DELAYED_15=1`. Ambang label aktual tetap departure delay >=15 menit.

## Menjalankan

Dari root proyek, gunakan perintah yang sama pada PowerShell Windows maupun terminal Linux:

```text
python classification/modelling/logistic-regression-threshold.py
```

Jika terminal sudah berada di `classification/modelling`:

```text
python logistic-regression-threshold.py
```

Jika dependensi modelling belum tersedia, dari root jalankan:

```text
python -m pip install -r classification/modelling/requirements.txt
```

Input yang harus sudah tersedia:

```text
classification/modelling/output/#2-LR-train/
  logistic-regression-validation-predictions.npz
  logistic-regression-results.json
```

Lokasi input dihitung dari lokasi script, sehingga tidak tergantung direktori terminal. Tidak perlu menjalankan training ulang. NPZ berisi `dataset_row`, `y_true`, `y_pred`, dan `probability_class_1`. Script memeriksa bahwa prediksi threshold 0,5, confusion matrix, jumlah baris, dan status training cocok dengan metadata sumber.

## Aturan eksperimen

1. Gunakan seluruh skor probabilitas unik pada validation sebagai kandidat threshold. Baris dengan skor sama selalu mendapat keputusan yang sama.
2. Pilih F1 kelas 1 tertinggi. Jika F1 seri, pilih threshold tertinggi untuk mengurangi jumlah peringatan.
3. Sajikan tabel threshold 0,00 sampai 1,00, langkah 0,01, ditambah threshold terpilih. Threshold 0,10; 0,15; 0,20; 0,25; 0,30; 0,40; 0,50 juga diringkas dalam laporan.
4. Bandingkan dengan LR threshold 0,5 dan Majority Baseline yang kelasnya ditentukan dari jumlah label train pada metadata.
5. Hitung accuracy, precision, recall, F1, TN, FP, FN, TP, jumlah peringatan, serta proporsi peringatan. ROC-AUC, AP, dan PR-AUC dihitung dari probabilitas yang sama; metrik pemeringkatan ini tidak meningkat hanya dengan mengubah threshold.

F1 adalah kriteria awal penelitian, bukan keputusan berdasarkan biaya operasional. Precision tanpa prediksi positif ditampilkan sebagai 0 dengan `precision_defined=false`. Hasil terbaik pada validation adalah hasil pemilihan threshold, belum evaluasi akhir pada data baru. Test tidak dibaca; evaluasi test dilakukan pada tahap berikutnya setelah model dan threshold dikunci.

## Keluaran setelah Anda menjalankan script

Folder `classification/modelling/output/#3-LR-threshold/`:

| File | Isi |
| --- | --- |
| `threshold-report.md` | Ringkasan metode, perbandingan, dan interpretasi hasil. |
| `threshold-metrics.csv` | Tabel metrik dan jumlah kesalahan; dapat diimpor ke spreadsheet. |
| `threshold-curves.png` | Grafik metrik dan beban peringatan terhadap threshold. |
| `threshold-results.json` | Hasil, konfigurasi, versi library, dan hash input. |
| `selected-threshold.json` | Threshold presisi penuh dan aturan keputusan untuk evaluasi berikutnya. |

Rerun memperbarui kelima file hasil tersebut. Model, probabilitas training yang tersimpan, dan dataset sumber tidak diubah. Hash input dalam JSON membantu memastikan hasil berasal dari pasangan file training yang sama.

Kirim isi `threshold-report.md` ke chat setelah selesai. Gunakan threshold presisi penuh pada JSON saat evaluasi berikutnya; angka pada grafik dibulatkan untuk tampilan.

## Uji opsional dengan data sintetis

Test script juga disiapkan, tetapi belum dijalankan oleh asisten. Dari root:

```text
python -m unittest discover -s classification/modelling/tests -p test_logistic_regression_threshold.py
```

Pengujian ini menggunakan fixture kecil dalam folder sementara, memeriksa pemilihan threshold, skor seri, batas >=, input invalid, dan kecocokan artefak hasil tanpa membaca dataset proyek atau test split.

# Laporan Eksperimen E1 — Klasifikasi Keterlambatan Keberangkatan

Diperbarui: 1 Januari 2027. Laporan ini menggabungkan Majority Baseline, training awal Logistic Regression (LR), pemilihan threshold pada validation, pemeriksaan kalibrasi, evaluasi akhir test, dan interpretasi fitur. Angka berasal dari artefak hasil eksperimen yang sudah dijalankan; pembaruan dokumen tidak menjalankan training atau evaluasi ulang.

## Ringkasan eksperimen

Tujuan eksperimen adalah memprediksi apakah penerbangan **non-cancelled** mengalami departure delay minimal 15 menit. Target `DELAYED_15=1` jika `DEP_DELAY>=15`; label 0 berarti kurang dari 15 menit, termasuk tepat waktu dan lebih awal. Threshold probabilitas berbeda dari ambang waktu pembentukan label.

Dataset raw memiliki 3.000.000 baris dan 32 kolom. Setelah filter E1, 79.140 penerbangan cancelled dikeluarkan dari eksperimen delay dan tersisa 2.920.860 baris; seluruh baris tetap tersimpan pada raw. Pembagian berdasarkan `FL_DATE`, bukan acak: train 2019–2021 sebanyak 1.795.773 baris, validation 2022 sebanyak 669.412, dan test Januari–Agustus 2023 sebanyak 455.675. Encoder, imputasi, dan standardisasi dipelajari hanya dari train.

Cleaning dan FE menghasilkan CSV prepared dengan 24 kolom. Matriks X model-ready memiliki 790 fitur: 18 one-hot maskapai, 379 one-hot bandara asal, 379 one-hot tujuan, 2 fitur numerik, 8 sin/cos, dan 4 indikator missing. Label y disimpan terpisah. LR mempelajari 790 koefisien dan 1 intercept; MB hanya memakai label train untuk menentukan kelas mayoritas.

Pada validation, threshold dengan F1 kelas terlambat tertinggi adalah **0,16221063848697995**. Threshold ini dikunci sebelum evaluasi test dan diterapkan pada model terlatih yang sama. Pada test, precision mencapai **32,2499%**, recall **64,4138%**, F1 **0,429807**, dan accuracy **61,0101%**. Model mendeteksi **66.962 dari 103.956** keterlambatan, disertai **140.673 peringatan keliru**. Temuan menunjukkan manfaat deteksi dibanding MB dan LR threshold 0,5, dengan keterbatasan precision dan kalibrasi probabilitas.

Rincian evolusi dataset tersedia di [dataset-evolution](../dataset-evolution/README.md); penjelasan threshold, koefisien, dan intercept tersedia pada [catatan belajar](../LEARNING-NOTES.MD). Bagian 1–2 mendokumentasikan baseline dan training awal; bagian 3–8 merangkum hasil lanjutan dan kesimpulan.

## 1. Majority Baseline

Laporan ini mendokumentasikan tahap pertama pemodelan: baseline kelas mayoritas. Angka evaluasi berasal dari [hasil majority baseline](modelling/output/%231-majority-baseline/majority-baseline-results.json) yang dijalankan pada 7 November 2026. Cuplikan dataset diambil dari hasil preprocessing yang sama dan diverifikasi terhadap label input baseline.

### 1.1 Mengapa proyek ini menggunakan majority baseline?

Penelitian bertujuan mendeteksi penerbangan yang terlambat berangkat minimal 15 menit. Pada data train, sebagian besar penerbangan berada pada kelas 0, yaitu departure delay kurang dari 15 menit. Model yang selalu memilih kelas 0 dapat memperoleh accuracy tinggi tanpa mendeteksi keterlambatan.

Majority baseline memberikan acuan untuk menilai manfaat model berikutnya. Baseline ini menjawab: **berapa hasil evaluasi jika setiap penerbangan diprediksi sebagai kelas yang paling sering muncul pada train?** Dengan acuan tersebut, peningkatan model dapat dinilai melalui keterlambatan yang berhasil dideteksi, peringatan keliru, dan ketepatan prediksi.

Baseline juga memeriksa alur label dan evaluasi sebelum melatih model berbasis fitur. Hasilnya menjadi pembanding untuk Logistic Regression dan model lain pada validation yang sama.

### 1.2 Dataset yang digunakan

Label berasal dari dataset penerbangan yang telah melalui [preprocessing dan feature engineering](outputs/e1-data-preparation-report.md). Populasi yang digunakan adalah penerbangan dengan `CANCELLED == 0` dan nilai `DEP_DELAY` yang valid. Penerbangan diverted tetap masuk jika memenuhi kedua syarat tersebut.

| Label | Definisi |
| --- | --- |
| 0 | `DEP_DELAY < 15` menit, termasuk keberangkatan lebih awal dan tepat waktu. |
| 1 | `DEP_DELAY >= 15` menit; kelas positif yang ingin dideteksi. |

Baseline membaca dua array label berikut. Path dihitung dari folder `classification`:

| Berkas | Periode | Jumlah baris | Penggunaan |
| --- | --- | --- | --- |
| `datasets/model-ready/y_train.npy` | 2019–2021 | 1.795.773 | Menentukan kelas mayoritas. |
| `datasets/model-ready/y_validation.npy` | 2022 | 669.412 | Membandingkan label aktual dengan prediksi konstan. |

Setiap array berisi satu label 0/1 per penerbangan, dengan urutan yang sejajar dengan CSV prepared pada subset yang sama. Matriks fitur `X_train` dan `X_validation` tidak diperlukan karena keputusan baseline tidak bergantung pada maskapai, bandara, waktu, jarak, atau fitur lainnya. Label dan fitur test tidak digunakan pada tahap ini.

### 1.3 Head dan tail dataset input

Berikut adalah 5 label pertama dan 5 label terakhir dari train serta validation. **Kolom label aktual adalah input baseline.** Tanggal dan nomor record sumber ditambahkan dari metadata hasil preprocessing untuk memudahkan penelusuran; keduanya tidak digunakan untuk menentukan prediksi.

`Posisi pada subset` dihitung mulai 1 dan mengikuti urutan array `.npy`. `Nomor record sumber` adalah `SOURCE_ROW_NUMBER`, yaitu urutan record data pada CSV raw tanpa menghitung header. Baris telah diurutkan dalam preprocessing sehingga nomor record sumber tidak harus berurutan.

Nilai label pada tabel telah dicocokkan langsung dengan `y_train.npy` dan `y_validation.npy`. Kolom prediksi validation diturunkan dari aturan baseline, yaitu selalu memprediksi kelas mayoritas train.

#### Train — menentukan kelas mayoritas

**Head: 5 baris pertama**

| Posisi pada subset | Nomor record sumber | Tanggal | Label aktual `DELAYED_15` |
| --- | --- | --- | --- |
| 1 | 2052433 | 2019-01-01 | 0 |
| 2 | 1869934 | 2019-01-01 | 0 |
| 3 | 945942 | 2019-01-01 | 0 |
| 4 | 2113750 | 2019-01-01 | 0 |
| 5 | 181563 | 2019-01-01 | 0 |

**Tail: 5 baris terakhir**

| Posisi pada subset | Nomor record sumber | Tanggal | Label aktual `DELAYED_15` |
| --- | --- | --- | --- |
| 1795769 | 87103 | 2021-12-31 | 1 |
| 1795770 | 1717827 | 2021-12-31 | 0 |
| 1795771 | 686799 | 2021-12-31 | 0 |
| 1795772 | 35853 | 2021-12-31 | 1 |
| 1795773 | 1081407 | 2021-12-31 | 1 |

#### Validation — mengevaluasi prediksi

**Head: 5 baris pertama**

| Posisi pada subset | Nomor record sumber | Tanggal | Label aktual `DELAYED_15` | Prediksi baseline |
| --- | --- | --- | --- | --- |
| 1 | 909625 | 2022-01-01 | 0 | 0 |
| 2 | 1930992 | 2022-01-01 | 0 | 0 |
| 3 | 1096188 | 2022-01-01 | 1 | 0 |
| 4 | 1324334 | 2022-01-01 | 1 | 0 |
| 5 | 2077976 | 2022-01-01 | 1 | 0 |

**Tail: 5 baris terakhir**

| Posisi pada subset | Nomor record sumber | Tanggal | Label aktual `DELAYED_15` | Prediksi baseline |
| --- | --- | --- | --- | --- |
| 669408 | 2890217 | 2022-12-31 | 0 | 0 |
| 669409 | 197329 | 2022-12-31 | 0 | 0 |
| 669410 | 630497 | 2022-12-31 | 1 | 0 |
| 669411 | 86760 | 2022-12-31 | 1 | 0 |
| 669412 | 219514 | 2022-12-31 | 1 | 0 |

Head dan tail hanya memperlihatkan batas awal/akhir dataset. Distribusi kelas dihitung dari seluruh label, sehingga tidak dapat disimpulkan dari cuplikan kecil ini saja.

### 1.4 Distribusi kelas dan aturan prediksi

| Subset | Label 0 | Label 1 | Total | Proporsi kelas 1 |
| --- | --- | --- | --- | --- |
| train | 1.511.379 | 284.394 | 1.795.773 | 15,8369% |
| validation | 526.729 | 142.683 | 669.412 | 21,3147% |

![Distribusi kelas pada train dan validation](modelling/output/%231-majority-baseline/majority-baseline-class-distribution.png)

**Gambar 1.** Persentase kedua kelas pada masing-masing subset; `n` menunjukkan jumlah penerbangan. Panjang setiap batang dinormalisasi menjadi 100% agar komposisi train dan validation dapat dibandingkan meskipun jumlah penerbangannya berbeda.

Pada train, kelas 0 berjumlah **1.511.379 penerbangan (84,1631%)**, sehingga kelas mayoritas yang dipilih adalah **0**. Aturan prediksinya: **setiap penerbangan pada validation diprediksi memiliki departure delay kurang dari 15 menit**.

Kelas mayoritas ditentukan hanya dari train. Jika jumlah kedua kelas sama, skrip memilih kelas 0 sebagai aturan tetap. Tidak ada optimasi koefisien, tuning threshold, class weighting, atau resampling dalam baseline ini.

Proporsi keterlambatan meningkat dari **15,8369%** pada train menjadi **21,3147%** pada validation. Perubahan distribusi ini perlu diperhatikan saat menilai generalisasi model ke periode berikutnya.

### 1.5 Hasil evaluasi pada validation

| Metrik | Hasil | Interpretasi |
| --- | --- | --- |
| Accuracy | 78,6853% | Proporsi seluruh prediksi yang benar. |
| Precision kelas 1 | Tidak terdefinisi; disajikan sebagai 0 dalam keluaran skrip | Tidak ada prediksi kelas 1, sehingga penyebut precision bernilai nol. |
| Recall kelas 1 | 0% | Tidak ada penerbangan terlambat yang terdeteksi. |
| F1 kelas 1 | 0 | Tidak ada true positive; nilai F1 pada data ini terdefinisi sebagai nol. |

ROC-AUC dan PR-AUC tidak dievaluasi pada keluaran baseline ini, yang hanya memprediksi satu kelas tetap dan tidak memberikan skor untuk membedakan risiko antar-penerbangan. Baseline ini tetap berguna sebagai acuan confusion matrix dan metrik keputusan kelas.

### 1.6 Confusion matrix dan grafik hasil

Baris menunjukkan label aktual, sedangkan kolom menunjukkan prediksi baseline.

| Aktual / Prediksi | 0: delay <15 menit | 1: delay >=15 menit |
| --- | --- | --- |
| 0: delay <15 menit | 526.729 — TN | 0 — FP |
| 1: delay >=15 menit | 142.683 — FN | 0 — TP |

![Confusion matrix majority baseline pada validation](modelling/output/%231-majority-baseline/majority-baseline-confusion-matrix.png)

**Gambar 2.** Seluruh prediksi berada pada kolom kelas 0. Nilai besar pada sel TN menjelaskan accuracy yang tinggi, sedangkan sel FN menunjukkan keterlambatan yang tidak terdeteksi.

- **True negative (TN): 526.729** penerbangan kelas 0 dikenali dengan benar.
- **False positive (FP): 0** peringatan keterlambatan yang keliru.
- **False negative (FN): 142.683** penerbangan terlambat diprediksi sebagai kelas 0.
- **True positive (TP): 0** penerbangan terlambat berhasil dideteksi.

Perhitungan metrik utama:

```text
Accuracy  = (TN + TP) / seluruh validation
          = (526.729 + 0) / 669.412
          = 78,6853%

Recall    = TP / (TP + FN) = 0 / 142.683 = 0
Precision = TP / (TP + FP) = 0 / 0 → tidak terdefinisi
F1        = 2TP / (2TP + FP + FN) = 0 / 142.683 = 0
```

### 1.7 Makna hasil untuk tahap pemodelan berikutnya

Baseline memperoleh accuracy **78,6853%**, tetapi melewatkan seluruh **142.683** penerbangan terlambat pada validation. Ketiadaan false positive terjadi karena baseline tidak pernah mengeluarkan peringatan keterlambatan.

Untuk tujuan deteksi keterlambatan, hasil ini belum menyediakan informasi yang membedakan risiko antar-penerbangan. Model berikutnya perlu dinilai dari jumlah keterlambatan yang terdeteksi beserta jumlah peringatan keliru yang ditimbulkan. Kenaikan accuracy saja tidak cukup untuk menyatakan perbaikan operasional; recall yang lebih tinggi juga harus dibaca bersama precision dan beban peringatan.

Baseline ini dipertahankan sebagai acuan pada validation. Evaluasi test dilakukan setelah pilihan model, parameter, dan aturan keputusan ditetapkan.

## 2. Training Logistic Regression

### 2.1 Mengapa menggunakan Logistic Regression?

Setelah majority baseline menetapkan acuan prediksi konstan, Logistic Regression digunakan untuk mempelajari hubungan antara karakteristik penerbangan dan label keterlambatan. Model menghasilkan probabilitas kelas terlambat sehingga penerbangan dapat diurutkan menurut skor risikonya.

Logistic Regression menjadi baseline berbasis fitur dalam penelitian ini. Bentuk modelnya linear pada log-odds dari fitur yang sudah ditransformasi. Hasil awal ini membantu menilai informasi yang dapat ditangkap oleh maskapai, bandara, kalender, jadwal, durasi, dan jarak sebelum beralih ke model dengan hubungan yang lebih kompleks.

### 2.2 Dataset yang digunakan

Training memakai matriks fitur dan label yang sudah dihasilkan oleh preprocessing. Encoder, median imputer, dan scaler sebelumnya dipelajari hanya dari train. Pada tahap pemodelan ini tidak dilakukan fit ulang preprocessing.

| Berkas relatif terhadap classification | Ukuran | Periode | Peran |
| --- | --- | --- | --- |
| `datasets/model-ready/X_train.npz` | 1.795.773 baris × 790 fitur | 2019–2021 | Masukan untuk mempelajari koefisien model. |
| `datasets/model-ready/y_train.npy` | 1.795.773 label | 2019–2021 | Jawaban aktual bagi setiap baris train. |
| `datasets/model-ready/X_validation.npz` | 669.412 baris × 790 fitur | 2022 | Masukan untuk menghasilkan prediksi evaluasi. |
| `datasets/model-ready/y_validation.npy` | 669.412 label | 2022 | Pembanding bagi prediksi model. |

Label 0/1 dan populasi non-cancelled mengikuti definisi pada bagian majority baseline. File `.npz` menyimpan matriks sparse, sedangkan `.npy` menyimpan array label. Baris X dan y mengikuti urutan yang sama pada setiap subset; file test tidak digunakan.

Sebanyak **790 fitur akhir** terdiri dari 776 kolom one-hot untuk maskapai dan bandara, 2 fitur kontinu yang distandardisasi, 8 fitur sin/cos, dan 4 indikator missing. Daftar serta urutan lengkapnya tersedia pada [feature_names.csv](outputs/feature_names.csv). Nomor record, tanggal mentah, `DEP_DELAY`, dan `CANCELLED` bukan masukan model.

### 2.3 Head dan tail dataset input Logistic Regression

Cuplikan berikut berasal dari 5 baris pertama dan 5 baris terakhir matriks X masing-masing subset, dipasangkan dengan label y. Nilai menunjukkan hasil akhir preprocessing yang benar-benar digunakan model. Tanggal ditambahkan sebagai metadata pembaca dan tidak menjadi fitur.

Untuk menjaga keterbacaan, kolom one-hot ditampilkan sebagai nama-nama kolom yang bernilai 1; seluruh kolom one-hot lainnya pada baris tersebut bernilai 0. Prefix teknis nama fitur disingkat. Durasi dan jarak ditampilkan dalam satuan standardisasi `z = (nilai setelah imputasi − mean train) / skala train`, sehingga nilainya dapat negatif dan tidak lagi bersatuan menit atau mil.

Posisi baris dihitung mulai 1 dalam subset masing-masing. Nilai z dibulatkan menjadi 6 angka desimal dan sin/cos menjadi 4 angka desimal hanya untuk tampilan. Cuplikan lengkap dengan seluruh kolom tersedia dalam [train_head_tail.csv](outputs/train_head_tail.csv) dan [validation_head_tail.csv](outputs/validation_head_tail.csv).

#### Train — masukan untuk mempelajari koefisien

**Head: 5 baris pertama**

Identitas baris, label, encoding kategori, dan fitur yang telah distandardisasi:

| Posisi | Tanggal | Label | One-hot aktif (=1) | Durasi terjadwal (z) | Jarak (z) |
| --- | --- | --- | --- | --- | --- |
| 1 | 2019-01-01 | 0 | AIRLINE_CODE_UA; ORIGIN_SFO; DEST_ORD | 1,474579 | 1,791000 |
| 2 | 2019-01-01 | 0 | AIRLINE_CODE_AA; ORIGIN_LAX; DEST_CLT | 1,869174 | 2,269814 |
| 3 | 2019-01-01 | 0 | AIRLINE_CODE_AA; ORIGIN_PHX; DEST_DCA | 1,390023 | 2,019252 |
| 4 | 2019-01-01 | 0 | AIRLINE_CODE_NK; ORIGIN_IAG; DEST_FLL | 0,600832 | 0,641160 |
| 5 | 2019-01-01 | 0 | AIRLINE_CODE_B6; ORIGIN_BQN; DEST_MCO | 0,459906 | 0,560499 |

Fitur siklik untuk baris yang sama; setiap sel berisi pasangan `(sin; cos)`:

| Posisi | Bulan | Hari dalam minggu | Waktu keberangkatan | Waktu kedatangan |
| --- | --- | --- | --- | --- |
| 1 | (0,0000; 1,0000) | (0,7818; 0,6235) | (0,0828; 0,9966) | (0,9941; -0,1089) |
| 2 | (0,0000; 1,0000) | (0,7818; 0,6235) | (0,1736; 0,9848) | (0,8339; -0,5519) |
| 3 | (0,0000; 1,0000) | (0,7818; 0,6235) | (0,3214; 0,9469) | (0,9469; -0,3214) |
| 4 | (0,0000; 1,0000) | (0,7818; 0,6235) | (0,6361; 0,7716) | (0,9969; 0,0785) |
| 5 | (0,0000; 1,0000) | (0,7818; 0,6235) | (0,6394; 0,7688) | (0,9288; 0,3706) |

**Tail: 5 baris terakhir**

Identitas baris, label, encoding kategori, dan fitur yang telah distandardisasi:

| Posisi | Tanggal | Label | One-hot aktif (=1) | Durasi terjadwal (z) | Jarak (z) |
| --- | --- | --- | --- | --- | --- |
| 1795769 | 2021-12-31 | 1 | AIRLINE_CODE_UA; ORIGIN_ANC; DEST_DEN | 2,334232 | 2,750345 |
| 1795770 | 2021-12-31 | 0 | AIRLINE_CODE_AA; ORIGIN_LAX; DEST_CLT | 1,897359 | 2,269814 |
| 1795771 | 2021-12-31 | 0 | AIRLINE_CODE_UA; ORIGIN_SEA; DEST_ORD | 1,291374 | 1,576478 |
| 1795772 | 2021-12-31 | 1 | AIRLINE_CODE_NK; ORIGIN_LAS; DEST_CLE | 1,333652 | 1,753244 |
| 1795773 | 2021-12-31 | 1 | AIRLINE_CODE_UA; ORIGIN_LAX; DEST_IAH | 0,713574 | 0,989544 |

Fitur siklik untuk baris yang sama; setiap sel berisi pasangan `(sin; cos)`:

| Posisi | Bulan | Hari dalam minggu | Waktu keberangkatan | Waktu kedatangan |
| --- | --- | --- | --- | --- |
| 1795769 | (-0,5000; 0,8660) | (-0,4339; -0,9010) | (-0,0436; 0,9990) | (0,9692; -0,2462) |
| 1795770 | (-0,5000; 0,8660) | (-0,4339; -0,9010) | (-0,0393; 0,9992) | (0,9288; -0,3706) |
| 1795771 | (-0,5000; 0,8660) | (-0,4339; -0,9010) | (-0,0218; 0,9998) | (0,9986; 0,0523) |
| 1795772 | (-0,5000; 0,8660) | (-0,4339; -0,9010) | (-0,0044; 1,0000) | (0,9713; -0,2377) |
| 1795773 | (-0,5000; 0,8660) | (-0,4339; -0,9010) | (-0,0044; 1,0000) | (0,9772; 0,2122) |

#### Validation — masukan untuk mengukur generalisasi

**Head: 5 baris pertama**

Identitas baris, label, encoding kategori, dan fitur yang telah distandardisasi:

| Posisi | Tanggal | Label | One-hot aktif (=1) | Durasi terjadwal (z) | Jarak (z) |
| --- | --- | --- | --- | --- | --- |
| 1 | 2022-01-01 | 0 | AIRLINE_CODE_F9; ORIGIN_LAS; DEST_CLE | 1,390023 | 1,753244 |
| 2 | 2022-01-01 | 0 | AIRLINE_CODE_AA; ORIGIN_LAX; DEST_PHL | 2,094656 | 2,745196 |
| 3 | 2022-01-01 | 1 | AIRLINE_CODE_F9; ORIGIN_DEN; DEST_MCO | 1,065891 | 1,276146 |
| 4 | 2022-01-01 | 1 | AIRLINE_CODE_DL; ORIGIN_FAI; DEST_SEA | 1,122262 | 1,253836 |
| 5 | 2022-01-01 | 1 | AIRLINE_CODE_AS; ORIGIN_FAI; DEST_SEA | 1,009520 | 1,253836 |

Fitur siklik untuk baris yang sama; setiap sel berisi pasangan `(sin; cos)`:

| Posisi | Bulan | Hari dalam minggu | Waktu keberangkatan | Waktu kedatangan |
| --- | --- | --- | --- | --- |
| 1 | (0,0000; 1,0000) | (-0,9749; -0,2225) | (0,0218; 0,9998) | (0,9600; -0,2798) |
| 2 | (0,0000; 1,0000) | (-0,9749; -0,2225) | (0,1305; 0,9914) | (0,8192; -0,5736) |
| 3 | (0,0000; 1,0000) | (-0,9749; -0,2225) | (0,2292; 0,9734) | (0,9914; -0,1305) |
| 4 | (0,0000; 1,0000) | (-0,9749; -0,2225) | (0,3624; 0,9320) | (0,9997; -0,0262) |
| 5 | (0,0000; 1,0000) | (-0,9749; -0,2225) | (0,3706; 0,9288) | (1,0000; 0,0000) |

**Tail: 5 baris terakhir**

Identitas baris, label, encoding kategori, dan fitur yang telah distandardisasi:

| Posisi | Tanggal | Label | One-hot aktif (=1) | Durasi terjadwal (z) | Jarak (z) |
| --- | --- | --- | --- | --- | --- |
| 669408 | 2022-12-31 | 0 | AIRLINE_CODE_UA; ORIGIN_SFO; DEST_SAT | 0,967242 | 1,166311 |
| 669409 | 2022-12-31 | 0 | AIRLINE_CODE_AA; ORIGIN_LAX; DEST_MIA | 2,193305 | 2,642226 |
| 669410 | 2022-12-31 | 1 | AIRLINE_CODE_B6; ORIGIN_PHX; DEST_FLL | 1,333652 | 2,007239 |
| 669411 | 2022-12-31 | 1 | AIRLINE_CODE_UA; ORIGIN_SFO; DEST_MCI | 0,924964 | 1,195486 |
| 669412 | 2022-12-31 | 1 | AIRLINE_CODE_UA; ORIGIN_SFO; DEST_AUS | 0,953149 | 1,204067 |

Fitur siklik untuk baris yang sama; setiap sel berisi pasangan `(sin; cos)`:

| Posisi | Bulan | Hari dalam minggu | Waktu keberangkatan | Waktu kedatangan |
| --- | --- | --- | --- | --- |
| 669408 | (-0,5000; 0,8660) | (-0,9749; -0,2225) | (-0,0654; 0,9979) | (0,9808; 0,1951) |
| 669409 | (-0,5000; 0,8660) | (-0,9749; -0,2225) | (-0,0305; 0,9995) | (0,8870; -0,4617) |
| 669410 | (-0,5000; 0,8660) | (-0,9749; -0,2225) | (-0,0262; 0,9997) | (0,9990; 0,0436) |
| 669411 | (-0,5000; 0,8660) | (-0,9749; -0,2225) | (-0,0218; 0,9998) | (0,9863; 0,1650) |
| 669412 | (-0,5000; 0,8660) | (-0,9749; -0,2225) | (-0,0044; 1,0000) | (0,9903; 0,1392) |

Keempat indikator missing (`SCHEDULED_DEP_MINUTES_MISSING`, `SCHEDULED_ARR_MINUTES_MISSING`, `CRS_ELAPSED_TIME_MISSING`, dan `DISTANCE_MISSING`) bernilai **0 pada seluruh baris cuplikan di atas**. Hal tersebut tidak boleh digeneralisasi hanya dari head/tail; distribusi missing keseluruhan tercatat pada laporan preprocessing.

### 2.4 Konfigurasi dan pelaksanaan training

| Pengaturan | Nilai | Alasan pada percobaan awal |
| --- | --- | --- |
| Solver | `lbfgs` | Mengoptimalkan koefisien Logistic Regression. |
| Regularisasi | L2; `C = 1.0` | Membatasi besarnya koefisien dengan pengaturan awal yang tetap. |
| Bobot kelas | `class_weight = None` | Mencatat performa awal sebelum percobaan pembobotan kelas. |
| Batas iterasi | 1.000 | Memberi ruang bagi solver untuk mencapai kriteria berhenti. |
| Toleransi | `tol = 0.0001` | Kriteria numerik konvergensi. |
| Random state | 42 | Dicatat untuk reproduksibilitas; solver lbfgs tidak mengandalkan pengacakan ini. |
| Threshold keputusan | 0,5 | Acuan pertama: probabilitas kelas 1 ≥0,5 menghasilkan prediksi 1. |

Tidak ada tuning hyperparameter, perubahan fitur, atau resampling pada percobaan ini. Parameter model dipelajari dari train, kemudian probabilitas dan metrik dihitung pada validation.

Training selesai dalam **7,722 detik**, dengan **76 iterasi**. Solver mencapai konvergensi dan tidak mencatat warning. Konvergensi berarti proses optimasi memenuhi kriteria berhenti, bukan jaminan bahwa model sudah memenuhi tujuan deteksi keterlambatan.

### 2.5 Hasil evaluasi dan perbandingan baseline

| Metrik validation | Majority baseline | Logistic Regression |
| --- | --- | --- |
| Accuracy | 78,6853% | 78,6847% |
| Precision kelas terlambat | Tidak terdefinisi; ditampilkan 0 pada keluaran | 46,2963% |
| Recall kelas terlambat | 0% | 0,0175% |
| F1 kelas terlambat | 0 | 0,000350 |
| ROC-AUC | Tidak dievaluasi | 0,661688 |
| PR-AUC (trapesium) | Tidak dievaluasi | 0,342042 |
| Average Precision (AP) | Tidak dievaluasi | 0,342054 |

Accuracy, precision, dan recall pada tabel dinyatakan sebagai persen. F1, ROC-AUC, PR-AUC, dan AP memakai skala 0–1. Precision, recall, dan F1 mengacu pada label 1. Perbandingan menggunakan label validation yang sama.

Accuracy Logistic Regression hampir sama dengan baseline mayoritas. Model memperoleh 25 true positive tambahan, tetapi juga 29 false positive; jumlah prediksi benar menjadi empat lebih sedikit daripada baseline. Perbedaan accuracy yang sangat kecil ini tidak menunjukkan peningkatan kemampuan operasional.

PR-AUC (trapesium) merupakan luas kurva precision–recall dengan interpolasi linear. AP merangkum precision dengan bobot kenaikan recall tanpa interpolasi linear. Keduanya dihitung dari skor probabilitas dan dapat berbeda; keduanya tidak sama dengan accuracy.

### 2.6 Confusion matrix dan grafik evaluasi

| Aktual / Prediksi | 0: delay <15 menit | 1: delay >=15 menit |
| --- | --- | --- |
| 0: delay <15 menit | 526.700 — TN | 29 — FP |
| 1: delay >=15 menit | 142.658 — FN | 25 — TP |

![Confusion matrix Logistic Regression pada validation](modelling/output/%232-LR-train/logistic-regression-confusion-matrix.png)

**Gambar 3.** Confusion matrix pada threshold 0,5. Model hanya mengeluarkan **54 prediksi terlambat**: 25 benar dan 29 keliru. Sebanyak 142.658 penerbangan terlambat lainnya tidak terdeteksi.

![Kurva ROC dan precision-recall Logistic Regression pada validation](modelling/output/%232-LR-train/logistic-regression-curves.png)

**Gambar 4.** Kurva ROC dan precision–recall dari probabilitas validation. ROC-AUC **0,6617** berada di atas acuan pemeringkatan acak 0,5. AP **0,3421** berada di atas proporsi keterlambatan validation **0,2131**, yang menjadi acuan tingkat positif pada kurva PR. Ini menunjukkan adanya informasi untuk membedakan risiko, meskipun pada threshold 0,5 deteksinya masih sangat terbatas.

### 2.7 Mengapa recall pada threshold 0,5 sangat rendah?

Sebagian besar probabilitas yang dihasilkan model berada di bawah 0,5. Ringkasan berikut dihitung dari probabilitas validation yang tersimpan:

| Ringkasan probabilitas kelas terlambat | Nilai |
| --- | --- |
| Median | 14,7103% |
| Persentil ke-95 | 29,4304% |
| Persentil ke-99 | 35,2988% |
| Maksimum | 54,0884% |
| Rata-rata prediksi | 16,0061% |
| Proporsi terlambat aktual | 21,3147% |

Dengan ambang 50%, hanya **54** baris yang menjadi prediksi kelas 1. Recall **0,0175%** berarti hanya 25 dari 142.683 penerbangan terlambat berhasil ditemukan. Precision **46,2963%** tersebut dihitung dari 54 peringatan, sehingga tidak dapat dibaca terpisah dari recall yang rendah.

Rata-rata probabilitas 16,0061% lebih rendah daripada tingkat keterlambatan aktual 21,3147%. Model meremehkan tingkat keterlambatan secara agregat pada validation. Perbedaan rata-rata ini menjadi alasan untuk memeriksa kalibrasi; belum menjelaskan kualitas kalibrasi pada setiap rentang skor atau kelompok penerbangan.

Menurunkan threshold akan mengubah keputusan kelas dan pertukaran antara false negative dan false positive. Perubahan threshold saja tidak memperbaiki kemampuan pemeringkatan ROC-AUC/AP, sehingga keterbatasan model dan fitur tetap perlu dievaluasi.

## 3. Pemilihan threshold pada validation

### 3.1 Metode dan aturan pemilihan

Analisis menggunakan `y_true` dan `probability_class_1` yang sudah tersimpan dari LR pada validation. Tidak ada perubahan koefisien, intercept, fitur, atau fit ulang preprocessing. Aturan keputusan adalah `probability_class_1 >= threshold` menjadi kelas 1.

Kriteria ditetapkan sebelum pencarian: pilih **F1 kelas 1 tertinggi** dari seluruh skor probabilitas unik pada validation; jika seri, pilih threshold tertinggi. Sebanyak **599.622 skor unik** diperiksa dan threshold terpilih adalah **0,16221063848697995**, sekitar 16,22%. Angka presisi penuh disimpan dalam `selected-threshold.json` dan dipakai untuk evaluasi test.

### 3.2 Hasil validation

| Metrik | LR threshold 0,5 | LR threshold terpilih |
| --- | ---: | ---: |
| Accuracy | 78,6847% | 62,0846% |
| Precision kelas 1 | 46,2963% | 30,6358% |
| Recall kelas 1 | 0,0175% | 61,6093% |
| F1 kelas 1 | 0,000350 | 0,409225 |
| TP | 25 | 87.906 |
| FP | 29 | 199.033 |
| FN | 142.658 | 54.777 |
| Jumlah peringatan | 54 | 286.939 |

![Metrik dan beban peringatan terhadap threshold](modelling/output/%233-LR-threshold/threshold-curves.png)

Penurunan threshold meningkatkan jumlah keterlambatan yang ditemukan, sekaligus menambah peringatan keliru dan menurunkan accuracy. Pemilihan dilakukan berdasarkan F1, belum berdasarkan biaya operasional atau kapasitas penanganan peringatan. F1 validation merupakan hasil tuning, sehingga evaluasi akhir dilakukan pada test yang terpisah.

Perubahan threshold tidak mengubah probabilitas atau kemampuan pemeringkatan: ROC-AUC validation tetap **0,661688** dan AP **0,342054**. Detail tersedia pada [laporan threshold](modelling/output/%233-LR-threshold/threshold-report.md) dan [CSV metrik threshold](modelling/output/%233-LR-threshold/threshold-metrics.csv).

## 4. Pemeriksaan kalibrasi probabilitas

Pemeriksaan membandingkan rata-rata probabilitas dengan proporsi label 1 aktual per kelompok. Dua strategi digunakan: 10 rentang probabilitas tetap dan kelompok berdasarkan kuantil skor. Tahap ini merupakan diagnosis; **belum ada kalibrator yang dipelajari atau diterapkan**.

| Ukuran validation | LR | Probabilitas konstan dari proporsi kelas 1 train |
| --- | ---: | ---: |
| Rata-rata prediksi | 16,0061% | 15,8369% |
| Proporsi delay aktual | 21,3147% | 21,3147% |
| Aktual dikurangi prediksi | +5,3086 poin persentase | +5,4778 poin persentase |
| Brier score | 0,161570 | 0,170716 |
| Log loss | 0,500966 | 0,528457 |

Pembanding pada tabel memberikan probabilitas konstan yang dipelajari dari train; ini berbeda dari MB yang memberikan kelas keras 0. Brier score dan log loss lebih kecil lebih baik, tetapi keduanya mengukur kualitas probabilitas keseluruhan, bukan kalibrasi saja.

| Kelompok validation | Rata-rata prediksi | Proporsi delay aktual |
| --- | ---: | ---: |
| Skor 10–20% | 14,5303% | 18,5975% |
| Skor 20–30% | 24,1077% | 32,7921% |
| Skor 30–40% | 33,0154% | 45,5686% |

![Reliability diagram dan jumlah observasi](modelling/output/%234-LR-calibration/calibration-reliability.png)

LR cenderung **meremehkan risiko pada validation**, baik secara agregat maupun pada sebagian besar rentang skor yang terisi. ECE kelompok uniform **0,053095** dan quantile **0,053086**; angka ini bergantung pada pengelompokan dan tidak diberi batas otomatis baik/buruk. Bin kosong tidak dianggap memiliki tingkat delay nol. Pengubahan threshold tidak memperbaiki kalibrasi karena probabilitasnya tetap.

Detail tersedia pada [laporan pemeriksaan kalibrasi](modelling/output/%234-LR-calibration/calibration-report.md). Evaluasi bulanan yang rinci dan pelatihan kalibrator berada di luar cakupan eksperimen ini.

## 5. Evaluasi akhir pada test

### 5.1 Prosedur dan pemisahan data

Test mencakup **455.675 penerbangan Januari–Agustus 2023**, dengan **103.956 label 1 (22,8136%)**. Model tetap hasil training 2019–2021; tidak dilatih ulang pada gabungan train+validation. Threshold yang dipilih pada validation dikunci dan tidak disesuaikan berdasarkan test. Kelas MB juga tetap ditentukan dari train.

Identitas model, metadata, kontrak, serta policy threshold diperiksa. Probabilitas dihitung dari koefisien dan intercept model tersimpan dengan rumus LR biner `sigmoid(X @ koefisien + intercept)`. Pemeriksaan terhadap arsip probabilitas validation menghasilkan **selisih absolut maksimum 0** sebelum rumus diterapkan ke test.

### 5.2 Perbandingan ketiga aturan keputusan

| Metrik test | Majority Baseline | LR threshold 0,5 | LR threshold validation |
| --- | ---: | ---: | ---: |
| Accuracy | 77,1864% | 77,1881% | 61,0101% |
| Precision kelas 1 | Tidak terdefinisi; ditampilkan 0 | 57,6923% | 32,2499% |
| Recall kelas 1 | 0% | 0,0289% | 64,4138% |
| F1 kelas 1 | 0 | 0,000577 | 0,429807 |
| TN | 351.719 | 351.697 | 211.046 |
| FP | 0 | 22 | 140.673 |
| FN | 103.956 | 103.926 | 36.994 |
| TP | 0 | 30 | 66.962 |
| Jumlah peringatan | 0 | 52 | 207.635 |

![Confusion matrix pada test](modelling/output/%235-LR-test/test-confusion-matrices.png)

Threshold terpilih mendeteksi **64,41% kasus terlambat**, dibanding 0% pada MB dan 0,0289% pada LR threshold 0,5. Namun, dari sekitar 100 peringatan, hanya **32** merupakan delay aktual. Sebanyak **45,57% penerbangan test** menerima peringatan. Manfaat deteksi harus dibaca bersama beban peringatan keliru; hasil ini belum membuktikan kesiapan operasional.

### 5.3 Validation dan test pada threshold yang sama

| Metrik | Validation 2022 | Test Januari–Agustus 2023 |
| --- | ---: | ---: |
| Precision kelas 1 | 30,6358% | 32,2499% |
| Recall kelas 1 | 61,6093% | 64,4138% |
| F1 kelas 1 | 0,409225 | 0,429807 |
| ROC-AUC | 0,661688 | 0,663678 |
| AP | 0,342054 | 0,359400 |
| PR-AUC trapesium | 0,342042 | 0,359385 |

![Kurva ROC dan precision-recall test](modelling/output/%235-LR-test/test-curves.png)

Manfaat deteksi dari pemilihan threshold tetap terlihat pada periode test. Perbedaan nilai metrik tidak diuji signifikansinya. Proporsi delay berubah antarperiode dan hasil tidak dianggap jaminan performa pada periode lain. Brier test **0,170211** dan log loss **0,521623** dicatat sebagai kualitas probabilitas; belum dilakukan kalibrasi ulang.

Versi scikit-learn training **1.8.0** dan evaluasi **1.7.2** berbeda; warning pemuatan model tercatat. Pemeriksaan identitas input dan kesesuaian probabilitas validation telah lulus, tetapi hal ini tidak menjadi jaminan umum kompatibilitas seluruh versi. Rincian versi dan hash tersedia pada [laporan test](modelling/output/%235-LR-test/test-report.md).

## 6. Interpretasi fitur

### 6.1 Aturan interpretasi koefisien

LR membentuk skor `z = intercept + jumlah(koefisien * fitur)`, kemudian probabilitas `sigmoid(z)`. Intercept model adalah **−1,721645**. Koefisien bekerja pada skala fitur hasil preprocessing dan log-odds; koefisien bukan perubahan probabilitas langsung.

Tidak dibuat peringkat kepentingan global dari besar koefisien mentah karena one-hot, numerik terstandardisasi, dan sin/cos memiliki bentuk/skala berbeda. Interpretasi bersyarat pada fitur lain dan **bukan bukti sebab-akibat**.

### 6.2 Maskapai dan bandara

Semua kategori one-hot dipertahankan saat training. Laporan menggunakan kategori paling sering pada train sebagai acuan eksplisit: **WN** untuk maskapai serta **ATL** untuk bandara asal dan tujuan. Untuk kategori A terhadap acuan B, perbedaan log-odds adalah `beta_A-beta_B`, dan odds ratio adalah `exp(beta_A-beta_B)`.

| Kelompok | Kategori | Acuan | Odds ratio dalam model | Observasi kategori pada train |
| --- | --- | --- | ---: | ---: |
| Maskapai | G4 | WN | 1,0809 | 30.708 |
| Maskapai | B6 | WN | 1,0512 | 64.282 |
| Maskapai | YX | WN | 0,4691 | 87.667 |
| Bandara asal | ASE | ATL | 2,8814 | 1.556 |
| Bandara tujuan | EWR | ATL | 1,9584 | 28.960 |

![Kontras kategori terhadap acuan](modelling/output/%236-LR-interpretation/category-effects.png)

Odds ratio menggambarkan perbandingan odds prediksi dengan fitur lain tetap, bukan perbandingan langsung probabilitas atau tingkat delay aktual. Kategori dengan sedikit observasi memerlukan kehati-hatian; laporan tidak memberikan interval kepercayaan atau uji signifikansi.

### 6.3 Durasi terjadwal dan jarak

| Fitur | Kenaikan satu unit standardisasi setara | Koefisien | Odds ratio |
| --- | --- | ---: | ---: |
| `CRS_ELAPSED_TIME` | 70,9588 menit | +0,587002 | 1,7986 |
| `DISTANCE` | 582,6894 mil | −0,536640 | 0,5847 |

Durasi terjadwal berhubungan positif dan jarak berhubungan negatif dengan skor, dengan fitur lain tetap. Keduanya saling berkaitan, sehingga tidak dapat disimpulkan bahwa jarak lebih jauh menyebabkan risiko turun atau durasi lebih lama menyebabkan delay. Odds ratio berlaku per satu skala train, bukan per satu menit atau satu mil.

### 6.4 Pola kalender dan jadwal

Pasangan sin/cos dibaca bersama sebagai kontribusi `beta_sin*sin(sudut)+beta_cos*cos(sudut)` terhadap skor log-odds.

| Fitur siklik | Kontribusi tertinggi pada grid | Terendah pada grid |
| --- | --- | --- |
| Bulan | Juli | Januari |
| Hari dalam minggu | Sabtu | Selasa |
| Jadwal keberangkatan | 18.15 | 06.15 |
| Jadwal kedatangan | 23.15 | 11.15 |

![Kontribusi pasangan sin/cos](modelling/output/%236-LR-interpretation/cyclic-effects.png)

Jadwal diperiksa pada grid 15 menit waktu lokal. Puncak merupakan kontribusi komponen model pada grid tersebut, bukan tingkat delay aktual atau pernyataan bahwa semua penerbangan pada waktu itu paling berisiko. Model hanya menggunakan satu pasangan sin/cos per siklus sehingga pola yang direpresentasikan sederhana.

Keempat indikator missing selalu nol pada train dan koefisiennya nol. Hal ini menunjukkan tidak ada variasi untuk mempelajari efek missing, bukan bukti bahwa missing tidak berkaitan dengan keterlambatan.

Detail dan seluruh tabel tersedia pada [laporan interpretasi](modelling/output/%236-LR-interpretation/interpretation-report.md).

## 7. Kesimpulan, manfaat, dan keterbatasan

Eksperimen menyelesaikan baseline E1 dengan pemisahan waktu dan evaluasi akhir test. LR pada threshold awal 0,5 hampir tidak mendeteksi keterlambatan. Pemilihan threshold berdasarkan F1 validation meningkatkan deteksi pada test menjadi **64,4138%**, dengan F1 **0,429807**, tetapi precision **32,2499%** dan **140.673 peringatan keliru** menunjukkan keterbatasan keputusan yang dihasilkan.

Interpretasi koefisien memberi gambaran hubungan maskapai, bandara, durasi/jarak, serta kalender/jadwal dengan prediksi. Pemeriksaan kalibrasi menunjukkan probabilitas cenderung meremehkan risiko pada validation. Hasil mendukung studi awal deteksi delay; manfaat operasional dan besarnya biaya kesalahan belum diuji.

| Batasan | Implikasi |
| --- | --- |
| Satu algoritma berbasis fitur, yaitu LR, dibanding MB | Belum dapat menyatakan LR terbaik di antara berbagai algoritma. |
| Threshold dipilih untuk F1 | Belum mempertimbangkan biaya operasional, minimum recall, atau kapasitas penanganan peringatan. |
| Probabilitas meremehkan risiko pada validation | Skor belum layak langsung dianggap sebagai probabilitas risiko yang sudah terkalibrasi. |
| Populasi non-cancelled | Model tidak memprediksi pembatalan atau seluruh jenis gangguan sekaligus. |
| Data berupa sampel dan test hanya Januari–Agustus 2023 | Generalisasi ke seluruh operasi, periode selanjutnya, dan seluruh tahun 2023 belum ditetapkan. |
| Fitur jadwal/kalender, tanpa cuaca pra-keberangkatan dan rotasi pesawat | Informasi operasional untuk menjelaskan gangguan masih terbatas; ketersediaan jadwal sebelum prediksi merupakan asumsi. |
| Koefisien tanpa interval ketidakpastian | Hubungan model tidak dianggap kausal atau signifikan secara statistik. |

Pengembangan berikutnya dapat mencakup pembobotan kelas, perbandingan Random Forest/XGBoost/MLP, analisis kesalahan per bulan/kelompok, serta kalibrasi dengan pemisahan data fit/evaluasi secara waktu. Jika memakai cross-validation, preprocessing perlu dipelajari ulang dalam setiap fold dari CSV prepared. **Test yang sudah dibuka tidak digunakan untuk tuning ulang lalu diklaim sebagai evaluasi independen baru pada test yang sama.**

## 8. Peta laporan dan artefak

Dokumen ini menjadi laporan gabungan untuk presentasi/paper cakupan baseline E1. Laporan hasil script pada setiap folder tetap menjadi sumber detail dan tidak diedit untuk mengubah angka eksperimen.

| Tahap | Laporan detail | Tabel yang dapat diekspor |
| --- | --- | --- |
| Dataset dan preprocessing | [Preprocessing E1](outputs/e1-data-preparation-report.md), [evolusi dataset](../dataset-evolution/README.md) | [Pemetaan raw–prepared–ready](../dataset-evolution/dataset-evolution.csv) |
| Majority Baseline | [Laporan MB](modelling/output/%231-majority-baseline/majority-baseline-report.md) | [Metrik MB](modelling/output/%231-majority-baseline/majority-baseline-metrics.csv) |
| Training LR | [Laporan training](modelling/output/%232-LR-train/logistic-regression-report.md) | [Koefisien LR](modelling/output/%232-LR-train/logistic-regression-coefficients.csv) |
| Pemilihan threshold | [Laporan threshold](modelling/output/%233-LR-threshold/threshold-report.md) | [Metrik threshold](modelling/output/%233-LR-threshold/threshold-metrics.csv) |
| Pemeriksaan kalibrasi | [Laporan kalibrasi](modelling/output/%234-LR-calibration/calibration-report.md) | [Ringkasan probabilitas](modelling/output/%234-LR-calibration/calibration-metrics.csv) |
| Evaluasi test | [Laporan test](modelling/output/%235-LR-test/test-report.md) | [Metrik test](modelling/output/%235-LR-test/test-metrics.csv), [validation–test](modelling/output/%235-LR-test/validation-test-comparison.csv) |
| Interpretasi dan perbandingan | [Laporan interpretasi](modelling/output/%236-LR-interpretation/interpretation-report.md) | [Perbandingan model](modelling/output/%236-LR-interpretation/model-comparison.csv), [kontras kategori](modelling/output/%236-LR-interpretation/category-comparisons.csv), [efek numerik](modelling/output/%236-LR-interpretation/numeric-effects.csv), [pola siklik](modelling/output/%236-LR-interpretation/cyclic-summary.csv) |

Catatan penjelasan konsep dan snippet pembelajaran tersimpan terpisah di [LEARNING-NOTES.MD](../LEARNING-NOTES.MD). Cakupan yang selesai adalah studi baseline LR untuk delay keberangkatan minimal 15 menit; eksperimen E2–E4, model pembanding lanjutan, dan dashboard BI tetap merupakan pengembangan proyek berikutnya.


# Evaluasi akhir Logistic Regression pada test - E1

Dibuat (UTC): 2027-01-01T06:25:40.909356+00:00

## Rancangan evaluasi

Model LR tetap menggunakan hasil training 2019-2021. Threshold dipilih pada validation 2022 dan dibaca dari selected-threshold.json dengan presisi penuh. Model tidak dilatih ulang pada train+validation; tidak ada fit ulang preprocessing, pemasangan kalibrator, atau pemilihan threshold dari test.

**Threshold tetap: 0.16221063848697995.** Aturan: probability_class_1 >= threshold menghasilkan kelas 1.
Label 1 berarti departure delay minimal 15 menit; label 0 berarti kurang dari 15 menit, termasuk tepat waktu dan lebih awal. Populasi bersyarat pada penerbangan non-cancelled.

Periode test sesuai kontrak: 2023-01-01 s.d. 2023-08-31. Baris: 455,675; fitur: 790; label 0: 351,719; label 1: 103,956 (22.8136%).

## Pemeriksaan identitas model dan input

Identitas metadata training dan arsip probabilitas validation dicocokkan dengan policy threshold. Kontrak fitur serta X/y validation dicocokkan dengan hash saat training. Parameter, intercept, dimensi fitur, dan kelas model juga diperiksa.
Probabilitas dihitung dengan rumus LR biner sigmoid(X @ koefisien + intercept), memakai bobot model tersimpan. Tidak ada koefisien yang diubah; rumus ini diverifikasi terhadap probabilitas validation dari training sebelum diterapkan ke test.
Probabilitas model tersimpan diverifikasi ulang pada validation, bukan untuk tuning. Selisih absolut maksimum terhadap arsip: 0; toleransi rtol=1e-7, atol=1e-10.

## Perbandingan pada test

| Metode | Accuracy | Precision | Recall | F1 | TP | FP | FN | Peringatan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority Baseline | 0.771864 | 0.000000 | 0.000000 | 0.000000 | 0 | 0 | 103,956 | 0 |
| LR threshold 0,5 | 0.771881 | 0.576923 | 0.000289 | 0.000577 | 30 | 22 | 103,926 | 52 |
| LR threshold validation | 0.610101 | 0.322499 | 0.644138 | 0.429807 | 66,962 | 140,673 | 36,994 | 207,635 |

Kelas Majority Baseline tetap ditentukan dari train, yaitu 0; tidak dipilih ulang dari test.
Precision tanpa prediksi positif ditampilkan sebagai 0 dan precision_defined=false pada JSON/CSV. Semua metrik kelas mengacu pada kelas terlambat. Baris confusion matrix adalah aktual [0,1], kolom prediksi [0,1].

![Confusion matrix ketiga aturan keputusan](test-confusion-matrices.png)

## Validation dibandingkan test: threshold yang sama

| Metrik | Validation | Test | Selisih test - validation |
| --- | ---: | ---: | ---: |
| accuracy | 0.620846 | 0.610101 | -0.010745 |
| precision_class_1 | 0.306358 | 0.322499 | +0.016141 |
| recall_class_1 | 0.616093 | 0.644138 | +0.028045 |
| f1_class_1 | 0.409225 | 0.429807 | +0.020582 |
| roc_auc | 0.661688 | 0.663678 | +0.001990 |
| average_precision | 0.342054 | 0.359400 | +0.017346 |
| pr_auc_trapezoid | 0.342042 | 0.359385 | +0.017343 |

F1 validation dipakai untuk memilih threshold, sehingga bukan estimasi akhir yang independen. Hasil test berikut ini digunakan untuk menilai generalisasi ke periode Januari-Agustus 2023; tidak mencakup September-Desember 2023.

## Pemeringkatan dan probabilitas pada test

- roc_auc: 0.663678.
- average_precision: 0.359400.
- pr_auc_trapezoid: 0.359385.
- brier_score: 0.170211.
- log_loss: 0.521623.

ROC-AUC/AP/PR-AUC sama untuk kedua threshold LR karena probabilitasnya sama. AP dan PR-AUC trapesium menggunakan peringkasan kurva yang berbeda. Pemeringkatan Majority Baseline kelas keras tidak dievaluasi. Brier score dan log loss lebih kecil lebih baik, tetapi tidak mengukur kalibrasi saja.

![Kurva ROC dan precision-recall test](test-curves.png)

## Interpretasi hasil

Pada threshold tetap, model mendeteksi 66,962 keterlambatan, melewatkan 36,994, dan menghasilkan 140,673 peringatan keliru.
Precision=32.25%; recall=64.41%; F1=0.429807. Sebanyak 207,635 penerbangan (45.57%) mendapat peringatan.
Nilai deteksi harus dibaca bersama beban peringatan keliru. Kenaikan recall tidak otomatis berarti peningkatan accuracy atau kesiapan operasional. Hasil ini membandingkan Majority Baseline dengan satu algoritma berbasis fitur, bukan membuktikan LR terbaik di antara berbagai algoritma.
Evaluasi ini menutup tahap test untuk konfigurasi yang telah ditetapkan. Hasil berikutnya dapat digunakan untuk interpretasi fitur dan laporan perbandingan; jangan menyesuaikan threshold/model berdasarkan test lalu menyebut hasil pada test yang sama sebagai evaluasi independen baru.

## Versi dan pesan saat memuat model

Versi training: python=3.11.9, numpy=2.3.5, scipy=1.17.0, scikit-learn=1.8.0, matplotlib=3.10.8, joblib=1.5.3.
Versi evaluasi: python=3.10.11, numpy=2.2.6, scipy=1.15.3, scikit-learn=1.7.2, matplotlib=3.10.7, joblib=1.5.2.

- InconsistentVersionWarning: Trying to unpickle estimator LogisticRegression from version 1.8.0 when using version 1.7.2. This might lead to breaking code or invalid results. Use at your own risk. For more info please refer to:
https://scikit-learn.org/stable/model_persistence.html#security-maintainability-limitations

Pesan pemuatan dicatat dan pemeriksaan probabilitas validation telah lulus. Ini bukan jaminan kompatibilitas seluruh versi; jika pemuatan/verifikasi gagal, gunakan lingkungan yang sesuai artefak training tanpa otomatis melatih ulang model.

## Artefak dan reproduksibilitas

- test-metrics.csv: metrik tiga metode pada test.
- validation-test-comparison.csv: metrik validation/test untuk konfigurasi yang sama.
- test-confusion-matrices.csv dan PNG: tabel dan gambar kesalahan.
- test-curves.png: kurva ROC dan precision-recall LR.
- test-predictions.npz dan CSV: dataset_row, y_true, probability_class_1, serta prediksi ketiga metode; baris sejajar dengan prepared test dan X/y test.
- test-results.json: hasil, policy tetap, identitas input, versi, dan pemeriksaan model.
- test-report.md: laporan ini.

- feature_contract: `D:\Coding\#bigdata\flight-delay-BI\classification\outputs\feature_contract.json`; SHA-256 `197c7ee9c2316bd973fe8986c124d1fc93e096a7292de06b4fa1853ce82ef964`.
- model: `D:\Coding\#bigdata\flight-delay-BI\classification\modelling\output\#2-LR-train\logistic-regression-model.joblib`; SHA-256 `4354662d56d2b13c37260030705f4412791702b5103a8d81eab47d8d9c9813e4`.
- training_metadata: `D:\Coding\#bigdata\flight-delay-BI\classification\modelling\output\#2-LR-train\logistic-regression-results.json`; SHA-256 `8ba258034e5b33b19caf26d3131c3f5923569eb23869058a4d68ddb2af3a7721`.
- validation_predictions: `D:\Coding\#bigdata\flight-delay-BI\classification\modelling\output\#2-LR-train\logistic-regression-validation-predictions.npz`; SHA-256 `34a73c979b01d0962d280b091ad9d13aea4710d487f9a32c973c4cb2205598d4`.
- threshold_policy: `D:\Coding\#bigdata\flight-delay-BI\classification\modelling\output\#3-LR-threshold\selected-threshold.json`; SHA-256 `f36ac38626fec400d5e426ade59b985818355982d25ada20e153aec9cffb5c91`.
- X_validation: `D:\Coding\#bigdata\flight-delay-BI\classification\datasets\model-ready\X_validation.npz`; SHA-256 `9cfbf3af8f841724dd7cb3b49b5314e5c5501d5bceada3efb719588e0f4dea39`.
- y_validation: `D:\Coding\#bigdata\flight-delay-BI\classification\datasets\model-ready\y_validation.npy`; SHA-256 `e2217fb8c387d4ec5ad02a7ad344ad4043bb4afc7744f880fd052e45a97f071a`.
- X_test: `D:\Coding\#bigdata\flight-delay-BI\classification\datasets\model-ready\X_test.npz`; SHA-256 `410a2238ffad9e75856312f70269d7267fdfb52645d6cdad0d6b57cac1f87651`.
- y_test: `D:\Coding\#bigdata\flight-delay-BI\classification\datasets\model-ready\y_test.npy`; SHA-256 `58dd08cd73824334797ed68f9c1a8c8a207f040a6ed10a126c75fde2aba2fb69`.

Rerun memperbarui sembilan file hasil dengan konfigurasi input yang sama; tidak mengubah dataset, model, atau policy sumber.

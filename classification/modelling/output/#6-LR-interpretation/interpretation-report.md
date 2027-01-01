# Interpretasi fitur dan laporan perbandingan E1

Dibuat (UTC): 2027-01-01T06:37:51.084445+00:00

## Tujuan dan cakupan

Eksperimen memprediksi departure delay minimal 15 menit pada penerbangan non-cancelled. Train: 2019-2021; validation: 2022; test: Januari-Agustus 2023. Laporan merangkum hasil yang sudah tersimpan, bukan melatih, memilih fitur, atau memilih threshold baru.
LR memiliki 790 koefisien dan intercept -1.721645. Threshold tetap hasil validation: 0.16221063848697995.

## Perbandingan hasil test

| Metode | Accuracy | Precision | Recall | F1 | TP | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority Baseline | 77.1864% | 0.0000% | 0.0000% | 0.000000 | 0 | 0 | 103,956 |
| LR threshold 0,5 | 77.1881% | 57.6923% | 0.0289% | 0.000577 | 30 | 22 | 103,926 |
| LR threshold validation | 61.0101% | 32.2499% | 64.4138% | 0.429807 | 66,962 | 140,673 | 36,994 |

Precision MB tanpa prediksi positif tidak terdefinisi dan ditampilkan sebagai 0; status tercantum pada model-comparison.csv. LR threshold 0,5 dan LR threshold validation memakai koefisien/probabilitas yang sama; perbedaannya hanya aturan keputusan.
Pada threshold terpilih: 66,962 keterlambatan terdeteksi, 36,994 terlewat, dan 140,673 peringatan keliru. Precision 32.25% berarti dari 100 peringatan sekitar 32 benar-benar terlambat.
F1 validation 0.409225; F1 test 0.429807. ROC-AUC test 0.663678; AP test 0.359400. Hasil ini menunjukkan manfaat deteksi pada periode test, dengan beban peringatan keliru yang masih besar.

## Cara membaca koefisien

Persamaan LR: z = intercept + jumlah(koefisien * fitur); probabilitas = sigmoid(z). Koefisien bekerja pada log-odds, bukan perubahan probabilitas dalam poin persentase. Odds = p/(1-p); odds ratio bukan rasio probabilitas.
Besarnya koefisien mentah tidak dipakai untuk membuat peringkat kepentingan global: one-hot, fitur terstandardisasi, dan sin/cos memiliki bentuk serta skala berbeda. Interpretasi bersyarat pada fitur lain dan bukan bukti sebab-akibat.

## Maskapai dan bandara: perbandingan kategori

Semua kategori one-hot digunakan saat training. Karena tidak ada satu kategori yang dibuang sebagai acuan, tanda bobot mentah terhadap nol bukan perbandingan dengan penerbangan nyata. Laporan memilih kategori paling sering di train sebagai acuan eksplisit.
Untuk kategori A terhadap acuan B: perubahan log-odds = beta_A - beta_B; odds ratio = exp(beta_A - beta_B), dengan fitur lain tetap. Ini hubungan dalam model, bukan tingkat delay aktual kategori, bukti kausal, atau rekomendasi mengganti bandara/maskapai.

### AIRLINE_CODE: acuan WN

Acuan memiliki 332,475 observasi train.

| Kategori | Selisih koefisien terhadap acuan | Odds ratio | Observasi train |
| --- | ---: | ---: | ---: |
| G4 | +0.077800 | 1.0809 | 30,708 |
| B6 | +0.049914 | 1.0512 | 64,282 |
| YX | -0.756893 | 0.4691 | 87,667 |
| 9E | -0.744675 | 0.4749 | 74,008 |
| MQ | -0.576607 | 0.5618 | 77,967 |
### ORIGIN: acuan ATL

Acuan memiliki 96,615 observasi train.

| Kategori | Selisih koefisien terhadap acuan | Odds ratio | Observasi train |
| --- | ---: | ---: | ---: |
| ASE | +1.058291 | 2.8814 | 1,556 |
| BQN | +0.679596 | 1.9731 | 464 |
| EYW | +0.550778 | 1.7346 | 2,051 |
| ITO | -0.637931 | 0.5284 | 1,642 |
| MHT | -0.614838 | 0.5407 | 1,833 |
| STT | -0.606172 | 0.5454 | 1,381 |
### DEST: acuan ATL

Acuan memiliki 96,450 observasi train.

| Kategori | Selisih koefisien terhadap acuan | Odds ratio | Observasi train |
| --- | ---: | ---: | ---: |
| BQN | +0.765340 | 2.1497 | 465 |
| EWR | +0.672143 | 1.9584 | 28,960 |
| ASE | +0.643097 | 1.9024 | 1,707 |
| ITO | -0.464197 | 0.6286 | 1,530 |
| BLI | -0.347365 | 0.7065 | 534 |
| SPS | -0.325742 | 0.7220 | 318 |

Tanda *: kurang dari 100 observasi train; hanya penanda ukuran sampel, bukan uji signifikansi. Kategori dengan sedikit data tidak boleh dinyatakan paling berisiko hanya dari koefisien. Tabel lengkap ada di category-comparisons.csv.

![Kontras kategori terhadap acuan](category-effects.png)

## Durasi dan jarak

| Fitur | Kenaikan satu unit hasil standardisasi setara | Koefisien | Odds ratio |
| --- | --- | ---: | ---: |
| CRS_ELAPSED_TIME | 70.9588 menit | +0.587002 | 1.7986 |
| DISTANCE | 582.6894 mil | -0.536640 | 0.5847 |

Interpretasi: odds ratio berlaku untuk kenaikan satu skala train pada fitur tersebut dengan fitur lain tetap. Durasi dan jarak saling berkaitan; tanda koefisien bersifat kondisional, sehingga tidak membuktikan penerbangan lebih jauh menyebabkan risiko turun atau durasi lebih lama menyebabkan delay.

## Kalender dan jadwal: baca pasangan sin/cos

Kontribusi pasangan = beta_sin * sin(sudut) + beta_cos * cos(sudut). Keduanya dibaca bersama, bukan sebagai dua penyebab terpisah.

| Fitur siklik | Kontribusi tertinggi pada grid | Terendah pada grid | Selisih log-odds |
| --- | --- | --- | ---: |
| MONTH | bulan 7 | bulan 1 | 0.296928 |
| DAY_OF_WEEK | Sabtu | Selasa | 0.106247 |
| SCHEDULED_DEP_MINUTES | 18:15 | 06:15 | 0.901163 |
| SCHEDULED_ARR_MINUTES | 23:15 | 11:15 | 0.298195 |

Bulan/hari memakai nilai diskret; jadwal memakai grid 15 menit waktu lokal. Puncak di tabel adalah kontribusi model pada grid tersebut, bukan angka tingkat keterlambatan aktual atau jam operasional yang pasti paling berisiko. Model hanya memakai satu pasangan sin/cos per siklus, sehingga pola yang direpresentasikan sederhana.

![Pola kontribusi pasangan sin/cos](cyclic-effects.png)

## Indikator missing dan konstanta

Fitur konstan pada train: 4. Indikator missing yang konstan: 4.
Koefisien nol pada indikator yang selalu nol tidak membuktikan bahwa missing tidak berkaitan dengan delay; data train tidak memberi variasi untuk mempelajari hubungan tersebut. Intercept adalah konstanta yang dipelajari, bukan fitur tambahan atau tingkat delay rata-rata.

## Kalibrasi dan keterbatasan

Pada validation, rata-rata prediksi 16.01%, sedangkan proporsi delay aktual 21.31%; gap 5.31 poin persentase. Model cenderung meremehkan risiko pada validation. Diagnosis ini tidak memasang kalibrator; perubahan threshold tidak mengoreksi probabilitas.

- Perbandingan mencakup MB dan satu algoritma berbasis fitur (LR), sehingga belum menyatakan LR terbaik di antara berbagai algoritma.
- Threshold dipilih untuk F1 validation, belum berdasarkan biaya operasional atau batas jumlah peringatan.
- Koefisien tidak memberikan bukti kausal, interval kepercayaan, atau signifikansi statistik pada laporan ini. Fitur yang berkaitan dapat berbagi atau mengubah bobot.
- Hasil hanya mencakup sampel dan populasi non-cancelled; test berhenti pada Agustus 2023. Generalisasi ke seluruh operasi dan periode lain belum ditetapkan.
- Fitur memakai jadwal dan kalender; tidak ada fitur cuaca pra-keberangkatan atau riwayat rotasi pesawat pada baseline ini. Ketersediaan jadwal sebelum prediksi tetap merupakan asumsi data historis.
- Perbedaan versi library dan pemeriksaan reproduksi model sudah dicatat dalam laporan test; tidak dilakukan pemuatan ulang untuk mengubah atau melatih model.

## Ringkasan untuk presentasi

1. MB tidak mendeteksi kasus terlambat; LR threshold validation mendeteksi 64.41% kasus pada test.
2. Peningkatan deteksi disertai precision 32.25% dan 140,673 peringatan keliru.
3. Interpretasi koefisien menunjukkan hubungan kategori, durasi/jarak, dan pola kalender/jadwal dengan skor model; bukan penyebab keterlambatan.
4. Probabilitas cenderung meremehkan risiko pada validation; kalibrasi tambahan belum dilakukan.
5. Pengembangan selanjutnya dapat membandingkan bobot kelas, model nonlinier, kalibrasi dengan pemisahan data waktu, serta analisis kesalahan kelompok. Test yang sudah dibuka tidak digunakan untuk tuning ulang dalam klaim evaluasi akhir ini.

## Reproduksibilitas

CSV koefisien diverifikasi terhadap model yang hash-nya tercatat pada evaluasi test. Kontrak, metadata, policy, dan matriks train dicocokkan dengan artefak sumber. X_train hanya dibaca untuk menghitung dukungan kategori dan variasi fitur, tanpa label atau fit baru.
- model: `logistic-regression-model.joblib`; SHA-256 `4354662d56d2b13c37260030705f4412791702b5103a8d81eab47d8d9c9813e4`.
- training_metadata: `logistic-regression-results.json`; SHA-256 `8ba258034e5b33b19caf26d3131c3f5923569eb23869058a4d68ddb2af3a7721`.
- coefficients: `logistic-regression-coefficients.csv`; SHA-256 `9baba6a5e79b5c3cebbad5ce5881dc9a929e84a95de999a652385d0a7dd2e1d1`.
- threshold_policy: `selected-threshold.json`; SHA-256 `f36ac38626fec400d5e426ade59b985818355982d25ada20e153aec9cffb5c91`.
- calibration_results: `calibration-results.json`; SHA-256 `45cdc44dca732633fe103c2dc73971b758dc5dd53888cad285d8d58f96ad894e`.
- test_results: `test-results.json`; SHA-256 `750311548ddd9d91fc13078448c69524c08bcaf0e2ac3ba681df3a9d925ea989`.
- feature_contract: `feature_contract.json`; SHA-256 `197c7ee9c2316bd973fe8986c124d1fc93e096a7292de06b4fa1853ce82ef964`.
- preprocessing_summary: `preprocessing_summary.json`; SHA-256 `1015e83f7839da3161cfe4828702527ea469b59efbfb419d953b64fdd2adf034`.
- X_train: `X_train.npz`; SHA-256 `12da52d5bd02b9a460b37c0c5299c2e406eac3135823538d78afc7bb4ebdb434`.

Rerun memperbarui sepuluh file dalam folder #6-LR-interpretation. Dataset, model, threshold, dan hasil test sumber tidak diubah.

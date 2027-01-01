# Catatan Presenter — Prediksi Keterlambatan Keberangkatan ≥15 Menit

**Presenter:** Linda Sofiana — 25.51.1762; M. Nizar Farizi — 25.51.1805.

**Presentasi:** [presentation/index.html](presentation/index.html). Catatan ini sengaja terpisah dari HTML agar layar presentasi berisi ringkasan dan visual saja.

**Durasi sasaran:** sekitar 12–15 menit, ditambah tanya jawab. Pembagian opsional: Linda section 1–4, Nizar section 5–8. Sesuaikan dengan pembagian kelompok.

## Menyiapkan presentasi

- Buka `presentation/index.html` di browser modern. Tidak memerlukan server, internet, atau instalasi dependency. Pertahankan isi folder `presentation`, termasuk font dan `data.js`.
- Tombol panah atau keyboard `←`/`→` berpindah section. Angka `1`–`8` langsung menuju section. `F` meminta layar penuh; keluar menggunakan Escape. Fullscreen bergantung dukungan browser.
- Tab dalam section membuka sudut pembahasan tambahan. Tombol panah ketika fokus di tab berpindah tab; ketika fokus pada slider, panah mengubah nilai slider.
- Pada perangkat sentuh, geser horizontal pada area kosong untuk berpindah section. Gunakan slider secara langsung untuk demonstrasi.
- Tombol cetak menampilkan delapan section sebagai handout landscape, dengan tab yang sedang dipilih pada masing-masing section. Untuk mencetak detail tab lain, pilih tab tersebut terlebih dahulu.
- Data merupakan snapshot artefak penelitian saat presentasi dibuat. Menggeser kontrol tidak menjalankan Python, training, prediksi test baru, atau tuning ulang model.

## 1. Intro — apa yang diklasifikasikan? (1 menit)

**Pesan utama:** model memprediksi kategori keterlambatan keberangkatan, bukan jumlah menit delay.

Saran narasi:

> Penelitian ini memprediksi apakah suatu penerbangan mengalami keterlambatan keberangkatan minimal 15 menit. Kami menggunakan Logistic Regression dan membandingkannya dengan Majority Baseline. Evaluasinya dibagi berdasarkan waktu, sehingga model belajar dari periode lama lalu diuji pada periode berikutnya.

Perkenalkan kedua presenter. Tunjukkan jadwal pukul 10.00 dan geser contoh keberangkatan aktual:

1. Pukul 10.10: delay 10 menit, **kelas 0**.
2. Pukul 10.14: masih **kelas 0**.
3. Pukul 10.15: tepat mencapai batas, **kelas 1**.
4. Pukul 10.20: delay 20 menit, **kelas 1**.
5. Jika perlu, pukul 09.50: berangkat lebih awal, tetap **kelas 0**.

Simulasi ini menerangkan **definisi label aktual**, bukan kemampuan model menebak penerbangan. Batas 15 menit tidak sama dengan threshold probabilitas yang akan dibahas kemudian.

Transisi: “Sebelum melatih model, kita perlu tahu apa yang ada dan apa yang bermasalah dalam datanya.”

## 2. Dataset raw dan EDA (1,5–2 menit)

**Pesan utama:** data besar tetap memerlukan pemeriksaan konteks dan kualitas.

Dataset merupakan sampel dari Flight Delay and Cancellation Dataset di Kaggle. File lokal berukuran sekitar **614 MB**, memuat **3.000.000 baris**, **32 kolom**, dan periode **1 Januari 2019–31 Agustus 2023**. Cakupannya 18 maskapai, 380 bandara asal/tujuan, dan 7.785 rute berarah.

Pada tab **Cakupan**, tunjukkan grafik jumlah baris per tahun. Tahun 2023 hanya delapan bulan, sehingga tidak boleh langsung dibandingkan seolah setahun penuh. Grafik adalah volume **sampel**, bukan seluruh operasi penerbangan. Jangan mengatribusikan perubahan jumlah penerbangan ke suatu penyebab hanya dari grafik ini.

Pada tab **Kualitas data**, tekankan bahwa **missing tidak selalu berarti rusak**:

- `DEP_DELAY` kosong pada 77.644 baris, semuanya cancelled.
- `ARR_DELAY` kosong pada 86.198 baris, terkait cancelled/diverted dan dua catatan lain.
- Kode pembatalan kosong pada 2.920.860 baris non-cancelled; ini wajar.
- Masing-masing kolom penyebab delay kosong pada 2.466.137 baris. Kolom tersebut adalah informasi setelah kejadian, bukan fitur prediksi pra-keberangkatan.
- Durasi terjadwal kosong pada 14 baris raw.
- Audit tidak menemukan tanggal invalid atau kandidat duplikat berdasarkan hash.

Pada tab **Distribusi target**, sebutkan penyebut dengan jelas: **dalam populasi E1 non-cancelled sebanyak 2.920.860 baris**, 531.033 atau **18,18%** terlambat minimal 15 menit. Sisanya **81,82%** kelas 0. Ini berbeda dari distribusi pada train saja yang muncul di section MB.

Transisi: “Kita tidak memasukkan semua kolom raw langsung ke model; setiap kolom memiliki peran.”

## 3. Dataset evolution (2 menit)

**Pesan utama:** perubahan representasi fitur berbeda dari pembagian baris dan pembentukan target.

Tunjukkan alur:

```text
Raw: 3.000.000 baris / 32 kolom
   -> filter E1: 2.920.860 baris
   -> prepared: 24 kolom, termasuk fitur, metadata, dan label
   -> ready: X memiliki 790 fitur; y adalah label terpisah
```

Klik beberapa contoh fitur pada tab **Evolusi fitur**:

- **Maskapai:** trim whitespace dan uppercase, lalu one-hot encoding. Maskapai UA memiliki kolom sendiri yang bernilai 1; kategori lain 0. Tidak diberi nomor urutan yang seolah memiliki arti besar/kecil.
- **Jadwal:** `1530` berarti 15.30, dikonversi menjadi `15*60+30=930` menit. Jadwal 2400 dinormalisasi menjadi 0. Pasangan sin/cos membuat akhir dan awal hari berdekatan.
- **Tanggal:** ambil bulan dan hari dalam minggu, lalu bentuk sin/cos. Tanggal mentah tetap disimpan untuk split dan pelacakan, bukan fitur langsung LR.
- **Durasi/jarak:** nilai invalid, infinite, atau <=0 menjadi NaN; missing diisi median train lalu distandardisasi. Pada hasil E1 saat ini, setelah filter tidak terdapat missing fitur dasar. Jangan mengatakan bahwa semua baris contoh mengalami imputasi.
- **Target:** `DEP_DELAY=30` menjadi `DELAYED_15=1`, disimpan pada y. `DEP_DELAY` tidak menjadi input X karena akan membocorkan jawaban.

Sin/cos dan indikator missing sudah dibuat di **prepared**; saat menjadi **ready** nilainya diteruskan. One-hot, imputasi median, dan standardisasi dipelajari dari train. Prefix seperti `cyclic__` adalah nama kelompok transformer.

Pada tab **Populasi & label**:

- Hanya `CANCELLED=0` dan `DEP_DELAY` valid yang masuk E1. Sebanyak 79.140 cancelled dikeluarkan dari eksperimen delay, tetapi tetap ada di raw untuk eksperimen pembatalan lain.
- `CANCELLED=0` berarti **tidak dibatalkan**, bukan jaminan tiba di tujuan. Penerbangan diverted tetap masuk jika syarat target terpenuhi.
- Filter status diperlukan meskipun delay tersedia: 1.496 cancelled masih memiliki `DEP_DELAY`.
- Delay negatif berarti berangkat lebih awal; delay ekstrem yang valid tidak otomatis dihapus. Target missing tidak diisi dengan 0.

Pada tab **Split waktu**, jelaskan urutannya:

| Subset | Periode | Baris X = jumlah label y |
| --- | --- | ---: |
| Train | 2019–2021 | 1.795.773 |
| Validation | 2022 | 669.412 |
| Test | Jan–Agu 2023 | 455.675 |

**X disimpan sebagai `.npz`**, matriks sparse yang menghemat penyimpanan nilai nol dari one-hot. **y disimpan sebagai `.npy`**, array label 0/1. Baris X dan y harus sejajar. Ada 790 fitur pada ketiga subset dengan urutan yang sama; data penerbangannya berbeda.

Jelaskan bahwa 380 bandara dalam raw tidak berarti 380 kategori per kelompok encoder: pada train terdapat masing-masing 379 asal dan tujuan. Kategori baru di validation/test ditangani tanpa mempelajari kategori dari masa depan.

Transisi: “Sebelum membuat model yang belajar dari fitur, seberapa baik aturan paling sederhana?”

## 4. Majority Baseline (1 menit)

**Pesan utama:** accuracy tinggi dapat diperoleh tanpa mendeteksi satu pun keterlambatan.

MB memakai strategi **most_frequent**. Dari label train:

- Kelas 0: **1.511.379 (84,16%)**.
- Kelas 1: **284.394 (15,84%)**.

Karena kelas 0 dominan, setiap penerbangan diprediksi 0. MB tidak memakai fitur maskapai, bandara, jadwal, atau matriks X.

Pada **validation**, accuracy mencapai **78,69%**, tetapi recall kelas terlambat **0%**. Klik **Sorot delay yang terlewat**: seluruh **142.683** kasus terlambat masuk FN.

Precision MB tanpa prediksi positif sebenarnya tidak terdefinisi; keluaran menampilkannya sebagai 0 dengan penanda status. Jangan mengatakan MB memiliki probabilitas risiko yang dipelajari. Fungsinya adalah acuan pembanding, bukan solusi deteksi.

Transisi: “LR sekarang diberi fitur untuk membedakan skor risiko antar-penerbangan.”

## 5. Logistic Regression default (1–1,5 menit)

**Pesan utama:** menghasilkan probabilitas dan menentukan keputusan merupakan dua tahap berbeda.

Tunjukkan alur **fitur -> koefisien dan intercept -> probabilitas -> threshold -> kelas**.

- LR mempelajari 790 koefisien dan satu intercept saat `fit(X_train,y_train)`.
- Intercept adalah konstanta persamaan, bukan kolom tambahan pada dataset.
- Skor `z=b+sum(w*x)` diubah menjadi probabilitas kelas 1 melalui sigmoid.
- Threshold awal 0,5 menentukan keputusan kelas. Probabilitas kelas 0 adalah `1-p`.

Konfigurasi awal: lbfgs, L2, C=1, class_weight=None. Solver mencapai konvergensi; tidak ada resampling atau model pembanding nonlinier pada cakupan ini.

Pada histogram **validation**, hampir semua skor di bawah 0,5. Hanya **54** baris mendapat peringatan: **25 benar** dan **29 keliru**. Accuracy **78,68%**, recall hanya **0,0175%**. Precision **46,30%** berasal dari hanya 54 peringatan, sehingga tidak dapat dianggap baik tanpa melihat recall.

Klik contoh ilustratif probabilitas 0,20: dengan threshold 0,50 hasilnya kelas 0. Contoh bukan satu penerbangan raw yang sedang diprediksi langsung.

Transisi: “Apakah model benar-benar tidak punya informasi, atau batas keputusannya terlalu tinggi untuk tujuan deteksi?”

## 6. Threshold dan pemeriksaan kalibrasi (2 menit)

### Tab threshold

**Pesan utama:** tuning threshold mengubah keputusan, bukan koefisien atau probabilitas.

Inputnya adalah probabilitas tersimpan dan label aktual **validation**. Coba kandidat batas, hitung F1, lalu pilih F1 tertinggi. Sebanyak **599.622 skor unik** diperiksa. Jika seri, aturan memilih threshold tertinggi.

1. Klik **Default 0,5** untuk menunjukkan recall yang hampir nol.
2. Geser beberapa titik, misalnya 0,10 atau 0,25, untuk melihat pertukaran recall dengan precision dan jumlah peringatan.
3. Klik **F1 tertinggi**: threshold presisi penuh **0.16221063848697995**, ditampilkan sebagai **0,1622**.

Pada threshold terpilih, validation menghasilkan precision **30,64%**, recall **61,61%**, F1 **0,4092**, TP **87.906**, dan FP **199.033**.

Threshold dipilih berdasarkan F1, bukan karena probabilitas 16,22% sudah terbukti layak secara operasional. Skor p=0,20 yang sebelumnya kelas 0 kini kelas 1; skor model tidak berubah. ROC-AUC/AP juga tidak berubah hanya karena threshold digeser. Angka F1 pada validation adalah hasil pemilihan, sehingga perlu dievaluasi pada test.

Slider presentasi hanya mengakses titik perbandingan hasil tersimpan, bukan mencari ulang threshold atau melakukan fit.

### Tab pemeriksaan kalibrasi

**Pesan utama:** skor probabilitas perlu diperiksa terhadap frekuensi kejadian aktual secara kelompok.

X pada reliability diagram adalah rata-rata prediksi; Y adalah proporsi delay aktual. Titik di atas diagonal berarti model meremehkan risiko. Klik satu titik untuk menampilkan jumlah observasi dan gap.

- Rata-rata probabilitas LR: **16,01%**.
- Proporsi delay aktual validation: **21,31%**.
- Gap: **5,31 poin persentase**.
- Kelompok skor 30–40% memiliki rata-rata prediksi **33,02%**, tetapi proporsi delay aktual **45,57%**.

Tampilkan rentang tetap dan kuantil bila waktu memungkinkan. Bin kosong tidak digambar sebagai kejadian nol. Kelompok kecil perlu dibaca bersama ukuran sampelnya.

Brier LR **0,16157**, lebih rendah dari pembanding probabilitas konstan train **0,17072**. Pembanding probabilitas konstan ini berbeda dari MB kelas keras 0. Brier dan log loss menilai kualitas probabilitas keseluruhan, bukan kalibrasi saja. Tahap ini **memeriksa**, belum memasang kalibrator atau memperbaiki skor.

Transisi: “Model dan threshold sekarang dikunci, baru kita membuka test.”

## 7. Evaluasi test dan perbandingan (1,5 menit)

**Pesan utama:** manfaat deteksi tetap terlihat pada periode baru, tetapi beban peringatan keliru tinggi.

Test berisi **455.675 penerbangan Jan–Agu 2023**, dengan **103.956** kasus terlambat. Model tetap hasil train 2019–2021; tidak dilatih ulang pada train+validation. Threshold tetap dari validation.

Klik tiga aturan keputusan. Ketiganya bukan tiga algoritma ML yang berbeda: MB adalah acuan, sementara dua LR memakai model dan probabilitas yang sama.

| Metode test | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| MB | 77,19% | Tidak terdefinisi | 0% | 0 |
| LR threshold 0,5 | 77,19% | 57,69% | 0,0289% | 0,00058 |
| LR threshold validation | 61,01% | 32,25% | 64,41% | 0,42981 |

Kembalikan pilihan ke **LR threshold 0,1622**. Tunjukkan confusion matrix:

- **66.962 TP**: keterlambatan terdeteksi.
- **36.994 FN**: keterlambatan terlewat.
- **140.673 FP**: peringatan keliru.
- **211.046 TN**: kelas 0 dikenali benar.

Dari sekitar 100 kasus terlambat, 64 ditemukan; dari sekitar 100 peringatan, 32 benar-benar terlambat. Kedua pernyataan berbeda: yang pertama recall, yang kedua precision.

F1 validation **0,4092**, F1 test **0,4298**; ROC-AUC test **0,6637** dan AP **0,3594**. Hasil mendukung manfaat pada periode ini, tetapi perbedaan antarperiode tidak diuji signifikansinya. Proporsi kelas juga berubah antarperiode.

Tidak ada slider tuning pada section test. Mengganti pilihan hanya memperlihatkan aturan yang sudah dievaluasi. Setelah test dibuka, jangan menyesuaikan model dari hasil ini lalu mengklaim evaluasi baru pada test yang sama tetap independen.

Transisi: “Kita sudah tahu hasilnya. Sekarang, pola apa yang dipelajari model dan apa yang belum bisa kita simpulkan?”

## 8. Interpretasi, kesimpulan, keterbatasan, dan lanjutan (2 menit)

### Pola fitur

Default tampilkan **jadwal keberangkatan**. Pasangan sin/cos dibaca bersama:

- Kontribusi skor tertinggi pada grid sekitar **18.15**, terendah **06.15**.
- Kalender: kontribusi bulan tertinggi **Juli**, terendah **Januari**; hari tertinggi **Sabtu**, terendah **Selasa**.
- Ini kontribusi komponen model dengan fitur lain tetap, bukan tingkat delay aktual atau pernyataan bahwa semua penerbangan pada waktu itu paling berisiko.

Jika membahas kategori, acuan adalah kategori paling sering di train: maskapai **WN**, asal/tujuan **ATL**. Selisih koefisien terhadap acuan lebih jelas daripada tanda bobot kategori mentah. Contoh asal **ASE vs ATL** memiliki odds ratio **2,8814**, dengan 1.556 observasi train untuk ASE. Ini bukan rasio probabilitas atau persentase delay aktual.

Untuk **durasi dan jarak**, efeknya bersyarat pada fitur lain. Per kenaikan satu skala train:

- Durasi +70,9588 menit: odds ratio **1,7986**.
- Jarak +582,6894 mil: odds ratio **0,5847**.

Keduanya saling berkaitan; jangan menyimpulkan penerbangan jauh menyebabkan risiko turun. Tidak ada ranking kepentingan global berdasarkan besar koefisien mentah. Empat indikator missing konstan nol pada train, sehingga koefisien nol tidak membuktikan missing tidak berkaitan dengan delay.

### Kesimpulan

Pindah ke tab **Kesimpulan** dan sampaikan:

> Pemilihan threshold berdasarkan validation meningkatkan deteksi delay pada test menjadi 64,41%. Namun, precision 32,25% dan banyaknya peringatan keliru membatasi manfaat operasional. Eksperimen ini memberi baseline yang terukur, bukan sistem operasi penerbangan final.

### Keterbatasan dan penelitian selanjutnya

Tab terakhir dapat diringkas menjadi tiga hal:

1. Bandingkan pembobotan kelas dan model lain seperti Random Forest, XGBoost, serta MLP. Studi ini belum membuktikan LR sebagai algoritma terbaik.
2. Kalibrasi probabilitas dengan data fit/evaluasi yang dipisahkan secara waktu. Diagnosis saat ini belum memperbaiki probabilitas.
3. Tambahkan analisis kesalahan per kelompok dan fitur historis yang tersedia sebelum prediksi. Cakupan data adalah sampel non-cancelled dan test hanya sampai Agustus 2023.

Tutup dengan menekankan bahwa hubungan fitur bukan bukti kausal, threshold belum memakai biaya operasional, dan evaluasi pengembangan lanjutan harus tetap menjaga pemisahan data.

## Jawaban singkat untuk pertanyaan yang mungkin muncul

**Mengapa cancelled dikeluarkan?** Target E1 adalah delay pada penerbangan yang tidak dibatalkan. Cancelled memiliki outcome berbeda dan banyak nilai target kosong. Raw tetap menyimpan semuanya untuk eksperimen pembatalan.

**Mengapa accuracy model terpilih lebih rendah?** Threshold yang lebih rendah menemukan lebih banyak delay sekaligus menambah FP. Kriteria pemilihan adalah F1 kelas 1, bukan accuracy.

**Apakah threshold 0,1622 berarti delay 16 menit?** Tidak. Threshold ini adalah probabilitas keputusan sekitar 16,22%; label aktual tetap memakai batas 15 menit.

**Mengapa tidak retrain ketika threshold berubah?** Bobot LR dan skor probabilitasnya tetap. Hanya aturan p>=threshold yang berubah. Tuning C atau class_weight akan memerlukan training ulang.

**Apakah model sudah terkalibrasi?** Belum; pemeriksaan menunjukkan probabilitas cenderung meremehkan risiko pada validation. Tidak ada fit kalibrator.

**Apakah semua 790 fitur memiliki efek yang signifikan?** Tidak dapat disimpulkan. Satu fitur memiliki satu koefisien, tetapi laporan tidak menghitung signifikansi atau interval kepercayaan. Empat indikator missing bahkan konstan pada train.

**Mengapa waktu tertentu menjadi puncak?** Itu puncak fungsi sin/cos yang dipelajari model, diperiksa pada grid 15 menit. Bukan bukti bahwa waktu tersebut menyebabkan delay atau memiliki tingkat delay empiris tertinggi.

**Mengapa versi library berbeda?** Training mencatat scikit-learn 1.8.0, evaluasi 1.7.2. Warning dicatat; identitas artefak dan reproduksi probabilitas validation diperiksa, dengan selisih maksimum 0. Pemeriksaan ini tidak menjadi jaminan kompatibilitas umum seluruh versi.

## Sumber angka dan materi

- [Laporan eksperimen E1 gabungan](classification/classification-model-train-report.MD)
- [Audit dataset raw](dataset_audit_results.json)
- [Evolusi dataset](dataset-evolution/README.md)
- [Catatan threshold, koefisien, intercept](LEARNING-NOTES.MD)
- [Threshold validation](classification/modelling/output/%233-LR-threshold/threshold-report.md)
- [Pemeriksaan kalibrasi](classification/modelling/output/%234-LR-calibration/calibration-report.md)
- [Evaluasi test](classification/modelling/output/%235-LR-test/test-report.md)
- [Interpretasi fitur](classification/modelling/output/%236-LR-interpretation/interpretation-report.md)

Presentasi menggunakan snapshot `presentation/data.js`. Jika eksperimen sumber berubah, data presentasi dan catatan perlu diperbarui secara sengaja; halaman tidak membaca dataset jutaan baris atau menjalankan ulang model ketika dibuka.

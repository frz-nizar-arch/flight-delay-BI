# Evolusi dataset: raw -> prepared -> model-ready

Dokumen ini mengikuti implementasi E1 pada proyek, bukan rancangan baru. Contoh nilai pada tabel bersifat ilustratif, bukan satu penerbangan yang sama.

- **Raw:** catatan asli; 3.000.000 baris dan 32 kolom.
- **Prepared:** hasil cleaning dan FE; 2.920.860 baris, **24 kolom**. Masih ada kategori teks, nilai bersatuan asli, label, dan metadata.
- **Model-ready:** data numerik akhir; **790 fitur pada X**, dengan label 0/1 pada **y terpisah**. Jumlah dan urutan baris mengikuti prepared untuk subset yang sama.

Baca [dataset-evolution.csv](dataset-evolution.csv) di spreadsheet untuk alur lengkap seluruh kolom raw. Baca [model-ready-columns.csv](model-ready-columns.csv) untuk daftar tepat 790 kolom dan posisi masing-masing di X. Kolom raw dapat muncul beberapa kali karena menghasilkan beberapa fitur.

## Perubahan setiap fitur

| Raw | Raw -> prepared: tindakan dan hasil kolom | Prepared -> ready: tindakan dan hasil kolom | Alasan |
| --- | --- | --- | --- |
| `AIRLINE_CODE` | Rapikan spasi/huruf; tetap `AIRLINE_CODE`. Contoh `UA`. | One-hot menjadi 18 kolom `category__AIRLINE_CODE_*`; contoh `category__AIRLINE_CODE_UA=1`. | Kategori menjadi angka tanpa memberi urutan palsu. |
| `ORIGIN` | Rapikan kode; tetap `ORIGIN`. Contoh `SFO`. | One-hot menjadi 379 kolom `category__ORIGIN_*`; contoh `category__ORIGIN_SFO=1`. | Model membedakan bandara asal. |
| `DEST` | Rapikan kode; tetap `DEST`. Contoh `ORD`. | One-hot menjadi 379 kolom `category__DEST_*`; contoh `category__DEST_ORD=1`. | Model membedakan bandara tujuan. |
| `FL_DATE` | Parse tanggal; FE menghasilkan `MONTH`, `DAY_OF_WEEK`, serta masing-masing `_SIN` dan `_COS`. Contoh 2022-01-03 -> bulan 1, hari 0 (Senin). | Empat kolom sin/cos diteruskan sebagai `cyclic__MONTH_SIN`, `cyclic__MONTH_COS`, `cyclic__DAY_OF_WEEK_SIN`, `cyclic__DAY_OF_WEEK_COS`. | Kalender bersifat berulang; akhir dan awal siklus tetap berdekatan. |
| `CRS_DEP_TIME` | Validasi HHMM; FE: `1530` -> `SCHEDULED_DEP_MINUTES=930` -> `_SIN=-0,793353`, `_COS=-0,608761`. | Dua kolom sin/cos diteruskan sebagai `cyclic__SCHEDULED_DEP_MINUTES_SIN` dan `_COS`. Angka 930 tidak masuk X secara langsung. | Mengubah jam menjadi ukuran yang benar dan menjaga kedekatan tengah malam. |
| `CRS_ARR_TIME` | Validasi HHMM; FE: `2400` -> `SCHEDULED_ARR_MINUTES=0` -> `_SIN=0`, `_COS=1`. | Dua kolom sin/cos diteruskan sebagai `cyclic__SCHEDULED_ARR_MINUTES_SIN` dan `_COS`. | Sama seperti jadwal keberangkatan; waktu tetap lokal tanpa konversi zona waktu. |
| `CRS_ELAPSED_TIME` | Konversi numerik; nilai invalid/<=0 menjadi NaN. Kolom tetap `CRS_ELAPSED_TIME` dalam menit. | Imputasi median train, lalu standardisasi menjadi `continuous__CRS_ELAPSED_TIME`. | Isi missing dan setarakan skala untuk optimasi serta regularisasi LR. |
| `DISTANCE` | Konversi numerik; nilai invalid/<=0 menjadi NaN. Kolom tetap `DISTANCE` dalam mil. | Imputasi median train, lalu standardisasi menjadi `continuous__DISTANCE`. | Sama seperti durasi; NaN tidak dibiarkan masuk LR. |
| Empat fitur: jadwal keberangkatan/kedatangan, durasi, jarak | FE: buat empat kolom `_MISSING`; 1 jika kosong, 0 jika tersedia. | Diteruskan sebagai `missing__<nama_fitur>_MISSING`. | Menyimpan informasi bahwa nilai awal kosong/tidak valid. |
| `DEP_DELAY` | Bentuk `DELAYED_15`: 1 jika >=15 menit, selain itu 0. Contoh 30 -> 1. | Disimpan di `y_{subset}.npy`, terpisah dari X. | Ini jawaban/target; memasukkannya sebagai fitur membocorkan jawaban. |
| `CANCELLED` | Filter: hanya 0 dipertahankan. Kolom tidak disimpan di prepared. | Tidak masuk ready. | Eksperimen ini memprediksi delay pada penerbangan non-cancelled. |
| Posisi record raw | Dibuat `SOURCE_ROW_NUMBER`; `FL_DATE` juga tetap disimpan sebagai metadata. | Keduanya tidak masuk X. | Pelacakan dan split waktu, bukan informasi untuk training. |

**Penting:** sin/cos dan indikator missing sudah dibuat di prepared. Saat menjadi ready, nilainya diteruskan; prefix `cyclic__` dan `missing__` hanya menunjukkan kelompok transformer. Prefix `category__` dan `continuous__` juga berasal dari nama kelompok transformer.

## Cleaning dan pembagian baris

1. Raw hanya dibaca. Pilih `CANCELLED=0`, `DEP_DELAY` numerik dan finite, tanggal valid dalam periode penelitian.
2. Hasil aktual: hanya 79.140 baris cancelled dikeluarkan; tersisa 2.920.860 baris. Baris cancelled tetap tersimpan di raw untuk eksperimen pembatalan E3. Diverted tidak otomatis dikeluarkan.
3. Delay negatif/ekstrem dipertahankan jika valid. Skrip tidak menghapus duplikasi karena audit sebelumnya tidak menemukan kandidat duplikat.
4. Rapikan kategori; validasi jam; ubah durasi/jarak invalid menjadi missing. Durasi positif di bawah 10 menit tetap dipertahankan untuk ditinjau.
5. Buat fitur, pisahkan menurut tahun, lalu urutkan setiap subset berdasarkan tanggal, menit jadwal keberangkatan lokal, dan nomor record sumber.

| Subset | Periode | Baris prepared dan ready |
| --- | --- | ---: |
| Train | 2019-2021 | 1.795.773 |
| Validation | 2022 | 669.412 |
| Test | Januari-Agustus 2023 | 455.675 |

**Encoder, median, mean, dan skala dipelajari hanya dari train.** Aturan tersebut diterapkan ke validation/test agar informasi periode evaluasi tidak memengaruhi preprocessing. Raw memiliki 380 bandara asal/tujuan, tetapi train masing-masing memiliki 379; karena itu one-hot masing-masing berjumlah 379 kolom. Kategori baru di validation/test menghasilkan semua nol dalam kelompok terkait, bukan kolom tambahan.

## Bentuk kolom prepared dan ready

Prepared memiliki 24 kolom, dengan urutan asli:

```text
 1. SOURCE_ROW_NUMBER
 2. FL_DATE
 3. AIRLINE_CODE
 4. ORIGIN
 5. DEST
 6. MONTH
 7. DAY_OF_WEEK
 8. SCHEDULED_DEP_MINUTES
 9. SCHEDULED_ARR_MINUTES
10. CRS_ELAPSED_TIME
11. DISTANCE
12. DELAYED_15
13. MONTH_SIN
14. MONTH_COS
15. DAY_OF_WEEK_SIN
16. DAY_OF_WEEK_COS
17. SCHEDULED_DEP_MINUTES_SIN
18. SCHEDULED_DEP_MINUTES_COS
19. SCHEDULED_ARR_MINUTES_SIN
20. SCHEDULED_ARR_MINUTES_COS
21. SCHEDULED_DEP_MINUTES_MISSING
22. SCHEDULED_ARR_MINUTES_MISSING
23. CRS_ELAPSED_TIME_MISSING
24. DISTANCE_MISSING
```

| Isi X model-ready | Jumlah kolom |
| --- | ---: |
| One-hot: 18 maskapai + 379 bandara asal + 379 tujuan | 776 |
| Durasi dan jarak terstandardisasi | 2 |
| Sin/cos: bulan, hari dalam minggu, jadwal berangkat, jadwal tiba | 8 |
| Indikator missing | 4 |
| **Total fitur X** | **790** |

Di prepared, `MONTH`, `DAY_OF_WEEK`, `SCHEDULED_DEP_MINUTES`, dan `SCHEDULED_ARR_MINUTES` tetap ada untuk audit. X hanya memakai bentuk sin/cos dari keempatnya. `FL_DATE` dan `SOURCE_ROW_NUMBER` hanya metadata; `DELAYED_15` menjadi y.

## Contoh teknik dalam angka

- **One-hot:** maskapai UA -> kolom UA bernilai 1; kolom maskapai lainnya 0. Bukan mengubah UA menjadi kode urutan seperti 1, 2, 3.
- **Sin/cos:** sudut = `2 * pi * (nilai-offset) / periode`. Periode: bulan 12, hari 7, jadwal 1440 menit; offset bulan 1, lainnya 0. Jadwal missing menggunakan pasangan (0,0) dan indikator missing=1.
- **Imputasi median:** nilai kosong durasi diisi 125 menit; jarak diisi 648 mil, sesuai median train.
- **Contoh hasil standardisasi:** durasi 125 menit menjadi sekitar -0,230636; jarak 648 mil menjadi sekitar -0,264984. Keduanya hanya contoh nilai fitur, bukan satu penerbangan yang sama.
- **Standardisasi:** `z = (nilai setelah imputasi - mean_train) / scale_train`. Durasi memakai mean 141.365645 dan skala 70.958818; jarak memakai mean 802.403122 dan skala 582.689419. Hasilnya dapat negatif dan tidak lagi bersatuan menit/mil.

Pada hasil E1 saat ini, fitur dasar setelah filter/cleaning tidak memiliki missing. Mekanisme imputasi dan indikator tetap tersedia. Sin/cos, one-hot, dan indikator missing tidak distandardisasi lagi.

## Kolom raw yang tidak diteruskan

- Identitas tambahan: `AIRLINE`, `AIRLINE_DOT`, `DOT_CODE`, `ORIGIN_CITY`, `DEST_CITY`; baseline memakai kode maskapai/bandara.
- `FL_NUMBER`: belum digunakan pada baseline.
- Informasi setelah kejadian: `DEP_TIME`, `TAXI_OUT`, `WHEELS_OFF`, `WHEELS_ON`, `TAXI_IN`, `ARR_TIME`, `ARR_DELAY`, `CANCELLATION_CODE`, `DIVERTED`, `ELAPSED_TIME`, `AIR_TIME`, serta kelima `DELAY_DUE_*`. Tidak dipakai untuk prediksi sebelum berangkat karena dapat membocorkan informasi hasil kejadian.

## Lokasi dan pemakaian

| Tahap | Lokasi dari root proyek |
| --- | --- |
| Raw | `flights_sample_3m.csv` |
| Prepared | `classification/datasets/prepared/{train,validation,test}.csv` |
| Ready: fitur | `classification/datasets/model-ready/X_{train,validation,test}.npz` |
| Ready: label | `classification/datasets/model-ready/y_{train,validation,test}.npy` |
| Preview ready yang bisa dibuka di spreadsheet | `classification/outputs/model-ready-preview/{train,validation,test}_first_100.csv` |

NPZ berisi matriks sparse: nilai nol tidak disimpan satu per satu. Nama dan urutan fitur merujuk ke kontrak fitur; daftar lengkapnya disalin ke CSV inventaris dokumen ini. Preview CSV menambahkan `DATASET_ROW` dan `DELAYED_15` untuk dibaca manusia; kedua kolom tambahan tersebut bukan bagian dari 790 fitur X.

**LR** memakai X dan y train; **Majority Baseline (MB)** hanya memakai y train untuk memilih kelas paling sering, kemudian dievaluasi pada y validation. MB tidak memakai 790 fitur tersebut.

Sumber: [skrip preprocessing](../classification/e1-data-preparation.py), [kontrak fitur](../classification/outputs/feature_contract.json), dan [ringkasan preprocessing](../classification/outputs/preprocessing_summary.json). CSV memakai UTF-8 dengan BOM dan pemisah koma; bila spreadsheet belum memisahkan kolom, impor dengan separator koma. Pembagian FE/preprocessing bisa tumpang tindih; dokumen ini menandai ekstraksi fitur sebagai FE dan encoding/imputasi/scaling sebagai preprocessing akhir.

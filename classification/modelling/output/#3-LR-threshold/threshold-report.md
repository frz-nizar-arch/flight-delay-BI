# Analisis threshold Logistic Regression - E1

Dibuat (UTC): 2027-01-01T04:09:25.021764+00:00

## Metode

Input adalah y_true dan probability_class_1 yang tersimpan dari evaluasi LR pada validation tahun 2022. Tidak ada training ulang, perubahan koefisien, atau fit ulang preprocessing. Data test tidak dibaca.

Target DELAYED_15=1 berarti departure delay minimal 15 menit; label 0 berarti kurang dari 15 menit, termasuk tepat waktu dan lebih awal. Populasi bersyarat pada penerbangan non-cancelled.

Aturan keputusan: probability_class_1 >= threshold menghasilkan kelas 1. Ambang 15 menit menentukan label aktual; threshold probabilitas menentukan keputusan model.

Kriteria ditetapkan sebelum analisis: pilih F1 kelas 1 tertinggi pada validation dari seluruh skor probabilitas unik. Jika F1 seri, pilih threshold tertinggi sehingga jumlah peringatan lebih sedikit. Pemilihan ini belum memakai biaya operasional atau kebutuhan minimum recall.

Jumlah validation: 669,412; kelas 1: 142,683; kelas 0: 526,729.
Jumlah kandidat skor unik: 599,622.
**Threshold terpilih: 0.16221063848697995.** Nilai presisi penuh disimpan pada selected-threshold.json.

## Perbandingan keputusan pada validation

| Metode | Accuracy | Precision | Recall | F1 | TP | FP | FN | Peringatan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority Baseline | 0.786853 | 0.000000 | 0.000000 | 0.000000 | 0 | 0 | 142,683 | 0 |
| LR threshold 0,5 | 0.786847 | 0.462963 | 0.000175 | 0.000350 | 25 | 29 | 142,658 | 54 |
| LR threshold terpilih | 0.620846 | 0.306358 | 0.616093 | 0.409225 | 87,906 | 199,033 | 54,777 | 286,939 |

## Beberapa threshold pembanding

| Threshold | Precision | Recall | F1 | TP | FP | FN | Peringatan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.10 | 0.245115 | 0.875612 | 0.383011 | 124,935 | 384,765 | 17,748 | 509,700 |
| 0.15 | 0.293427 | 0.668832 | 0.407901 | 95,431 | 229,798 | 47,252 | 325,229 |
| 0.20 | 0.348063 | 0.453656 | 0.393906 | 64,729 | 121,240 | 77,954 | 185,969 |
| 0.25 | 0.413166 | 0.248971 | 0.310711 | 35,524 | 50,456 | 107,159 | 85,980 |
| 0.30 | 0.456919 | 0.092989 | 0.154530 | 13,268 | 15,770 | 129,415 | 29,038 |
| 0.40 | 0.475685 | 0.005964 | 0.011781 | 851 | 938 | 141,832 | 1,789 |
| 0.50 | 0.462963 | 0.000175 | 0.000350 | 25 | 29 | 142,658 | 54 |

![Metrik dan beban peringatan terhadap threshold](threshold-curves.png)

CSV memuat threshold 0,00 sampai 1,00 dengan langkah 0,01, ditambah threshold terpilih. Kurva memakai titik-titik tersebut; pemilihan F1 menggunakan seluruh skor unik, bukan hanya grid grafik.

## Interpretasi

Dibanding threshold 0,5, perubahan TP adalah +87,881, perubahan FP +199,004 dan perubahan FN -87,881.
Pada threshold terpilih, 286,939 penerbangan (42.86%) mendapat peringatan. Sebanyak 87,906 adalah keterlambatan yang terdeteksi dan 199,033 adalah peringatan keliru.

Precision tanpa prediksi positif tidak terdefinisi; untuk tabel/grafik ditampilkan sebagai 0 dan diberi precision_defined=false pada CSV/JSON. Baris confusion matrix adalah aktual [0,1], kolom adalah prediksi [0,1].

Metrik pemeringkatan dihitung sekali dari probabilitas yang sama dan tidak berubah hanya karena pemilihan threshold:

- roc_auc: 0.661688
- average_precision: 0.342054
- pr_auc_trapezoid: 0.342042

F1 terpilih adalah hasil tuning pada validation, sehingga belum merupakan estimasi akhir performa pada data baru. Evaluasi test dilakukan terpisah setelah model dan threshold dikunci; jangan memilih threshold ulang dari hasil test.

## Artefak dan reproduksibilitas

- threshold-metrics.csv: metrik, TN/FP/FN/TP, jumlah/proporsi peringatan, dan penanda threshold terpilih.
- threshold-curves.png: precision/recall/F1 dan jumlah peringatan terhadap threshold.
- threshold-results.json: hasil lengkap, aturan pemilihan, versi, dan identitas input.
- selected-threshold.json: aturan keputusan dengan threshold presisi penuh untuk evaluasi test berikutnya.
- threshold-report.md: laporan ini.

- Input predictions: `logistic-regression-validation-predictions.npz`; SHA-256 `34a73c979b01d0962d280b091ad9d13aea4710d487f9a32c973c4cb2205598d4`.
- Input training_metadata: `logistic-regression-results.json`; SHA-256 `8ba258034e5b33b19caf26d3131c3f5923569eb23869058a4d68ddb2af3a7721`.

Rerun memperbarui lima file hasil analisis pada folder #3-LR-threshold.

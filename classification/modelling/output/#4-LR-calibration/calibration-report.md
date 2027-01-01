# Pemeriksaan kalibrasi probabilitas Logistic Regression - E1

Dibuat (UTC): 2027-01-01T06:08:54.098466+00:00

## Tujuan dan input

Memeriksa apakah rata-rata probabilitas LR sesuai dengan proporsi delay aktual dalam kelompok penerbangan pada validation 2022. Target kelas 1 adalah departure delay minimal 15 menit pada populasi non-cancelled.

Input berasal dari probability_class_1 dan y_true yang tersimpan pada evaluasi LR. Pasangan arsip prediksi dan metadata diperiksa dengan aturan yang sama seperti analisis threshold. Tidak ada fit kalibrator, training ulang, perubahan threshold, atau pembacaan test.

Baris validation: 669,412; label 1: 142,683; label 0: 526,729.

## Ringkasan probabilitas

| Ukuran | LR | Probabilitas konstan dari train |
| --- | ---: | ---: |
| Rata-rata prediksi | 16.0061% | 15.8369% |
| Proporsi delay aktual validation | 21.3147% | 21.3147% |
| Aktual dikurangi prediksi (poin persentase) | +5.3086 | +5.4778 |
| Brier score | 0.161570 | 0.170716 |
| Log loss | 0.500966 | 0.528457 |

Pembanding konstan memprediksi probabilitas label 1 sebesar proporsi label 1 pada train untuk setiap penerbangan validation. Nilainya dipelajari dari train, bukan validation. Ini berbeda dari Majority Baseline sebelumnya yang selalu memberikan kelas keras 0.

Brier score = rata-rata (probabilitas - label aktual)^2; 0 adalah terbaik. Log loss juga lebih kecil lebih baik. Keduanya mengukur kualitas probabilitas keseluruhan, mencakup lebih dari kalibrasi saja; angka yang lebih rendah belum cukup untuk menyatakan model terkalibrasi dengan baik.

## Reliability diagram

![Reliability diagram dan jumlah observasi](calibration-reliability.png)

Sumbu X adalah rata-rata prediksi dalam bin; sumbu Y adalah proporsi label 1 aktual. Titik di atas diagonal berarti risiko diremehkan; di bawah diagonal berarti risiko dilebihkan. Bin kosong tidak ditampilkan sebagai titik nol. Titik-titik dihubungkan untuk membantu pembacaan, bukan kurva kalibrasi kontinu.

## Kelompok uniform

Rentang tetap selebar 10 poin persentase.

| Rentang probabilitas | Jumlah | Rata-rata prediksi | Delay aktual | Aktual - prediksi (poin persentase) |
| --- | ---: | ---: | ---: | ---: |
| [0.00%, 10.00%) | 159,712 | 7.8301% | 11.1125% | +3.2824 |
| [10.00%, 20.00%) | 323,731 | 14.5303% | 18.5975% | +4.0673 |
| [20.00%, 30.00%) | 156,931 | 24.1077% | 32.7921% | +8.6845 |
| [30.00%, 40.00%) | 27,249 | 33.0154% | 45.5686% | +12.5532 |
| [40.00%, 50.00%) | 1,735 | 42.9534% | 47.6081% | +4.6547 |
| [50.00%, 60.00%) | 54 | 51.6483% | 46.2963% | -5.3520 |
| [60.00%, 70.00%) | 0 | tidak tersedia | tidak tersedia | tidak tersedia |
| [70.00%, 80.00%) | 0 | tidak tersedia | tidak tersedia | tidak tersedia |
| [80.00%, 90.00%) | 0 | tidak tersedia | tidak tersedia | tidak tersedia |
| [90.00%, 100.00%] | 0 | tidak tersedia | tidak tersedia | tidak tersedia |

Bin terisi: 6/10. ECE: 0.053095; gap absolut maksimum per bin: 0.125532.

## Kelompok quantile

Batas kuantil untuk jumlah observasi kurang lebih seimbang.

| Rentang probabilitas | Jumlah | Rata-rata prediksi | Delay aktual | Aktual - prediksi (poin persentase) |
| --- | ---: | ---: | ---: | ---: |
| [0.00%, 7.63%) | 66,942 | 6.4153% | 10.0221% | +3.6068 |
| [7.63%, 9.37%) | 66,941 | 8.5276% | 11.6924% | +3.1648 |
| [9.37%, 11.01%) | 66,941 | 10.1877% | 13.1354% | +2.9477 |
| [11.01%, 12.77%) | 66,941 | 11.8780% | 15.3000% | +3.4220 |
| [12.77%, 14.71%) | 66,941 | 13.7224% | 17.6842% | +3.9618 |
| [14.71%, 16.86%) | 66,941 | 15.7643% | 20.1073% | +4.3430 |
| [16.86%, 19.38%) | 66,941 | 18.0860% | 22.9411% | +4.8551 |
| [19.38%, 22.37%) | 66,941 | 20.8341% | 26.7355% | +5.9014 |
| [22.37%, 26.33%) | 66,941 | 24.2051% | 32.8946% | +8.6895 |
| [26.33%, 100.00%] | 66,942 | 30.4399% | 42.6339% | +12.1940 |

Bin terisi: 10/10. ECE: 0.053086; gap absolut maksimum per bin: 0.121940.

## Interpretasi dan batasan

LR meremehkan risiko secara agregat, dengan gap aktual dikurangi prediksi sebesar +5.3086 poin persentase. Rata-rata agregat yang sesuai tetap tidak menjamin kesesuaian pada setiap kelompok skor.
Selisih Brier LR dikurangi pembanding konstan adalah -0.009146; nilai negatif berarti Brier LR lebih rendah pada validation ini.

ECE adalah rata-rata gap absolut per bin yang dibobot dengan jumlah observasi. ECE dan gap maksimum bergantung pada batas serta jumlah bin; tidak ada label otomatis baik/buruk dari satu ambang ECE. Dua strategi ditampilkan untuk membantu memeriksa sensitivitas pengelompokan.
Tanda * menunjukkan bin berisi kurang dari 50 observasi. Ini penanda deskriptif, bukan uji signifikansi atau interval kepercayaan. Bin kecil dan gap maksimum perlu dibaca bersama jumlah observasinya.
Rentang memakai batas kiri inklusif dan kanan eksklusif, kecuali bin terakhir mencakup 1. Batas kuantil yang berulang digabung; skor yang sama tidak dibagi ke kelompok berbeda, sehingga jumlah bin terisi dan jumlah observasi per bin bisa tidak seimbang. Batas tepat tersedia di CSV.
Pemeriksaan ini hanya diagnostik pada validation. Jika nantinya memasang kalibrator, data untuk mempelajari dan mengevaluasi kalibrator perlu dipisahkan secara waktu; test tetap untuk evaluasi akhir. Mengubah threshold keputusan tidak mengubah probabilitas atau kalibrasi yang diperiksa di sini.

## Artefak dan reproduksibilitas

- calibration-bins-uniform.csv: kelompok rentang tetap, termasuk bin kosong.
- calibration-bins-quantile.csv: kelompok berdasarkan kuantil skor.
- calibration-metrics.csv: ringkasan LR dan pembanding probabilitas konstan train.
- calibration-reliability.png: reliability diagram dan histogram untuk kedua strategi.
- calibration-results.json: hasil lengkap, aturan binning, versi, dan hash input.
- calibration-report.md: laporan ini.

- Input predictions: `logistic-regression-validation-predictions.npz`; SHA-256 `34a73c979b01d0962d280b091ad9d13aea4710d487f9a32c973c4cb2205598d4`.
- Input training_metadata: `logistic-regression-results.json`; SHA-256 `8ba258034e5b33b19caf26d3131c3f5923569eb23869058a4d68ddb2af3a7721`.

Rerun memperbarui enam file hasil pada folder #4-LR-calibration.

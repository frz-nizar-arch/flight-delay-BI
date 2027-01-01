# Catatan Belajar: Threshold dan Koefisien Logistic Regression

Catatan ini merangkum dua pertanyaan terakhir tentang eksperimen E1: prediksi keterlambatan keberangkatan minimal 15 menit.

## 1. Apa itu threshold dan koefisien LR? Mengapa tuning threshold tidak perlu retrain, dan apa inputnya?

Pertanyaan:

> Saya belum paham tentang threshold dan koefisien LR. Yang sudah saya pelajari, tuning parameter memerlukan retrain. Mengapa tuning threshold ini tidak perlu retrain, dan apa saja inputnya?

### Threshold: batas untuk menentukan kelas

LR terlebih dahulu menghasilkan skor probabilitas kelas terlambat. Threshold mengubah skor tersebut menjadi keputusan:

```text
Probabilitas >= threshold -> kelas 1: delay >=15 menit
Probabilitas < threshold  -> kelas 0: delay <15 menit
```

Contoh ilustratif:

| Penerbangan | Probabilitas dari LR | Keputusan pada threshold 0,50 | Keputusan pada threshold 0,1622 |
| --- | ---: | --- | --- |
| A | 0,10 | Kelas 0 | Kelas 0 |
| B | 0,20 | Kelas 0 | Kelas 1 |
| C | 0,40 | Kelas 0 | Kelas 1 |

Probabilitas tetap sama, sedangkan keputusan akhirnya dapat berubah. Menurunkan threshold memperluas jumlah penerbangan yang mendapat peringatan; jumlah deteksi dan peringatan keliru perlu dinilai bersama.

**Batas 15 menit dan threshold probabilitas berbeda:** 15 menit menentukan label aktual dari `DEP_DELAY`; threshold probabilitas menentukan keputusan model berdasarkan skornya.

### Koefisien: bobot fitur yang dipelajari saat training

Koefisien adalah bobot untuk setiap fitur. LR mempelajarinya dari pasangan fitur `X_train` dan label `y_train` ketika `fit()` dijalankan.

```text
Fitur penerbangan
    -> dikalikan dengan koefisien masing-masing
    -> dijumlahkan dan ditambah intercept
    -> diubah menjadi probabilitas
    -> dibandingkan dengan threshold
    -> keputusan kelas 0 atau 1
```

Pada LR biner ini, koefisien positif meningkatkan skor menuju kelas terlambat; koefisien negatif menurunkannya, dengan fitur lain tetap. Koefisien bekerja pada skala fitur hasil preprocessing dan pada skor log-odds, sehingga bukan perubahan probabilitas secara langsung atau bukti sebab-akibat.

Model proyek memiliki **790 koefisien**, satu untuk setiap fitur, serta satu **intercept**, yaitu konstanta model.

Angka 790 berasal dari jumlah kolom fitur pada X setelah preprocessing:

| Kelompok fitur | Jumlah kolom/koefisien |
| --- | ---: |
| One-hot maskapai (`AIRLINE_CODE`) | 18 |
| One-hot bandara asal (`ORIGIN`) | 379 |
| One-hot bandara tujuan (`DEST`) | 379 |
| Durasi terjadwal dan jarak | 2 |
| Sin/cos bulan, hari dalam minggu, jadwal keberangkatan dan kedatangan | 8 |
| Indikator missing | 4 |
| **Total fitur dan koefisien** | **790** |

Setiap kolom memiliki satu bobot, termasuk setiap kolom hasil one-hot. Sebagai contoh, `category__AIRLINE_CODE_UA` dan `category__AIRLINE_CODE_AA` memiliki koefisien masing-masing. Jumlah kategori bandara mengikuti hasil fit encoder pada train, yaitu 379 asal dan 379 tujuan.

```python
X_train.shape           # (1795773, 790): 790 fitur
model.coef_.shape       # (1, 790): satu koefisien per fitur
model.intercept_.shape  # (1,): satu konstanta terpisah
```

Dengan demikian, model mempelajari **790 koefisien + 1 intercept = 791 parameter**. Rincian fitur mengacu pada [kontrak fitur proyek](classification/outputs/feature_contract.json).

### Konstanta atau intercept: titik awal skor model

Konstanta, disebut juga **intercept** dan biasanya ditulis `b`, adalah satu angka yang ditambahkan ke jumlah perkalian fitur dengan koefisiennya:

```text
z = b + (w1 * x1) + (w2 * x2) + ... + (w790 * x790)
p = 1 / (1 + exp(-z))
```

- `x`: nilai fitur setelah preprocessing.
- `w`: koefisien atau bobot masing-masing fitur.
- `b`: konstanta atau intercept.
- `z`: skor log-odds sebelum diubah menjadi probabilitas.
- `p`: probabilitas kelas 1 menurut model, yang kemudian dibandingkan dengan threshold.

Intercept memberi model kebebasan menentukan titik awal skor; skor tidak harus nol ketika seluruh kontribusi fitur berjumlah nol. Nilainya **dipelajari bersama koefisien saat `fit()`**, bukan diatur menggunakan hasil tuning threshold.

Contoh ilustratif, bukan nilai koefisien model proyek:

| Keadaan | Perhitungan skor | Probabilitas setelah sigmoid |
| --- | --- | ---: |
| Intercept `b=-1`; jumlah kontribusi fitur `0` | `z=-1+0=-1` | Sekitar 26,89% |
| Intercept `b=-1`; jumlah kontribusi fitur `2` | `z=-1+2=1` | Sekitar 73,11% |

Intercept bukan angka probabilitas secara langsung. Jika semua input X bernilai nol, probabilitasnya adalah `sigmoid(b)`. Titik nol ini merujuk pada **fitur setelah preprocessing**, sehingga belum tentu mewakili penerbangan nyata dan bukan otomatis tingkat keterlambatan rata-rata dataset.

Kode untuk mengambil intercept dari model terlatih:

```python
# Nilai ini sudah dipelajari saat model.fit(...).
intercept = model.intercept_[0]
print(f"Intercept: {intercept:+.6f}")
```

| Komponen | Fungsi | Cara ditentukan |
| --- | --- | --- |
| Koefisien `w` | Memberi bobot pada setiap fitur. | Dipelajari saat training. |
| Konstanta/intercept `b` | Menentukan titik awal skor sebelum kontribusi fitur ditambahkan. | Dipelajari saat training bersama koefisien. |
| Threshold | Mengubah probabilitas menjadi keputusan kelas 0/1. | Pada eksperimen ini dipilih dari F1 validation. |

Saat tuning threshold pada proyek ini, **koefisien dan intercept tetap sama**. Keduanya tidak diubah atau dipelajari ulang.

### Mengapa tidak perlu retrain?

Tuning berarti memilih pengaturan yang sesuai. Kebutuhan retraining bergantung pada pengaturan yang diubah:

| Pengaturan | Perlu retrain? | Alasan |
| --- | --- | --- |
| Hyperparameter LR, misalnya kekuatan regularisasi `C` | Ya | Mengubah cara model mempelajari koefisien. |
| Threshold pada prosedur eksperimen ini | Tidak | Hanya mengubah batas keputusan atas probabilitas yang sudah dihasilkan. |

Pada analisis threshold proyek, koefisien dan probabilitas LR tetap. Tidak ada training ulang atau fit ulang preprocessing.

### Input dan hasil tuning threshold

Secara perhitungan, terdapat dua input utama:

| Input | Contoh ilustratif | Fungsi |
| --- | --- | --- |
| Probabilitas LR pada validation | `[0.10, 0.20, 0.40]` | Dibandingkan dengan kandidat threshold untuk menghasilkan prediksi. |
| Label aktual validation (`y_true`) | `[0, 1, 0]` | Menilai prediksi dan menghitung precision, recall, serta F1. |

Sumber proyek:

```text
classification/modelling/output/#2-LR-train/
  logistic-regression-validation-predictions.npz
  logistic-regression-results.json
```

Arsip NPZ berisi `probability_class_1`, `y_true`, `y_pred`, dan `dataset_row`. Dua input perhitungan utamanya adalah probabilitas dan label aktual; kolom lain serta metadata JSON digunakan untuk memeriksa kecocokan sumber.

```text
Probabilitas tersimpan + label aktual validation
    -> coba seluruh threshold dari skor probabilitas unik
    -> hitung F1 kelas 1
    -> pilih F1 tertinggi
    -> jika seri, pilih threshold tertinggi
```

Hasil pada validation 2022:

| Metrik | Threshold awal 0,5 | Threshold terpilih |
| --- | ---: | ---: |
| Threshold | 0,5 | 0,16221063848697995 |
| Precision | 46,30% | 30,64% |
| Recall | 0,0175% | 61,61% |
| F1 | 0,000350 | 0,409225 |

Threshold terpilih meningkatkan deteksi keterlambatan sekaligus menambah peringatan keliru. Angka ini dipilih menggunakan validation; evaluasi akhir dilakukan pada test dengan threshold yang sudah dikunci.

Nilai presisi penuh disimpan di:

```text
classification/modelling/output/#3-LR-threshold/selected-threshold.json
```

## 2. Seperti apa code snippet untuk koefisien LR?

Pertanyaan:

> Untuk koefisien, saya ingin melihat code snippet-nya.

Contoh berikut mengikuti konfigurasi training proyek. Variabel `X_train`, `y_train`, `X_validation`, dan `feature_names` diasumsikan sudah dimuat; snippet ini bukan script mandiri.

```python
from sklearn.linear_model import LogisticRegression

model = LogisticRegression(
    solver="lbfgs",
    C=1.0,
    class_weight=None,
    max_iter=1000,
    tol=0.0001,
    random_state=42
)

# Training: model mempelajari koefisien di sini.
model.fit(X_train, y_train)

# Bobot untuk setiap fitur; panjangnya 790 pada proyek ini.
coefficients = model.coef_[0]

# Konstanta model.
intercept = model.intercept_[0]

# Nama fitur harus mengikuti urutan kolom X_train.
for name, coefficient in zip(feature_names, coefficients):
    print(f"{name}: {coefficient:+.6f}")
```

Koefisien tidak ditentukan satu per satu oleh peneliti. Solver mengoptimalkannya saat `fit()` untuk mempelajari hubungan fitur dengan label, dengan mempertimbangkan regularisasi.

### Menggunakan koefisien untuk menghasilkan prediksi

```python
# Perkalian matriks: jumlahkan nilai fitur * bobot, lalu tambah konstanta.
# Hasil ini adalah skor log-odds, belum probabilitas.
score = X_validation @ coefficients + intercept

# predict_proba() menggunakan koefisien dan transformasi sigmoid
# untuk menghasilkan probabilitas. [:, 1] mengambil kelas 1.
probability = model.predict_proba(X_validation)[:, 1]

# Aturan keputusan menggunakan threshold terpilih.
threshold = 0.16221063848697995
prediction = (probability >= threshold).astype(int)
```

Baris `score` hanya memperlihatkan perhitungan internal secara konsep. `predict_proba()` menghitungnya sendiri, sehingga tidak perlu menerima variabel `score` sebagai input.

| Bagian kode | Peran |
| --- | --- |
| `model.fit(X_train, y_train)` | Mempelajari koefisien dan intercept. |
| `model.coef_[0]` | Mengambil 790 koefisien model biner. |
| `model.intercept_[0]` | Mengambil konstanta model. |
| `model.predict_proba(X_validation)[:, 1]` | Memakai model terlatih untuk menghasilkan probabilitas kelas terlambat. |
| `probability >= threshold` | Mengubah probabilitas menjadi keputusan 0/1. |

Dalam analisis threshold yang sudah dilakukan, probabilitas diambil dari arsip NPZ. Baris `fit()` dan `predict_proba()` tidak dijalankan lagi.

## Referensi implementasi proyek

- [Training Logistic Regression](classification/modelling/logistic-regression-train.py)
- [Analisis threshold](classification/modelling/logistic-regression-threshold.py)
- [Panduan analisis threshold](classification/modelling/threshold-analysis-guide.md)

Catatan ini hanya dokumentasi pembelajaran; penulisannya tidak menjalankan training atau analisis ulang.

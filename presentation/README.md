# Presentasi E1 — Flight Delay Classification

Buka **[index.html](index.html)** langsung di browser. Presentasi berjalan offline tanpa server, build, atau dependency eksternal.

Presenter: **Linda Sofiana — 25.51.1762** dan **M. Nizar Farizi — 25.51.1805**.

Catatan narasi dan petunjuk demonstrasi berada terpisah di **[PRESENTER-NOTES.md](../PRESENTER-NOTES.md)** pada root.

## Menggunakan

- Klik delapan section pada navigasi bawah atau gunakan keyboard `←` / `→`.
- Angka `1`–`8` melompat ke section; `F` meminta fullscreen, Escape keluar.
- Tab di dalam section membuka konten tambahan; panah keyboard pada tab berpindah tab.
- Grafik menyediakan informasi pada hover/fokus. Titik kalibrasi dapat diklik atau diaktifkan dengan Enter.
- Slider pada intro menjelaskan label aktual. Slider threshold hanya memakai metrik validation tersimpan.
- Tombol cetak membuat handout landscape delapan section, memakai tab aktif pada setiap section. Simpan sebagai PDF melalui dialog browser jika diinginkan.

## Isi folder

| File | Fungsi |
| --- | --- |
| `index.html` | Delapan section presentasi. |
| `styles.css` | Tata letak, tema, responsif, reduced motion, dan cetak. |
| `app.js` | Navigasi, diagram, grafik SVG, dan interaksi. |
| `data.js` | Snapshot angka dari artefak penelitian yang sudah dijalankan. |
| `data-sources.json` | Daftar sumber dan SHA-256 untuk menelusuri snapshot data. |
| `assets/fonts/` | Font Barlow / Barlow Condensed lokal untuk penggunaan offline. |
| `assets/favicon.svg` | Ikon presentasi. |

Font Barlow dan Barlow Condensed disertakan bersama lisensi SIL Open Font License pada `assets/fonts/*-OFL.txt`.

Untuk memindahkan presentasi, salin seluruh folder ini dan `PRESENTER-NOTES.md`. Agar tautan ke laporan dan catatan tetap bekerja pada perangkat lain, pertahankan struktur relatif proyek. Presentasi sendiri tidak bergantung pada berkas dataset mentah, matriks training, backend, internet, atau laporan Markdown saat dijalankan.

## Batas interpretasi

Data diambil dari hasil eksperimen E1, bukan hasil simulasi yang dibuat untuk menaikkan metrik. Hanya contoh waktu keberangkatan dan contoh skor sederhana yang bersifat ilustratif, dan keduanya diberi label. Tidak ada retraining, fit kalibrator, tuning test, atau prediksi baru saat mengubah kontrol.

Grafik pola siklik adalah kontribusi log-odds dalam LR, bukan tingkat delay aktual. Kontras kategori memakai acuan eksplisit dari train; odds ratio bukan rasio probabilitas. Seluruh hasil test tetap memakai threshold yang dipilih pada validation.

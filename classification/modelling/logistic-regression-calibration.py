"""Periksa kalibrasi probabilitas LR pada validation tanpa fit kalibrator.

Jalankan dari root: python classification/modelling/logistic-regression-calibration.py
Input: probabilitas validation dan metadata training pada output/#2-LR-train.
Output: output/#4-LR-calibration. Tidak membaca test atau mengubah threshold.
"""

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

try:
    import numpy as np
    import sklearn
    from sklearn.metrics import log_loss
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError as exc:
    raise SystemExit(
        "Dependensi belum tersedia. Dari root proyek, jalankan: "
        "python -m pip install -r classification/modelling/requirements.txt"
    ) from exc


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "output" / "#2-LR-train"
PREDICTIONS = SOURCE / "logistic-regression-validation-predictions.npz"
METADATA = SOURCE / "logistic-regression-results.json"
OUTPUT = ROOT / "output" / "#4-LR-calibration"
N_BINS = 10
LOW_COUNT = 50

# Gunakan pemeriksaan input yang sama dengan analisis threshold.
# run_name ini tidak menjalankan blok __main__ atau analisis threshold.
HELPERS = runpy.run_path(
    str(ROOT / "logistic-regression-threshold.py"), run_name="threshold_input_helpers"
)


def probability_metrics(y, probability):
    HELPERS["validate_scores"](y, probability)
    mean_probability = float(np.mean(probability))
    observed = float(np.mean(y))
    return {
        "brier_score": float(np.mean((probability - y) ** 2)),
        "log_loss": float(log_loss(y, probability, labels=[0, 1])),
        "mean_probability": mean_probability,
        "observed_delay_rate": observed,
        "observed_minus_predicted": observed - mean_probability,
    }


def reliability_table(y, probability, strategy="uniform", n_bins=N_BINS):
    """Bin kiri inklusif, kanan eksklusif; bin terakhir mencakup nilai 1.

    Quantile memakai batas kuantil internal, dengan ujung 0 dan 1. Batas yang
    berulang digabung supaya skor yang sama tidak dipisahkan secara arbitrer.
    """
    HELPERS["validate_scores"](y, probability)
    if type(n_bins) is not int or n_bins < 1:
        raise ValueError("n_bins harus integer positif.")
    if strategy == "uniform":
        edges = np.arange(n_bins + 1, dtype=np.float64) / n_bins
    elif strategy == "quantile":
        internal = np.quantile(probability, np.arange(1, n_bins) / n_bins)
        edges = np.unique(np.r_[0.0, internal, 1.0])
    else:
        raise ValueError("Strategi harus uniform atau quantile.")
    ids = np.searchsorted(edges[1:-1], probability, side="right")
    actual_bins = len(edges) - 1
    counts = np.bincount(ids, minlength=actual_bins)
    positives = np.bincount(ids, weights=y, minlength=actual_bins)
    sum_probability = np.bincount(ids, weights=probability, minlength=actual_bins)
    rows = []
    for index in range(actual_bins):
        count = int(counts[index])
        mean = float(sum_probability[index] / count) if count else None
        observed = float(positives[index] / count) if count else None
        gap = observed - mean if count else None
        direction = "empty"
        if count:
            direction = "underestimation" if gap > 1e-12 else "overestimation" if gap < -1e-12 else "equal_within_tolerance"
        rows.append({
            "bin_id": index + 1, "strategy": strategy,
            "lower_bound": float(edges[index]), "upper_bound": float(edges[index + 1]),
            "upper_inclusive": index == actual_bins - 1,
            "count": count, "share": count / len(y), "positives": int(positives[index]),
            "mean_probability": mean, "observed_delay_rate": observed,
            "observed_minus_predicted": gap, "absolute_gap": abs(gap) if count else None,
            "direction": direction, "low_count": 0 < count < LOW_COUNT,
        })
    occupied = [row for row in rows if row["count"]]
    summary = {
        "strategy": strategy, "requested_bins": n_bins, "actual_bins": actual_bins,
        "nonempty_bins": len(occupied), "empty_bins": actual_bins - len(occupied),
        "low_count_cutoff": LOW_COUNT,
        "low_count_bins": sum(row["low_count"] for row in rows),
        "ece": float(sum(row["share"] * row["absolute_gap"] for row in occupied)),
        "max_bin_gap": float(max(row["absolute_gap"] for row in occupied)),
    }
    return rows, summary


def save_csv(path, rows):
    with Path(path).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_plot(path, tables, baseline_probability, observed_rate):
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    for row_index, (strategy, rows) in enumerate(tables.items()):
        reliable, histogram = axes[row_index]
        occupied = [row for row in rows if row["count"]]
        reliable.plot([0, 1], [0, 1], "--", color="gray", label="Prediksi = frekuensi aktual")
        reliable.plot([row["mean_probability"] for row in occupied],
                      [row["observed_delay_rate"] for row in occupied], "o-", label="LR (bin terisi)")
        reliable.scatter([baseline_probability], [observed_rate], marker="x", s=90,
                         color="black", label="Probabilitas konstan dari train")
        reliable.set(title=f"Reliability diagram - {strategy}", xlim=(0, 1), ylim=(0, 1),
                     xlabel="Rata-rata probabilitas prediksi", ylabel="Proporsi delay aktual")
        reliable.legend(fontsize=8)
        centers = [(row["lower_bound"] + row["upper_bound"]) / 2 for row in rows]
        widths = [(row["upper_bound"] - row["lower_bound"]) * 0.9 for row in rows]
        histogram.bar(centers, [row["count"] for row in rows], width=widths, color="#327a9b")
        histogram.set(title=f"Jumlah penerbangan per bin - {strategy}", xlim=(0, 1),
                      xlabel="Rentang probabilitas prediksi", ylabel="Jumlah penerbangan")
        for ax in (reliable, histogram):
            ax.grid(alpha=0.2)
    fig.suptitle("Kalibrasi probabilitas LR - validation 2022", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def render_report(result):
    metrics = result["metrics_validation"]
    baseline = result["constant_train_baseline_metrics_validation"]
    lines = [
        "# Pemeriksaan kalibrasi probabilitas Logistic Regression - E1", "",
        f"Dibuat (UTC): {result['created_utc']}", "",
        "## Tujuan dan input", "",
        "Memeriksa apakah rata-rata probabilitas LR sesuai dengan proporsi delay aktual dalam kelompok penerbangan pada validation 2022. Target kelas 1 adalah departure delay minimal 15 menit pada populasi non-cancelled.", "",
        "Input berasal dari probability_class_1 dan y_true yang tersimpan pada evaluasi LR. Pasangan arsip prediksi dan metadata diperiksa dengan aturan yang sama seperti analisis threshold. Tidak ada fit kalibrator, training ulang, perubahan threshold, atau pembacaan test.", "",
        f"Baris validation: {result['rows']:,}; label 1: {result['label_1']:,}; label 0: {result['label_0']:,}.", "",
        "## Ringkasan probabilitas", "",
        "| Ukuran | LR | Probabilitas konstan dari train |",
        "| --- | ---: | ---: |",
        f"| Rata-rata prediksi | {metrics['mean_probability']:.4%} | {baseline['mean_probability']:.4%} |",
        f"| Proporsi delay aktual validation | {metrics['observed_delay_rate']:.4%} | {baseline['observed_delay_rate']:.4%} |",
        f"| Aktual dikurangi prediksi (poin persentase) | {100 * metrics['observed_minus_predicted']:+.4f} | {100 * baseline['observed_minus_predicted']:+.4f} |",
        f"| Brier score | {metrics['brier_score']:.6f} | {baseline['brier_score']:.6f} |",
        f"| Log loss | {metrics['log_loss']:.6f} | {baseline['log_loss']:.6f} |", "",
        "Pembanding konstan memprediksi probabilitas label 1 sebesar proporsi label 1 pada train untuk setiap penerbangan validation. Nilainya dipelajari dari train, bukan validation. Ini berbeda dari Majority Baseline sebelumnya yang selalu memberikan kelas keras 0.", "",
        "Brier score = rata-rata (probabilitas - label aktual)^2; 0 adalah terbaik. Log loss juga lebih kecil lebih baik. Keduanya mengukur kualitas probabilitas keseluruhan, mencakup lebih dari kalibrasi saja; angka yang lebih rendah belum cukup untuk menyatakan model terkalibrasi dengan baik.", "",
        "## Reliability diagram", "",
        "![Reliability diagram dan jumlah observasi](calibration-reliability.png)", "",
        "Sumbu X adalah rata-rata prediksi dalam bin; sumbu Y adalah proporsi label 1 aktual. Titik di atas diagonal berarti risiko diremehkan; di bawah diagonal berarti risiko dilebihkan. Bin kosong tidak ditampilkan sebagai titik nol. Titik-titik dihubungkan untuk membantu pembacaan, bukan kurva kalibrasi kontinu.", "",
    ]
    for strategy, rows in result["bins"].items():
        summary = result["bin_summaries"][strategy]
        description = "Rentang tetap selebar 10 poin persentase" if strategy == "uniform" else "Batas kuantil untuk jumlah observasi kurang lebih seimbang"
        lines += [f"## Kelompok {strategy}", "", description + ".", "",
                  "| Rentang probabilitas | Jumlah | Rata-rata prediksi | Delay aktual | Aktual - prediksi (poin persentase) |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for row in rows:
            right = "]" if row["upper_inclusive"] else ")"
            interval = f"[{row['lower_bound']:.2%}, {row['upper_bound']:.2%}{right}"
            if row["count"]:
                count_text = f"{row['count']:,}" + (" *" if row["low_count"] else "")
                lines.append(f"| {interval} | {count_text} | {row['mean_probability']:.4%} | {row['observed_delay_rate']:.4%} | {100 * row['observed_minus_predicted']:+.4f} |")
            else:
                lines.append(f"| {interval} | 0 | tidak tersedia | tidak tersedia | tidak tersedia |")
        lines += ["", f"Bin terisi: {summary['nonempty_bins']}/{summary['actual_bins']}. ECE: {summary['ece']:.6f}; gap absolut maksimum per bin: {summary['max_bin_gap']:.6f}.", ""]
    gap = metrics["observed_minus_predicted"]
    direction = "meremehkan risiko secara agregat" if gap > 1e-12 else "melebihkan risiko secara agregat" if gap < -1e-12 else "memiliki rata-rata skor yang sesuai dengan proporsi aktual"
    delta = metrics["brier_score"] - baseline["brier_score"]
    lines += [
        "## Interpretasi dan batasan", "",
        f"LR {direction}, dengan gap aktual dikurangi prediksi sebesar {100 * gap:+.4f} poin persentase. Rata-rata agregat yang sesuai tetap tidak menjamin kesesuaian pada setiap kelompok skor.",
        f"Selisih Brier LR dikurangi pembanding konstan adalah {delta:+.6f}; nilai negatif berarti Brier LR lebih rendah pada validation ini.", "",
        "ECE adalah rata-rata gap absolut per bin yang dibobot dengan jumlah observasi. ECE dan gap maksimum bergantung pada batas serta jumlah bin; tidak ada label otomatis baik/buruk dari satu ambang ECE. Dua strategi ditampilkan untuk membantu memeriksa sensitivitas pengelompokan.",
        f"Tanda * menunjukkan bin berisi kurang dari {LOW_COUNT} observasi. Ini penanda deskriptif, bukan uji signifikansi atau interval kepercayaan. Bin kecil dan gap maksimum perlu dibaca bersama jumlah observasinya.",
        "Rentang memakai batas kiri inklusif dan kanan eksklusif, kecuali bin terakhir mencakup 1. Batas kuantil yang berulang digabung; skor yang sama tidak dibagi ke kelompok berbeda, sehingga jumlah bin terisi dan jumlah observasi per bin bisa tidak seimbang. Batas tepat tersedia di CSV.",
        "Pemeriksaan ini hanya diagnostik pada validation. Jika nantinya memasang kalibrator, data untuk mempelajari dan mengevaluasi kalibrator perlu dipisahkan secara waktu; test tetap untuk evaluasi akhir. Mengubah threshold keputusan tidak mengubah probabilitas atau kalibrasi yang diperiksa di sini.", "",
        "## Artefak dan reproduksibilitas", "",
        "- calibration-bins-uniform.csv: kelompok rentang tetap, termasuk bin kosong.",
        "- calibration-bins-quantile.csv: kelompok berdasarkan kuantil skor.",
        "- calibration-metrics.csv: ringkasan LR dan pembanding probabilitas konstan train.",
        "- calibration-reliability.png: reliability diagram dan histogram untuk kedua strategi.",
        "- calibration-results.json: hasil lengkap, aturan binning, versi, dan hash input.",
        "- calibration-report.md: laporan ini.", "",
        *[f"- Input {key}: `{info['name']}`; SHA-256 `{info['sha256']}`." for key, info in result["inputs"].items()],
        "", "Rerun memperbarui enam file hasil pada folder #4-LR-calibration.",
    ]
    return "\n".join(lines) + "\n"


def run(predictions_path=PREDICTIONS, metadata_path=METADATA, output_dir=OUTPUT):
    predictions_path, metadata_path, output_dir = map(Path, (predictions_path, metadata_path, output_dir))
    print("[1/4] Memeriksa dan membaca probabilitas validation tersimpan.")
    y, probability, metadata = HELPERS["load_inputs"](predictions_path, metadata_path)
    train = metadata["data"]["train"]
    constant = train["label_1"] / train["rows"]
    metrics = probability_metrics(y, probability)
    baseline = probability_metrics(y, np.full(len(y), constant, dtype=np.float64))
    print("[2/4] Membuat kelompok uniform dan quantile serta metrik probabilitas.")
    tables, summaries = {}, {}
    for strategy in ("uniform", "quantile"):
        tables[strategy], summaries[strategy] = reliability_table(y, probability, strategy)
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "model": "LogisticRegression", "evaluation_split": "validation",
        "target": "DELAYED_15", "positive_class": 1,
        "test_used": False, "model_refitted": False, "preprocessing_refitted": False,
        "calibrator_fitted": False, "threshold_changed": False,
        "rows": len(y), "label_1": int(y.sum()), "label_0": int(len(y) - y.sum()),
        "metrics_validation": metrics,
        "constant_train_probability": constant,
        "constant_train_baseline_metrics_validation": baseline,
        "bin_interval_rule": "left inclusive, right exclusive; final bin includes 1",
        "quantile_tie_rule": "merge repeated boundaries; equal scores stay together",
        "bin_summaries": summaries, "bins": tables,
        "inputs": {"predictions": HELPERS["file_identity"](predictions_path),
                   "training_metadata": HELPERS["file_identity"](metadata_path)},
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                     "scikit-learn": sklearn.__version__, "matplotlib": matplotlib.__version__},
    }
    print("[3/4] Menyusun tabel CSV, grafik, JSON, dan laporan Markdown.")
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".calibration-", dir=output_dir) as temporary:
        stage = Path(temporary)
        for strategy, rows in tables.items():
            save_csv(stage / f"calibration-bins-{strategy}.csv", rows)
        save_csv(stage / "calibration-metrics.csv", [
            {"method": "LogisticRegression", **metrics},
            {"method": "Constant probability from train prevalence", **baseline},
        ])
        save_plot(stage / "calibration-reliability.png", tables, constant, metrics["observed_delay_rate"])
        (stage / "calibration-results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (stage / "calibration-report.md").write_text(render_report(result), encoding="utf-8")
        for path in stage.iterdir():
            path.replace(output_dir / path.name)
    print(f"[4/4] Selesai. Brier={metrics['brier_score']:.6f}; mean prediksi={metrics['mean_probability']:.4%}; aktual={metrics['observed_delay_rate']:.4%}.")
    print(f"Laporan tersedia di:\n{output_dir / 'calibration-report.md'}")
    return result


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        raise SystemExit("\nPemeriksaan kalibrasi dibatalkan.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"\nPemeriksaan kalibrasi gagal: {exc}")

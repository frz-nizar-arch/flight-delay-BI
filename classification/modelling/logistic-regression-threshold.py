"""Analisis threshold LR pada validation, tanpa training ulang atau membaca test.

Jalankan dari root: python classification/modelling/logistic-regression-threshold.py
Input: probabilitas dan metadata training pada output/#2-LR-train.
Output: output/#3-LR-threshold. Tidak mengubah artefak training.
"""

import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

try:
    import numpy as np
    import sklearn
    from sklearn.metrics import auc, average_precision_score, precision_recall_curve, roc_auc_score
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
OUTPUT = ROOT / "output" / "#3-LR-threshold"
BASELINE_THRESHOLD = 0.5
COMPARISON_THRESHOLDS = (0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)


def file_identity(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return {"name": Path(path).name, "sha256": digest.hexdigest()}


def validate_scores(y, probability):
    if y.ndim != 1 or not len(y) or not np.isin(y, [0, 1]).all():
        raise ValueError("Label harus array satu dimensi, tidak kosong, dan hanya berisi 0/1.")
    if np.unique(y).size != 2:
        raise ValueError("Validation harus memiliki kedua kelas.")
    if probability.ndim != 1 or probability.shape != y.shape:
        raise ValueError("Bentuk probabilitas harus sama dengan label.")
    if probability.dtype.kind not in "fiu":
        raise ValueError("Probabilitas harus numerik real.")
    if not np.isfinite(probability).all() or not ((probability >= 0) & (probability <= 1)).all():
        raise ValueError("Probabilitas harus finite dalam rentang 0 sampai 1.")


def metrics_from_counts(tn, fp, fn, tp, threshold=None):
    tn, fp, fn, tp = map(int, (tn, fp, fn, tp))
    total = tn + fp + fn + tp
    return {
        "threshold": threshold,
        "accuracy": (tn + tp) / total,
        "precision_class_1": tp / (tp + fp) if tp + fp else 0.0,
        "precision_defined": bool(tp + fp),
        "recall_class_1": tp / (tp + fn) if tp + fn else 0.0,
        "f1_class_1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        "alerts": tp + fp,
        "alert_rate": (tp + fp) / total,
    }


def evaluate_thresholds(y, probability, thresholds):
    """Hitung keputusan probability >= threshold; skor yang sama tidak dipisah."""
    validate_scores(y, probability)
    thresholds = np.asarray(thresholds, dtype=np.float64)
    if thresholds.ndim != 1 or not np.isfinite(thresholds).all():
        raise ValueError("Threshold harus array satu dimensi berisi angka finite.")
    if not ((thresholds >= 0) & (thresholds <= 1)).all():
        raise ValueError("Threshold harus dalam rentang 0 sampai 1.")
    order = np.argsort(probability, kind="stable")
    sorted_scores = probability[order]
    positive_prefix = np.concatenate(([0], np.cumsum(y[order], dtype=np.int64)))
    cutoffs = np.searchsorted(sorted_scores, thresholds, side="left")
    positives = int(y.sum())
    result = []
    for threshold, cutoff in zip(thresholds, cutoffs):
        fn = int(positive_prefix[cutoff])
        tp = positives - fn
        tn = int(cutoff) - fn
        fp = len(y) - int(cutoff) - tp
        result.append(metrics_from_counts(tn, fp, fn, tp, float(threshold)))
    return result


def select_threshold(y, probability):
    """Maksimum F1 atas seluruh skor unik; jika seri pilih threshold tertinggi.

    Kandidat skor unik mewakili seluruh keputusan berbeda yang mungkin dibuat
    dengan aturan >=. Dengan kedua kelas tersedia, keputusan tanpa peringatan
    memiliki F1=0 dan tidak dapat mengalahkan keputusan semua positif.
    """
    validate_scores(y, probability)
    order = np.argsort(probability, kind="stable")[::-1]
    scores = probability[order]
    group_ends = np.flatnonzero(np.r_[scores[:-1] != scores[1:], True])
    true_positives = np.cumsum(y[order], dtype=np.int64)[group_ends]
    alerts = group_ends + 1
    f1 = 2.0 * true_positives / (int(y.sum()) + alerts)
    # Skor terurut menurun: argmax pertama memilih threshold tertinggi jika seri.
    best = int(np.argmax(f1))
    return float(scores[group_ends[best]]), len(group_ends)


def load_inputs(predictions_path, metadata_path):
    with np.load(predictions_path, allow_pickle=False) as archive:
        required = {"dataset_row", "y_true", "y_pred", "probability_class_1"}
        if not required.issubset(archive.files):
            raise ValueError(f"Arsip prediksi harus memiliki kolom: {sorted(required)}")
        y = archive["y_true"]
        probability = archive["probability_class_1"]
        old_prediction = archive["y_pred"]
        dataset_row = archive["dataset_row"]
    validate_scores(y, probability)
    if not np.array_equal(dataset_row, np.arange(1, len(y) + 1)):
        raise ValueError("dataset_row harus berurutan mulai 1, sejajar dengan label.")
    if not np.array_equal(old_prediction, (probability >= BASELINE_THRESHOLD).astype(np.int8)):
        raise ValueError("y_pred tidak sesuai probabilitas pada threshold awal 0,5.")
    with Path(metadata_path).open(encoding="utf-8") as handle:
        metadata = json.load(handle)
    if metadata.get("model") != "LogisticRegression" or metadata.get("converged") is not True:
        raise ValueError("Metadata harus berasal dari Logistic Regression yang sudah konvergen.")
    if metadata.get("evaluation_split") != "validation" or metadata.get("test_used") is not False:
        raise ValueError("Sumber harus hasil validation dengan test_used=false.")
    if metadata.get("threshold") != BASELINE_THRESHOLD:
        raise ValueError("Threshold pada metadata sumber harus 0,5.")
    if metadata["data"]["validation"]["rows"] != len(y):
        raise ValueError("Jumlah baris metadata berbeda dengan arsip prediksi.")
    train = metadata["data"]["train"]
    counts = [train["label_0"], train["label_1"]]
    if any(type(value) is not int or value < 0 for value in counts) or sum(counts) == 0:
        raise ValueError("Jumlah kelas train pada metadata harus integer nonnegatif dan tidak kosong.")
    if sum(counts) != train["rows"]:
        raise ValueError("Jumlah kelas train tidak sesuai jumlah baris train pada metadata.")
    baseline = evaluate_thresholds(y, probability, [BASELINE_THRESHOLD])[0]
    matrix = [[baseline["tn"], baseline["fp"]], [baseline["fn"], baseline["tp"]]]
    if metadata.get("confusion_matrix") != matrix:
        raise ValueError("Confusion matrix sumber tidak cocok; periksa pasangan metadata dan prediksi.")
    return y.astype(np.int8, copy=False), probability.astype(np.float64, copy=False), metadata


def save_plot(path, rows, selected):
    thresholds = [row["threshold"] for row in rows]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for key, label in (("precision_class_1", "Precision"), ("recall_class_1", "Recall"), ("f1_class_1", "F1")):
        axes[0].plot(thresholds, [row[key] for row in rows], label=label)
    axes[0].set(title="Metrik kelas terlambat - validation", ylabel="Nilai metrik", ylim=(0, 1.02))
    for key, label in (("alerts", "Seluruh peringatan"), ("fp", "Peringatan keliru (FP)")):
        axes[1].plot(thresholds, [row[key] for row in rows], label=label)
    axes[1].set(title="Beban peringatan - validation", ylabel="Jumlah penerbangan")
    for ax in axes:
        ax.axvline(selected, color="black", linestyle="--", label=f"Terpilih: {selected:.6f}")
        ax.set(xlabel="Threshold (probabilitas >= threshold menjadi kelas 1)", xlim=(0, 1))
        ax.grid(alpha=0.2)
        ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def render_report(result):
    selected = result["selected_metrics_validation"]
    baseline = result["baseline_metrics_validation"]
    lines = [
        "# Analisis threshold Logistic Regression - E1", "",
        f"Dibuat (UTC): {result['created_utc']}", "",
        "## Metode", "",
        "Input adalah y_true dan probability_class_1 yang tersimpan dari evaluasi LR pada validation tahun 2022. Tidak ada training ulang, perubahan koefisien, atau fit ulang preprocessing. Data test tidak dibaca.", "",
        "Target DELAYED_15=1 berarti departure delay minimal 15 menit; label 0 berarti kurang dari 15 menit, termasuk tepat waktu dan lebih awal. Populasi bersyarat pada penerbangan non-cancelled.", "",
        "Aturan keputusan: probability_class_1 >= threshold menghasilkan kelas 1. Ambang 15 menit menentukan label aktual; threshold probabilitas menentukan keputusan model.", "",
        "Kriteria ditetapkan sebelum analisis: pilih F1 kelas 1 tertinggi pada validation dari seluruh skor probabilitas unik. Jika F1 seri, pilih threshold tertinggi sehingga jumlah peringatan lebih sedikit. Pemilihan ini belum memakai biaya operasional atau kebutuhan minimum recall.", "",
        f"Jumlah validation: {result['rows']:,}; kelas 1: {result['label_1']:,}; kelas 0: {result['label_0']:,}.",
        f"Jumlah kandidat skor unik: {result['candidate_count']:,}.",
        f"**Threshold terpilih: {result['selected_threshold']:.17g}.** Nilai presisi penuh disimpan pada selected-threshold.json.", "",
        "## Perbandingan keputusan pada validation", "",
        "| Metode | Accuracy | Precision | Recall | F1 | TP | FP | FN | Peringatan |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for label, row in (("Majority Baseline", result["majority_baseline_metrics_validation"]),
                       ("LR threshold 0,5", baseline), ("LR threshold terpilih", selected)):
        lines.append(f"| {label} | {row['accuracy']:.6f} | {row['precision_class_1']:.6f} | {row['recall_class_1']:.6f} | {row['f1_class_1']:.6f} | {row['tp']:,} | {row['fp']:,} | {row['fn']:,} | {row['alerts']:,} |")
    lines += ["", "## Beberapa threshold pembanding", "",
              "| Threshold | Precision | Recall | F1 | TP | FP | FN | Peringatan |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in result["comparison_metrics_validation"]:
        lines.append(f"| {row['threshold']:.2f} | {row['precision_class_1']:.6f} | {row['recall_class_1']:.6f} | {row['f1_class_1']:.6f} | {row['tp']:,} | {row['fp']:,} | {row['fn']:,} | {row['alerts']:,} |")
    lines += ["", "![Metrik dan beban peringatan terhadap threshold](threshold-curves.png)", "",
              "CSV memuat threshold 0,00 sampai 1,00 dengan langkah 0,01, ditambah threshold terpilih. Kurva memakai titik-titik tersebut; pemilihan F1 menggunakan seluruh skor unik, bukan hanya grid grafik.", "",
              "## Interpretasi", "",
              f"Dibanding threshold 0,5, perubahan TP adalah {selected['tp'] - baseline['tp']:+,}, perubahan FP {selected['fp'] - baseline['fp']:+,} dan perubahan FN {selected['fn'] - baseline['fn']:+,}.",
              f"Pada threshold terpilih, {selected['alerts']:,} penerbangan ({selected['alert_rate']:.2%}) mendapat peringatan. Sebanyak {selected['tp']:,} adalah keterlambatan yang terdeteksi dan {selected['fp']:,} adalah peringatan keliru.", "",
              "Precision tanpa prediksi positif tidak terdefinisi; untuk tabel/grafik ditampilkan sebagai 0 dan diberi precision_defined=false pada CSV/JSON. Baris confusion matrix adalah aktual [0,1], kolom adalah prediksi [0,1].", "",
              "Metrik pemeringkatan dihitung sekali dari probabilitas yang sama dan tidak berubah hanya karena pemilihan threshold:", "",
              *[f"- {name}: {value:.6f}" for name, value in result['ranking_metrics_validation'].items()], "",
              "F1 terpilih adalah hasil tuning pada validation, sehingga belum merupakan estimasi akhir performa pada data baru. Evaluasi test dilakukan terpisah setelah model dan threshold dikunci; jangan memilih threshold ulang dari hasil test.", "",
              "## Artefak dan reproduksibilitas", "",
              "- threshold-metrics.csv: metrik, TN/FP/FN/TP, jumlah/proporsi peringatan, dan penanda threshold terpilih.",
              "- threshold-curves.png: precision/recall/F1 dan jumlah peringatan terhadap threshold.",
              "- threshold-results.json: hasil lengkap, aturan pemilihan, versi, dan identitas input.",
              "- selected-threshold.json: aturan keputusan dengan threshold presisi penuh untuk evaluasi test berikutnya.",
              "- threshold-report.md: laporan ini.", "",
              *[f"- Input {key}: `{info['name']}`; SHA-256 `{info['sha256']}`." for key, info in result['inputs'].items()],
              "", "Rerun memperbarui lima file hasil analisis pada folder #3-LR-threshold."]
    return "\n".join(lines) + "\n"


def run(predictions_path=PREDICTIONS, metadata_path=METADATA, output_dir=OUTPUT):
    predictions_path, metadata_path, output_dir = map(Path, (predictions_path, metadata_path, output_dir))
    print("[1/4] Membaca probabilitas validation dan memeriksa pasangan metadata.")
    y, probability, metadata = load_inputs(predictions_path, metadata_path)
    print("[2/4] Memilih threshold berdasarkan F1 validation.")
    selected, candidate_count = select_threshold(y, probability)
    thresholds = sorted(set(np.linspace(0, 1, 101).tolist() + list(COMPARISON_THRESHOLDS) + [selected]))
    rows = evaluate_thresholds(y, probability, thresholds)
    for row in rows:
        row["is_selected"] = row["threshold"] == selected
    selected_metrics = next(row.copy() for row in rows if row["is_selected"])
    baseline = next(row.copy() for row in rows if row["threshold"] == BASELINE_THRESHOLD)
    train = metadata["data"]["train"]
    majority = 0 if train["label_0"] >= train["label_1"] else 1
    positives, negatives = int(y.sum()), int(len(y) - y.sum())
    majority_metrics = metrics_from_counts(negatives, 0, positives, 0) if majority == 0 else metrics_from_counts(0, negatives, 0, positives)
    precision, recall, _ = precision_recall_curve(y, probability)
    selection = {
        "model": "LogisticRegression", "selection_split": "validation",
        "criterion": "maximum_f1_class_1", "tie_break": "highest_threshold",
        "candidate_scope": "all_unique_validation_probabilities", "threshold": selected,
        "decision_rule": "probability_class_1 >= threshold",
        "positive_class": 1, "target": "DELAYED_15", "test_used": False,
        "model_refitted": False, "preprocessing_refitted": False,
        "inputs": {"predictions": file_identity(predictions_path), "training_metadata": file_identity(metadata_path)},
    }
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(), **selection,
        "selected_threshold": selected, "candidate_count": candidate_count,
        "rows": len(y), "label_0": negatives, "label_1": positives,
        "selected_metrics_validation": selected_metrics,
        "baseline_metrics_validation": baseline,
        "majority_class_from_train": majority,
        "majority_baseline_metrics_validation": majority_metrics,
        "comparison_metrics_validation": evaluate_thresholds(y, probability, COMPARISON_THRESHOLDS),
        "selected_confusion_matrix": [[selected_metrics["tn"], selected_metrics["fp"]], [selected_metrics["fn"], selected_metrics["tp"]]],
        "ranking_metrics_validation": {
            "roc_auc": float(roc_auc_score(y, probability)),
            "average_precision": float(average_precision_score(y, probability)),
            "pr_auc_trapezoid": float(auc(recall, precision)),
        },
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__, "scikit-learn": sklearn.__version__, "matplotlib": matplotlib.__version__},
    }
    print("[3/4] Menyusun CSV, grafik, JSON, dan laporan.")
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".threshold-", dir=output_dir) as temporary:
        stage = Path(temporary)
        with (stage / "threshold-metrics.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        save_plot(stage / "threshold-curves.png", rows, selected)
        for name, content in (("threshold-results.json", result), ("selected-threshold.json", selection)):
            (stage / name).write_text(json.dumps(content, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (stage / "threshold-report.md").write_text(render_report(result), encoding="utf-8")
        for path in stage.iterdir():
            path.replace(output_dir / path.name)
    print(f"[4/4] Selesai. Threshold={selected:.17g}; precision={selected_metrics['precision_class_1']:.4f}; recall={selected_metrics['recall_class_1']:.4f}; F1={selected_metrics['f1_class_1']:.4f}.")
    print(f"Kirim isi laporan ini ke chat:\n{output_dir / 'threshold-report.md'}")
    return result


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        raise SystemExit("\nAnalisis threshold dibatalkan.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"\nAnalisis threshold gagal: {exc}")

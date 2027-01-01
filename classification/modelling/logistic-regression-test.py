"""Evaluasi akhir E1 pada test dengan model dan threshold validation tetap.

Jalankan dari root: python classification/modelling/logistic-regression-test.py
Output: classification/modelling/output/#5-LR-test.
Tidak memanggil fit(), memilih threshold baru, atau memasang kalibrator.
"""

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import warnings

try:
    import joblib
    import numpy as np
    import scipy
    from scipy.special import expit
    import sklearn
    from sklearn.metrics import (auc, average_precision_score, log_loss,
                                 precision_recall_curve, roc_auc_score, roc_curve)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError as exc:
    raise SystemExit(
        "Dependensi belum tersedia. Dari root proyek, jalankan: "
        "python -m pip install -r classification/modelling/requirements.txt"
    ) from exc


ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "datasets" / "model-ready"
CONTRACT = ROOT.parent / "outputs" / "feature_contract.json"
SOURCE = ROOT / "output" / "#2-LR-train"
MODEL = SOURCE / "logistic-regression-model.joblib"
METADATA = SOURCE / "logistic-regression-results.json"
VALIDATION_PREDICTIONS = SOURCE / "logistic-regression-validation-predictions.npz"
POLICY = ROOT / "output" / "#3-LR-threshold" / "selected-threshold.json"
OUTPUT = ROOT / "output" / "#5-LR-test"

# Memuat fungsi saja; blok __main__ kedua script ini tidak dijalankan.
TRAIN = runpy.run_path(str(ROOT / "logistic-regression-train.py"), run_name="test_train_helpers")
THRESHOLD = runpy.run_path(str(ROOT / "logistic-regression-threshold.py"), run_name="test_threshold_helpers")
METHODS = ("majority_baseline", "lr_threshold_0_5", "lr_selected_threshold")
LABELS = {
    "majority_baseline": "Majority Baseline",
    "lr_threshold_0_5": "LR threshold 0,5",
    "lr_selected_threshold": "LR threshold validation",
}


def read_json(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def check_source_hash(actual, expected, description):
    if actual["sha256"] != expected["sha256"]:
        raise ValueError(f"Identitas {description} berbeda dari sumber saat training/pemilihan threshold.")


def verify_policy(policy):
    expected = {
        "model": "LogisticRegression", "selection_split": "validation",
        "target": "DELAYED_15", "positive_class": 1,
        "decision_rule": "probability_class_1 >= threshold",
        "test_used": False, "model_refitted": False, "preprocessing_refitted": False,
    }
    for key, value in expected.items():
        if key not in policy or type(policy[key]) is not type(value) or policy[key] != value:
            raise ValueError(f"Policy threshold tidak sesuai: {key} harus {value!r}.")
    value = policy["threshold"]
    if type(value) not in (int, float) or not np.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Threshold tersimpan harus angka finite antara 0 dan 1.")
    return float(value)


def verify_model(model, metadata, feature_count):
    if not isinstance(model, TRAIN["LogisticRegression"]):
        raise ValueError("Model tersimpan harus LogisticRegression.")
    if not np.array_equal(model.classes_, [0, 1]):
        raise ValueError("Model harus memiliki urutan kelas [0, 1].")
    if model.n_features_in_ != feature_count or model.coef_.shape != (1, feature_count):
        raise ValueError("Jumlah koefisien model berbeda dari kontrak fitur.")
    if not np.isfinite(model.coef_).all() or not np.isfinite(model.intercept_).all():
        raise ValueError("Koefisien/intercept model tidak finite.")
    if not np.isclose(float(model.intercept_[0]), metadata["intercept"], rtol=1e-10, atol=1e-12):
        raise ValueError("Intercept model berbeda dari metadata training.")
    for key, value in metadata["model_parameters"].items():
        if not hasattr(model, key) or getattr(model, key) != value:
            raise ValueError(f"Parameter model berbeda dari metadata training: {key}.")


def model_probability(model, x):
    """Probabilitas LR biner dari koefisien tersimpan: sigmoid(Xw + b).

    Tidak mengubah model. Hasil diverifikasi terhadap arsip validation sebelum
    dipakai pada test, termasuk ketika versi sklearn pemuat berbeda dari sumber.
    """
    score = np.asarray(x @ model.coef_[0]).reshape(-1) + float(model.intercept_[0])
    return expit(score)


def ranking_metrics(y, probability):
    precision, recall, _ = precision_recall_curve(y, probability)
    return {
        "roc_auc": float(roc_auc_score(y, probability)),
        "average_precision": float(average_precision_score(y, probability)),
        "pr_auc_trapezoid": float(auc(recall, precision)),
    }


def compare_methods(y, probability, selected, majority, ranking):
    predictions = {
        "majority_baseline": np.full(len(y), majority, dtype=np.int8),
        "lr_threshold_0_5": (probability >= 0.5).astype(np.int8),
        "lr_selected_threshold": (probability >= selected).astype(np.int8),
    }
    results = {}
    for name in METHODS:
        metrics, status, matrix = TRAIN["class_metrics"](y, predictions[name])
        if name != "majority_baseline":
            metrics.update(ranking)
        alerts = int(predictions[name].sum())
        results[name] = {
            "threshold": None if name == "majority_baseline" else 0.5 if name == "lr_threshold_0_5" else selected,
            "metrics": metrics, "metric_status": status, "confusion_matrix": matrix.tolist(),
            "alerts": alerts, "alert_rate": alerts / len(y),
        }
    return results, predictions


def flat_rows(methods, split):
    for name in METHODS:
        item = methods[name]
        matrix = item["confusion_matrix"]
        yield {
            "method": name, "split": split, "threshold": item["threshold"],
            **item["metrics"], **item["metric_status"],
            "tn": matrix[0][0], "fp": matrix[0][1], "fn": matrix[1][0], "tp": matrix[1][1],
            "alerts": item["alerts"], "alert_rate": item["alert_rate"],
        }


def save_confusion_plot(path, methods):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    tags = (("TN", "FP"), ("FN", "TP"))
    for ax, name in zip(axes, METHODS):
        matrix = np.asarray(methods[name]["confusion_matrix"])
        ax.imshow(matrix, cmap="Blues", vmin=0)
        threshold = methods[name]["threshold"]
        title = LABELS[name] + (f"\nt={threshold:.6f}" if threshold is not None else "")
        ax.set(title=title, xlabel="Prediksi", ylabel="Aktual",
               xticks=[0, 1], yticks=[0, 1], xticklabels=["0", "1"], yticklabels=["0", "1"])
        for row in range(2):
            for column in range(2):
                value = int(matrix[row, column])
                ax.text(column, row, f"{tags[row][column]}\n{value:,}", ha="center", va="center",
                        color="white" if value > matrix.max() / 2 else "black")
    fig.suptitle("Confusion matrix pada test; 1 = delay >=15 menit")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def save_curves(path, y, probability, ranking):
    fpr, tpr, _ = roc_curve(y, probability)
    precision, recall, _ = precision_recall_curve(y, probability)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].plot(fpr, tpr, label=f"ROC-AUC={ranking['roc_auc']:.4f}")
    axes[0].plot([0, 1], [0, 1], "--", color="gray")
    axes[0].set(title="ROC - test", xlabel="False positive rate", ylabel="Recall")
    axes[1].plot(recall, precision, label=f"AP={ranking['average_precision']:.4f}")
    axes[1].axhline(float(y.mean()), linestyle="--", color="gray", label="Proporsi label 1 test")
    axes[1].set(title="Precision-recall - test", xlabel="Recall", ylabel="Precision")
    for ax in axes:
        ax.set(xlim=(0, 1), ylim=(0, 1.02))
        ax.grid(alpha=0.2)
        ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def render_report(result):
    selected = result["methods_test"]["lr_selected_threshold"]
    validation = result["methods_validation"]["lr_selected_threshold"]
    matrix = selected["confusion_matrix"]
    lines = [
        "# Evaluasi akhir Logistic Regression pada test - E1", "",
        f"Dibuat (UTC): {result['created_utc']}", "",
        "## Rancangan evaluasi", "",
        "Model LR tetap menggunakan hasil training 2019-2021. Threshold dipilih pada validation 2022 dan dibaca dari selected-threshold.json dengan presisi penuh. Model tidak dilatih ulang pada train+validation; tidak ada fit ulang preprocessing, pemasangan kalibrator, atau pemilihan threshold dari test.", "",
        f"**Threshold tetap: {result['selected_threshold']:.17g}.** Aturan: probability_class_1 >= threshold menghasilkan kelas 1.",
        "Label 1 berarti departure delay minimal 15 menit; label 0 berarti kurang dari 15 menit, termasuk tepat waktu dan lebih awal. Populasi bersyarat pada penerbangan non-cancelled.", "",
        f"Periode test sesuai kontrak: {result['test_period']}. Baris: {result['rows_test']:,}; fitur: {result['feature_count']:,}; label 0: {result['label_0_test']:,}; label 1: {result['label_1_test']:,} ({result['delay_rate_test']:.4%}).", "",
        "## Pemeriksaan identitas model dan input", "",
        "Identitas metadata training dan arsip probabilitas validation dicocokkan dengan policy threshold. Kontrak fitur serta X/y validation dicocokkan dengan hash saat training. Parameter, intercept, dimensi fitur, dan kelas model juga diperiksa.",
        "Probabilitas dihitung dengan rumus LR biner sigmoid(X @ koefisien + intercept), memakai bobot model tersimpan. Tidak ada koefisien yang diubah; rumus ini diverifikasi terhadap probabilitas validation dari training sebelum diterapkan ke test.",
        f"Probabilitas model tersimpan diverifikasi ulang pada validation, bukan untuk tuning. Selisih absolut maksimum terhadap arsip: {result['model_validation_max_absolute_error']:.12g}; toleransi rtol=1e-7, atol=1e-10.", "",
        "## Perbandingan pada test", "",
        "| Metode | Accuracy | Precision | Recall | F1 | TP | FP | FN | Peringatan |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name in METHODS:
        item = result["methods_test"][name]
        metrics = item["metrics"]
        cm = item["confusion_matrix"]
        lines.append(f"| {LABELS[name]} | {metrics['accuracy']:.6f} | {metrics['precision_class_1']:.6f} | {metrics['recall_class_1']:.6f} | {metrics['f1_class_1']:.6f} | {cm[1][1]:,} | {cm[0][1]:,} | {cm[1][0]:,} | {item['alerts']:,} |")
    lines += ["", f"Kelas Majority Baseline tetap ditentukan dari train, yaitu {result['majority_class_from_train']}; tidak dipilih ulang dari test.",
              "Precision tanpa prediksi positif ditampilkan sebagai 0 dan precision_defined=false pada JSON/CSV. Semua metrik kelas mengacu pada kelas terlambat. Baris confusion matrix adalah aktual [0,1], kolom prediksi [0,1].", "",
              "![Confusion matrix ketiga aturan keputusan](test-confusion-matrices.png)", "",
              "## Validation dibandingkan test: threshold yang sama", "",
              "| Metrik | Validation | Test | Selisih test - validation |",
              "| --- | ---: | ---: | ---: |"]
    for key in ("accuracy", "precision_class_1", "recall_class_1", "f1_class_1", "roc_auc", "average_precision", "pr_auc_trapezoid"):
        before, after = validation["metrics"][key], selected["metrics"][key]
        lines.append(f"| {key} | {before:.6f} | {after:.6f} | {after - before:+.6f} |")
    lines += ["", "F1 validation dipakai untuk memilih threshold, sehingga bukan estimasi akhir yang independen. Hasil test berikut ini digunakan untuk menilai generalisasi ke periode Januari-Agustus 2023; tidak mencakup September-Desember 2023.", "",
              "## Pemeringkatan dan probabilitas pada test", "",
              *[f"- {key}: {value:.6f}." for key, value in result["ranking_metrics_test"].items()],
              *[f"- {key}: {value:.6f}." for key, value in result["probability_metrics_test"].items()], "",
              "ROC-AUC/AP/PR-AUC sama untuk kedua threshold LR karena probabilitasnya sama. AP dan PR-AUC trapesium menggunakan peringkasan kurva yang berbeda. Pemeringkatan Majority Baseline kelas keras tidak dievaluasi. Brier score dan log loss lebih kecil lebih baik, tetapi tidak mengukur kalibrasi saja.", "",
              "![Kurva ROC dan precision-recall test](test-curves.png)", "",
              "## Interpretasi hasil", "",
              f"Pada threshold tetap, model mendeteksi {matrix[1][1]:,} keterlambatan, melewatkan {matrix[1][0]:,}, dan menghasilkan {matrix[0][1]:,} peringatan keliru.",
              f"Precision={selected['metrics']['precision_class_1']:.2%}; recall={selected['metrics']['recall_class_1']:.2%}; F1={selected['metrics']['f1_class_1']:.6f}. Sebanyak {selected['alerts']:,} penerbangan ({selected['alert_rate']:.2%}) mendapat peringatan.",
              "Nilai deteksi harus dibaca bersama beban peringatan keliru. Kenaikan recall tidak otomatis berarti peningkatan accuracy atau kesiapan operasional. Hasil ini membandingkan Majority Baseline dengan satu algoritma berbasis fitur, bukan membuktikan LR terbaik di antara berbagai algoritma.",
              "Evaluasi ini menutup tahap test untuk konfigurasi yang telah ditetapkan. Hasil berikutnya dapat digunakan untuk interpretasi fitur dan laporan perbandingan; jangan menyesuaikan threshold/model berdasarkan test lalu menyebut hasil pada test yang sama sebagai evaluasi independen baru.", "",
              "## Versi dan pesan saat memuat model", "",
              "Versi training: " + ", ".join(f"{key}={value}" for key, value in result["training_versions"].items()) + ".",
              "Versi evaluasi: " + ", ".join(f"{key}={value}" for key, value in result["versions"].items()) + ".", ""]
    if result["model_load_warnings"]:
        lines += [*[f"- {message}" for message in result["model_load_warnings"]], "",
                  "Pesan pemuatan dicatat dan pemeriksaan probabilitas validation telah lulus. Ini bukan jaminan kompatibilitas seluruh versi; jika pemuatan/verifikasi gagal, gunakan lingkungan yang sesuai artefak training tanpa otomatis melatih ulang model.", ""]
    else:
        lines += ["Tidak ada warning yang tercatat saat memuat model.", ""]
    lines += ["## Artefak dan reproduksibilitas", "",
              "- test-metrics.csv: metrik tiga metode pada test.",
              "- validation-test-comparison.csv: metrik validation/test untuk konfigurasi yang sama.",
              "- test-confusion-matrices.csv dan PNG: tabel dan gambar kesalahan.",
              "- test-curves.png: kurva ROC dan precision-recall LR.",
              "- test-predictions.npz dan CSV: dataset_row, y_true, probability_class_1, serta prediksi ketiga metode; baris sejajar dengan prepared test dan X/y test.",
              "- test-results.json: hasil, policy tetap, identitas input, versi, dan pemeriksaan model.",
              "- test-report.md: laporan ini.", "",
              *[f"- {key}: `{info['path']}`; SHA-256 `{info['sha256']}`." for key, info in result["inputs"].items()], "",
              "Rerun memperbarui sembilan file hasil dengan konfigurasi input yang sama; tidak mengubah dataset, model, atau policy sumber."]
    return "\n".join(lines) + "\n"


def run(data_dir=DATA, contract_path=CONTRACT, model_path=MODEL, metadata_path=METADATA,
        predictions_path=VALIDATION_PREDICTIONS, policy_path=POLICY, output_dir=OUTPUT):
    data_dir, contract_path, model_path, metadata_path, predictions_path, policy_path, output_dir = (
        Path(path).resolve() for path in (data_dir, contract_path, model_path, metadata_path, predictions_path, policy_path, output_dir)
    )
    print("[1/5] Memeriksa policy threshold, kontrak, dan sumber training/validation.")
    paths = {"feature_contract": contract_path, "model": model_path, "training_metadata": metadata_path,
             "validation_predictions": predictions_path, "threshold_policy": policy_path,
             "X_validation": data_dir / "X_validation.npz", "y_validation": data_dir / "y_validation.npy"}
    inputs = {name: TRAIN["file_info"](path) for name, path in paths.items()}
    policy = read_json(policy_path)
    selected = verify_policy(policy)
    check_source_hash(inputs["training_metadata"], policy["inputs"]["training_metadata"], "metadata training")
    check_source_hash(inputs["validation_predictions"], policy["inputs"]["predictions"], "prediksi validation")
    y_valid, saved_probability, metadata = THRESHOLD["load_inputs"](predictions_path, metadata_path)
    contract = read_json(contract_path)
    if contract.get("preprocessing_fitted_on") != "train" or contract.get("target") != "DELAYED_15":
        raise ValueError("Kontrak harus menetapkan preprocessing fit pada train dan target DELAYED_15.")
    features = contract["output_feature_names"]
    if not features or not all(isinstance(name, str) for name in features) or len(set(features)) != len(features):
        raise ValueError("Nama fitur kontrak harus tidak kosong, berupa string, dan unik.")
    for name in ("feature_contract", "X_validation", "y_validation"):
        check_source_hash(inputs[name], metadata["input"][name], name)
    if metadata["data"]["train"]["features"] != len(features):
        raise ValueError("Jumlah fitur metadata berbeda dari kontrak.")
    print("[2/5] Memuat model tetap dan memverifikasi probabilitas validation.")
    # Hanya muat artefak joblib milik proyek yang sudah dipercaya.
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        model = joblib.load(model_path)
    model_warnings = [f"{item.category.__name__}: {item.message}" for item in captured]
    verify_model(model, metadata, len(features))
    x_valid, actual_y_valid = TRAIN["load_split"](data_dir, "validation", len(features))
    if not np.array_equal(actual_y_valid, y_valid):
        raise ValueError("Label validation berbeda dari arsip prediksi.")
    current_probability = model_probability(model, x_valid)
    THRESHOLD["validate_scores"](y_valid, current_probability)
    max_error = float(np.max(np.abs(current_probability - saved_probability)))
    if not np.allclose(current_probability, saved_probability, rtol=1e-7, atol=1e-10):
        raise ValueError("Model tersimpan tidak mereproduksi probabilitas validation; test belum dievaluasi.")
    del x_valid, current_probability
    train = metadata["data"]["train"]
    majority = 0 if train["label_0"] >= train["label_1"] else 1
    valid_ranking = {key: float(metadata["metrics_validation"][key]) for key in ("roc_auc", "average_precision", "pr_auc_trapezoid")}
    methods_validation, _ = compare_methods(y_valid, saved_probability, selected, majority, valid_ranking)
    print("[3/5] Membaca test dan menghitung prediksi pada threshold tetap.")
    for name, filename in (("X_test", "X_test.npz"), ("y_test", "y_test.npy")):
        paths[name] = data_dir / filename
        inputs[name] = TRAIN["file_info"](paths[name])
    x_test, y_test = TRAIN["load_split"](data_dir, "test", len(features))
    probability = model_probability(model, x_test)
    THRESHOLD["validate_scores"](y_test, probability)
    ranking = ranking_metrics(y_test, probability)
    methods_test, predictions = compare_methods(y_test, probability, selected, majority, ranking)
    period = contract.get("split_boundaries", {}).get("test")
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(), "model": "LogisticRegression",
        "evaluation_split": "test", "test_used": True,
        "model_refitted": False, "preprocessing_refitted": False, "calibrator_fitted": False,
        "threshold_retuned": False, "selected_threshold": selected, "threshold_policy": policy,
        "probability_computation": "binary logistic sigmoid(X @ saved_coef + saved_intercept)",
        "majority_class_from_train": majority, "feature_count": len(features),
        "test_period": " s.d. ".join(period) if period else "sesuai input test",
        "rows_test": len(y_test), "label_0_test": int((y_test == 0).sum()),
        "label_1_test": int(y_test.sum()), "delay_rate_test": float(y_test.mean()),
        "methods_test": methods_test, "methods_validation": methods_validation,
        "ranking_metrics_test": ranking,
        "probability_metrics_test": {"brier_score": float(np.mean((probability - y_test) ** 2)),
                                     "log_loss": float(log_loss(y_test, probability, labels=[0, 1]))},
        "model_validation_max_absolute_error": max_error, "model_load_warnings": model_warnings,
        "inputs": inputs, "training_versions": metadata.get("versions", {}),
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
                     "scikit-learn": sklearn.__version__, "matplotlib": matplotlib.__version__, "joblib": joblib.__version__},
    }
    # Pastikan hasil tidak diterbitkan jika sumber berubah selama evaluasi.
    for name, path in paths.items():
        check_source_hash(TRAIN["file_info"](path), inputs[name], name)
    print("[4/5] Menulis metrik, prediksi, grafik, dan laporan.")
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".lr-test-", dir=output_dir) as temporary:
        stage = Path(temporary)
        test_rows = list(flat_rows(methods_test, "test"))
        TRAIN["save_csv"](stage / "test-metrics.csv", list(test_rows[0]), test_rows)
        TRAIN["save_csv"](stage / "validation-test-comparison.csv", list(test_rows[0]),
                           list(flat_rows(methods_validation, "validation")) + test_rows)
        matrix_rows = [{"method": name, "actual_label": actual,
                        "predicted_0": methods_test[name]["confusion_matrix"][actual][0],
                        "predicted_1": methods_test[name]["confusion_matrix"][actual][1]}
                       for name in METHODS for actual in (0, 1)]
        TRAIN["save_csv"](stage / "test-confusion-matrices.csv", list(matrix_rows[0]), matrix_rows)
        saved_arrays = {"dataset_row": np.arange(1, len(y_test) + 1, dtype=np.int64),
                        "y_true": y_test, "probability_class_1": probability,
                        "y_pred_majority": predictions["majority_baseline"],
                        "y_pred_threshold_0_5": predictions["lr_threshold_0_5"],
                        "y_pred_selected": predictions["lr_selected_threshold"]}
        np.savez_compressed(stage / "test-predictions.npz", **saved_arrays)
        columns = list(saved_arrays)
        prediction_rows = ({name: saved_arrays[name][index].item() for name in columns} for index in range(len(y_test)))
        TRAIN["save_csv"](stage / "test-predictions.csv", columns, prediction_rows)
        save_confusion_plot(stage / "test-confusion-matrices.png", methods_test)
        save_curves(stage / "test-curves.png", y_test, probability, ranking)
        (stage / "test-results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (stage / "test-report.md").write_text(render_report(result), encoding="utf-8")
        for path in stage.iterdir():
            path.replace(output_dir / path.name)
    metrics = methods_test["lr_selected_threshold"]["metrics"]
    print(f"[5/5] Selesai. Test: precision={metrics['precision_class_1']:.4f}; recall={metrics['recall_class_1']:.4f}; F1={metrics['f1_class_1']:.4f}.")
    print(f"Laporan tersedia di:\n{output_dir / 'test-report.md'}")
    return result


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        raise SystemExit("\nEvaluasi test dibatalkan.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError) as exc:
        raise SystemExit(f"\nEvaluasi test gagal: {exc}")

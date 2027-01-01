"""Interpretasi koefisien LR dan rangkuman perbandingan E1 yang sudah selesai.

Jalankan dari root: python classification/modelling/logistic-regression-interpretation.py
Output: output/#6-LR-interpretation. Tidak melakukan training atau prediksi baru.
"""

import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import warnings

try:
    import joblib
    import numpy as np
    import scipy
    from scipy import sparse
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError as exc:
    raise SystemExit(
        "Dependensi belum tersedia. Dari root: "
        "python -m pip install -r classification/modelling/requirements.txt"
    ) from exc


ROOT = Path(__file__).resolve().parent
TEST_HELPERS = runpy.run_path(str(ROOT / "logistic-regression-test.py"), run_name="interpretation_test_helpers")
TRAIN = TEST_HELPERS["TRAIN"]
OUTPUT = ROOT / "output" / "#6-LR-interpretation"
INPUTS = {
    "model": ROOT / "output/#2-LR-train/logistic-regression-model.joblib",
    "training_metadata": ROOT / "output/#2-LR-train/logistic-regression-results.json",
    "coefficients": ROOT / "output/#2-LR-train/logistic-regression-coefficients.csv",
    "threshold_policy": ROOT / "output/#3-LR-threshold/selected-threshold.json",
    "calibration_results": ROOT / "output/#4-LR-calibration/calibration-results.json",
    "test_results": ROOT / "output/#5-LR-test/test-results.json",
    "feature_contract": ROOT.parent / "outputs/feature_contract.json",
    "preprocessing_summary": ROOT.parent / "outputs/preprocessing_summary.json",
    "X_train": ROOT.parent / "datasets/model-ready/X_train.npz",
}
CATEGORIES = ("AIRLINE_CODE", "ORIGIN", "DEST")
NUMERIC = ("CRS_ELAPSED_TIME", "DISTANCE")
CYCLES = {"MONTH": (12, 1), "DAY_OF_WEEK": (7, 0),
          "SCHEDULED_DEP_MINUTES": (1440, 0), "SCHEDULED_ARR_MINUTES": (1440, 0)}
LOW_SUPPORT = 100


def load_coefficients(path, features, model_coefficients):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != len(features):
        raise ValueError("Jumlah baris CSV koefisien berbeda dari kontrak.")
    if [int(row["feature_index"]) for row in rows] != list(range(len(features))):
        raise ValueError("Indeks CSV koefisien harus berurutan mulai 0.")
    if [row["feature_name"] for row in rows] != features:
        raise ValueError("Urutan nama CSV koefisien berbeda dari kontrak.")
    coefficients = np.asarray([float(row["coefficient"]) for row in rows])
    if not np.isfinite(coefficients).all() or not np.allclose(coefficients, model_coefficients, rtol=1e-12, atol=1e-12):
        raise ValueError("CSV koefisien tidak sesuai bobot model yang dievaluasi.")
    return coefficients


def feature_details(features, coefficients, x):
    means = np.asarray(x.sum(axis=0, dtype=np.float64)).ravel() / x.shape[0]
    moments = np.asarray(x.power(2).sum(axis=0, dtype=np.float64)).ravel() / x.shape[0]
    standard_deviations = np.sqrt(np.maximum(moments - means ** 2, 0))
    rows = []
    for index, (name, coefficient) in enumerate(zip(features, coefficients)):
        group, field = name.split("__", 1)
        category = ""
        if group == "category":
            source = next((key for key in CATEGORIES if field.startswith(key + "_")), None)
            if source is None:
                raise ValueError(f"Fitur kategori tidak dikenali: {name}")
            category = field[len(source) + 1:]
            note = "Interpretasikan selisih terhadap kategori acuan, bukan tanda bobot mentah terhadap nol."
        elif group == "continuous":
            source = field
            note = "Bobot per satu unit hasil standardisasi; interpretasi bersyarat pada fitur lain."
        elif group == "cyclic":
            source = field.rsplit("_", 1)[0]
            note = "Interpretasikan bersama pasangan sin/cos pada cyclic-summary/profiles."
        elif group == "missing":
            source = field.removesuffix("_MISSING")
            note = "Jika konstan pada train, koefisien tidak memberikan bukti efek missing."
        else:
            raise ValueError(f"Kelompok fitur tidak dikenali: {name}")
        constant = bool(standard_deviations[index] <= 1e-10)
        rows.append({
            "feature_index": index, "feature_name": name, "group": group,
            "source_feature": source, "category": category, "coefficient": float(coefficient),
            "train_mean": float(means[index]), "train_std": float(standard_deviations[index]),
            "constant_on_train": constant, "interpretation_note": note,
        })
    return rows


def category_comparisons(details, train_rows):
    comparisons = []
    for source in CATEGORIES:
        group = [row for row in details if row["group"] == "category" and row["source_feature"] == source]
        if not group:
            raise ValueError(f"Kelompok kategori tidak tersedia: {source}")
        # Kategori paling sering di train; jika seri ikuti urutan kontrak.
        reference = max(group, key=lambda row: row["train_mean"])
        for row in group:
            count = int(round(row["train_mean"] * train_rows))
            change = row["coefficient"] - reference["coefficient"]
            comparisons.append({
                "source_feature": source, "category": row["category"],
                "reference_category": reference["category"],
                "is_reference": row["category"] == reference["category"],
                "coefficient": row["coefficient"], "reference_coefficient": reference["coefficient"],
                "log_odds_difference": change, "odds_ratio_vs_reference": math.exp(change),
                "train_count": count, "train_share": count / train_rows,
                "low_train_support": count < LOW_SUPPORT,
            })
    return comparisons


def numeric_effects(details, summary):
    rows = []
    for source in NUMERIC:
        feature = next(row for row in details if row["feature_name"] == "continuous__" + source)
        scaling = summary["fitted_on_train"]["numeric"][source]
        scale = float(scaling["scale"])
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError(f"Skala numerik tidak valid: {source}")
        rows.append({"source_feature": source, "coefficient_per_scaled_unit": feature["coefficient"],
                     "odds_ratio_per_scaled_unit": math.exp(feature["coefficient"]),
                     "original_units_per_scaled_unit": scale,
                     "unit": "menit" if source == "CRS_ELAPSED_TIME" else "mil",
                     "train_imputation_median": float(scaling["median"]),
                     "train_scaler_mean": float(scaling["mean"]),
                     "constant_on_train": feature["constant_on_train"]})
    return rows


def cycle_label(source, value):
    if source.endswith("MINUTES"):
        return f"{int(value) // 60:02}:{int(value) % 60:02}"
    if source == "DAY_OF_WEEK":
        return ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")[int(value)]
    return f"bulan {int(value)}"


def cyclic_effects(features, coefficients):
    weights = dict(zip(features, coefficients))
    profiles, summaries = [], []
    for source, (period, offset) in CYCLES.items():
        sin_weight = float(weights[f"cyclic__{source}_SIN"])
        cos_weight = float(weights[f"cyclic__{source}_COS"])
        values = np.arange(0, 1440, 15) if period == 1440 else np.arange(offset, offset + period)
        angle = 2 * np.pi * (values - offset) / period
        contributions = sin_weight * np.sin(angle) + cos_weight * np.cos(angle)
        high, low = int(np.argmax(contributions)), int(np.argmin(contributions))
        for value, contribution in zip(values, contributions):
            profiles.append({"source_feature": source, "value": int(value), "value_label": cycle_label(source, value),
                             "log_odds_contribution": float(contribution)})
        difference = float(contributions[high] - contributions[low])
        summaries.append({"source_feature": source, "sin_coefficient": sin_weight, "cos_coefficient": cos_weight,
                          "grid_step": 15 if period == 1440 else 1,
                          "highest_contribution_at": cycle_label(source, values[high]),
                          "lowest_contribution_at": cycle_label(source, values[low]),
                          "log_odds_range_on_grid": difference,
                          "odds_ratio_high_vs_low_on_grid": math.exp(difference)})
    return profiles, summaries


def category_extremes(rows, source, count=3):
    group = [row for row in rows if row["source_feature"] == source and not row["is_reference"]]
    higher = sorted((row for row in group if row["log_odds_difference"] > 0), key=lambda row: -row["log_odds_difference"])[:count]
    lower = sorted((row for row in group if row["log_odds_difference"] < 0), key=lambda row: row["log_odds_difference"])[:count]
    return higher, lower


def save_category_plot(path, rows):
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, source in zip(axes, CATEGORIES):
        higher, lower = category_extremes(rows, source, count=5)
        chosen = sorted(higher + lower, key=lambda row: row["log_odds_difference"])
        reference = next(row["reference_category"] for row in rows if row["source_feature"] == source)
        if chosen:
            ax.barh([row["category"] + (" *" if row["low_train_support"] else "") for row in chosen],
                    [row["log_odds_difference"] for row in chosen],
                    color=["#b65b45" if row["log_odds_difference"] > 0 else "#327a9b" for row in chosen])
        ax.axvline(0, color="black", linewidth=0.8)
        ax.set(title=f"{source}\nAcuan: {reference}", xlabel="Selisih koefisien terhadap acuan")
        ax.grid(axis="x", alpha=0.2)
    fig.suptitle(f"Hubungan kategori dengan skor LR; * = kurang dari {LOW_SUPPORT} observasi train")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def save_cycle_plot(path, profiles):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, source in zip(axes.flat, CYCLES):
        group = [row for row in profiles if row["source_feature"] == source]
        x = [row["value"] for row in group]
        ax.plot(x, [row["log_odds_contribution"] for row in group], "-", marker="o" if len(group) <= 12 else None)
        if source.endswith("MINUTES"):
            ax.set(xticks=[0, 360, 720, 1080], xticklabels=["00:00", "06:00", "12:00", "18:00"])
        elif source == "DAY_OF_WEEK":
            ax.set(xticks=x, xticklabels=[row["value_label"][:3] for row in group])
        else:
            ax.set(xticks=x)
        ax.axhline(0, color="gray", linestyle="--")
        ax.set(title=source, xlabel="Kalender / waktu lokal", ylabel="Kontribusi terhadap log-odds")
        ax.grid(alpha=0.2)
    fig.suptitle("Gabungan sin/cos: pola skor yang dipelajari LR, bukan tingkat delay aktual")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def render_report(result):
    test = result["test_results"]
    calibration = result["calibration_summary_validation"]
    selected = test["methods_test"]["lr_selected_threshold"]
    m, cm = selected["metrics"], selected["confusion_matrix"]
    lines = ["# Interpretasi fitur dan laporan perbandingan E1", "",
             f"Dibuat (UTC): {result['created_utc']}", "",
             "## Tujuan dan cakupan", "",
             "Eksperimen memprediksi departure delay minimal 15 menit pada penerbangan non-cancelled. Train: 2019-2021; validation: 2022; test: Januari-Agustus 2023. Laporan merangkum hasil yang sudah tersimpan, bukan melatih, memilih fitur, atau memilih threshold baru.",
             f"LR memiliki {result['feature_count']} koefisien dan intercept {result['intercept']:.6f}. Threshold tetap hasil validation: {test['selected_threshold']:.17g}.", "",
             "## Perbandingan hasil test", "",
             "| Metode | Accuracy | Precision | Recall | F1 | TP | FP | FN |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name in TEST_HELPERS["METHODS"]:
        item = test["methods_test"][name]
        metrics, matrix = item["metrics"], item["confusion_matrix"]
        lines.append(f"| {TEST_HELPERS['LABELS'][name]} | {metrics['accuracy']:.4%} | {metrics['precision_class_1']:.4%} | {metrics['recall_class_1']:.4%} | {metrics['f1_class_1']:.6f} | {matrix[1][1]:,} | {matrix[0][1]:,} | {matrix[1][0]:,} |")
    lines += ["", "Precision MB tanpa prediksi positif tidak terdefinisi dan ditampilkan sebagai 0; status tercantum pada model-comparison.csv. LR threshold 0,5 dan LR threshold validation memakai koefisien/probabilitas yang sama; perbedaannya hanya aturan keputusan.",
              f"Pada threshold terpilih: {cm[1][1]:,} keterlambatan terdeteksi, {cm[1][0]:,} terlewat, dan {cm[0][1]:,} peringatan keliru. Precision {m['precision_class_1']:.2%} berarti dari 100 peringatan sekitar {100 * m['precision_class_1']:.0f} benar-benar terlambat.",
              f"F1 validation {test['methods_validation']['lr_selected_threshold']['metrics']['f1_class_1']:.6f}; F1 test {m['f1_class_1']:.6f}. ROC-AUC test {m['roc_auc']:.6f}; AP test {m['average_precision']:.6f}. Hasil ini menunjukkan manfaat deteksi pada periode test, dengan beban peringatan keliru yang masih besar.", "",
              "## Cara membaca koefisien", "",
              "Persamaan LR: z = intercept + jumlah(koefisien * fitur); probabilitas = sigmoid(z). Koefisien bekerja pada log-odds, bukan perubahan probabilitas dalam poin persentase. Odds = p/(1-p); odds ratio bukan rasio probabilitas.",
              "Besarnya koefisien mentah tidak dipakai untuk membuat peringkat kepentingan global: one-hot, fitur terstandardisasi, dan sin/cos memiliki bentuk serta skala berbeda. Interpretasi bersyarat pada fitur lain dan bukan bukti sebab-akibat.", "",
              "## Maskapai dan bandara: perbandingan kategori", "",
              "Semua kategori one-hot digunakan saat training. Karena tidak ada satu kategori yang dibuang sebagai acuan, tanda bobot mentah terhadap nol bukan perbandingan dengan penerbangan nyata. Laporan memilih kategori paling sering di train sebagai acuan eksplisit.",
              "Untuk kategori A terhadap acuan B: perubahan log-odds = beta_A - beta_B; odds ratio = exp(beta_A - beta_B), dengan fitur lain tetap. Ini hubungan dalam model, bukan tingkat delay aktual kategori, bukti kausal, atau rekomendasi mengganti bandara/maskapai.", ""]
    for source in CATEGORIES:
        group = [row for row in result["category_comparisons"] if row["source_feature"] == source]
        reference = next(row for row in group if row["is_reference"])
        higher, lower = category_extremes(result["category_comparisons"], source)
        lines += [f"### {source}: acuan {reference['category']}", "",
                  f"Acuan memiliki {reference['train_count']:,} observasi train.", "",
                  "| Kategori | Selisih koefisien terhadap acuan | Odds ratio | Observasi train |",
                  "| --- | ---: | ---: | ---: |"]
        for row in higher + lower:
            flag = " *" if row["low_train_support"] else ""
            lines.append(f"| {row['category']}{flag} | {row['log_odds_difference']:+.6f} | {row['odds_ratio_vs_reference']:.4f} | {row['train_count']:,} |")
    lines += ["", f"Tanda *: kurang dari {LOW_SUPPORT} observasi train; hanya penanda ukuran sampel, bukan uji signifikansi. Kategori dengan sedikit data tidak boleh dinyatakan paling berisiko hanya dari koefisien. Tabel lengkap ada di category-comparisons.csv.", "",
              "![Kontras kategori terhadap acuan](category-effects.png)", "",
              "## Durasi dan jarak", "",
              "| Fitur | Kenaikan satu unit hasil standardisasi setara | Koefisien | Odds ratio |",
              "| --- | --- | ---: | ---: |"]
    for row in result["numeric_effects"]:
        lines.append(f"| {row['source_feature']} | {row['original_units_per_scaled_unit']:.4f} {row['unit']} | {row['coefficient_per_scaled_unit']:+.6f} | {row['odds_ratio_per_scaled_unit']:.4f} |")
    lines += ["", "Interpretasi: odds ratio berlaku untuk kenaikan satu skala train pada fitur tersebut dengan fitur lain tetap. Durasi dan jarak saling berkaitan; tanda koefisien bersifat kondisional, sehingga tidak membuktikan penerbangan lebih jauh menyebabkan risiko turun atau durasi lebih lama menyebabkan delay.", "",
              "## Kalender dan jadwal: baca pasangan sin/cos", "",
              "Kontribusi pasangan = beta_sin * sin(sudut) + beta_cos * cos(sudut). Keduanya dibaca bersama, bukan sebagai dua penyebab terpisah.", "",
              "| Fitur siklik | Kontribusi tertinggi pada grid | Terendah pada grid | Selisih log-odds |",
              "| --- | --- | --- | ---: |"]
    for row in result["cyclic_summary"]:
        lines.append(f"| {row['source_feature']} | {row['highest_contribution_at']} | {row['lowest_contribution_at']} | {row['log_odds_range_on_grid']:.6f} |")
    lines += ["", "Bulan/hari memakai nilai diskret; jadwal memakai grid 15 menit waktu lokal. Puncak di tabel adalah kontribusi model pada grid tersebut, bukan angka tingkat keterlambatan aktual atau jam operasional yang pasti paling berisiko. Model hanya memakai satu pasangan sin/cos per siklus, sehingga pola yang direpresentasikan sederhana.", "",
              "![Pola kontribusi pasangan sin/cos](cyclic-effects.png)", "",
              "## Indikator missing dan konstanta", "",
              f"Fitur konstan pada train: {sum(row['constant_on_train'] for row in result['feature_details'])}. Indikator missing yang konstan: {sum(row['group'] == 'missing' and row['constant_on_train'] for row in result['feature_details'])}.",
              "Koefisien nol pada indikator yang selalu nol tidak membuktikan bahwa missing tidak berkaitan dengan delay; data train tidak memberi variasi untuk mempelajari hubungan tersebut. Intercept adalah konstanta yang dipelajari, bukan fitur tambahan atau tingkat delay rata-rata.", "",
              "## Kalibrasi dan keterbatasan", "",
              f"Pada validation, rata-rata prediksi {calibration['mean_probability']:.2%}, sedangkan proporsi delay aktual {calibration['observed_delay_rate']:.2%}; gap {100 * calibration['observed_minus_predicted']:.2f} poin persentase. Model cenderung meremehkan risiko pada validation. Diagnosis ini tidak memasang kalibrator; perubahan threshold tidak mengoreksi probabilitas.", "",
              "- Perbandingan mencakup MB dan satu algoritma berbasis fitur (LR), sehingga belum menyatakan LR terbaik di antara berbagai algoritma.",
              "- Threshold dipilih untuk F1 validation, belum berdasarkan biaya operasional atau batas jumlah peringatan.",
              "- Koefisien tidak memberikan bukti kausal, interval kepercayaan, atau signifikansi statistik pada laporan ini. Fitur yang berkaitan dapat berbagi atau mengubah bobot.",
              "- Hasil hanya mencakup sampel dan populasi non-cancelled; test berhenti pada Agustus 2023. Generalisasi ke seluruh operasi dan periode lain belum ditetapkan.",
              "- Fitur memakai jadwal dan kalender; tidak ada fitur cuaca pra-keberangkatan atau riwayat rotasi pesawat pada baseline ini. Ketersediaan jadwal sebelum prediksi tetap merupakan asumsi data historis.",
              "- Perbedaan versi library dan pemeriksaan reproduksi model sudah dicatat dalam laporan test; tidak dilakukan pemuatan ulang untuk mengubah atau melatih model.", "",
              "## Ringkasan untuk presentasi", "",
              f"1. MB tidak mendeteksi kasus terlambat; LR threshold validation mendeteksi {m['recall_class_1']:.2%} kasus pada test.",
              f"2. Peningkatan deteksi disertai precision {m['precision_class_1']:.2%} dan {cm[0][1]:,} peringatan keliru.",
              "3. Interpretasi koefisien menunjukkan hubungan kategori, durasi/jarak, dan pola kalender/jadwal dengan skor model; bukan penyebab keterlambatan.",
              "4. Probabilitas cenderung meremehkan risiko pada validation; kalibrasi tambahan belum dilakukan.",
              "5. Pengembangan selanjutnya dapat membandingkan bobot kelas, model nonlinier, kalibrasi dengan pemisahan data waktu, serta analisis kesalahan kelompok. Test yang sudah dibuka tidak digunakan untuk tuning ulang dalam klaim evaluasi akhir ini.", "",
              "## Reproduksibilitas", "",
              "CSV koefisien diverifikasi terhadap model yang hash-nya tercatat pada evaluasi test. Kontrak, metadata, policy, dan matriks train dicocokkan dengan artefak sumber. X_train hanya dibaca untuk menghitung dukungan kategori dan variasi fitur, tanpa label atau fit baru.",
              *[f"- {name}: `{info['name']}`; SHA-256 `{info['sha256']}`." for name, info in result['inputs'].items()], "",
              "Rerun memperbarui sepuluh file dalam folder #6-LR-interpretation. Dataset, model, threshold, dan hasil test sumber tidak diubah."]
    return "\n".join(lines) + "\n"


def run(input_paths=None, output_dir=OUTPUT):
    paths = {name: Path(path).resolve() for name, path in (INPUTS if input_paths is None else input_paths).items()}
    output_dir = Path(output_dir).resolve()
    print("[1/4] Memeriksa hasil test, calibration, dan sumber koefisien.")
    identity = TEST_HELPERS["THRESHOLD"]["file_identity"]
    inputs = {name: identity(path) for name, path in paths.items()}
    read = TEST_HELPERS["read_json"]
    check = TEST_HELPERS["check_source_hash"]
    test, metadata = read(paths["test_results"]), read(paths["training_metadata"])
    contract, summary = read(paths["feature_contract"]), read(paths["preprocessing_summary"])
    calibration, policy = read(paths["calibration_results"]), read(paths["threshold_policy"])
    if test.get("evaluation_split") != "test" or test.get("test_used") is not True:
        raise ValueError("Laporan sumber harus hasil evaluasi test.")
    if any(test.get(key) is not False for key in ("model_refitted", "preprocessing_refitted", "threshold_retuned", "calibrator_fitted")):
        raise ValueError("Hasil test harus memakai model dan threshold tetap tanpa refit/kalibrator.")
    if TEST_HELPERS["verify_policy"](policy) != test["selected_threshold"]:
        raise ValueError("Threshold sumber berbeda dari threshold evaluasi test.")
    for name in ("model", "training_metadata", "feature_contract", "threshold_policy"):
        check(inputs[name], test["inputs"][name], name)
    check(inputs["X_train"], metadata["input"]["X_train"], "X_train")
    if calibration.get("evaluation_split") != "validation" or calibration.get("calibrator_fitted") is not False:
        raise ValueError("Sumber kalibrasi harus diagnosis validation tanpa fit kalibrator.")
    check(calibration["inputs"]["training_metadata"], inputs["training_metadata"], "sumber kalibrasi")
    check(calibration["inputs"]["predictions"], test["inputs"]["validation_predictions"], "prediksi kalibrasi")
    if contract.get("target") != "DELAYED_15" or contract.get("preprocessing_fitted_on") != "train":
        raise ValueError("Kontrak fitur E1 tidak sesuai.")
    features = contract["output_feature_names"]
    if not features or len(features) != len(set(features)):
        raise ValueError("Nama fitur kosong atau duplikat.")
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        model = joblib.load(paths["model"])
    TEST_HELPERS["verify_model"](model, metadata, len(features))
    coefficients = load_coefficients(paths["coefficients"], features, model.coef_[0])
    x = sparse.load_npz(paths["X_train"]).tocsr()
    expected_rows = metadata["data"]["train"]["rows"]
    if x.shape != (expected_rows, len(features)) or not np.isfinite(x.data).all():
        raise ValueError("Matriks train tidak sesuai dimensi/validitas sumber training.")
    if summary["splits"]["train"]["rows"] != expected_rows:
        raise ValueError("Jumlah baris summary preprocessing berbeda dari training.")
    print("[2/4] Menghitung dukungan kategori dan interpretasi fitur.")
    details = feature_details(features, coefficients, x)
    categories = category_comparisons(details, expected_rows)
    numeric = numeric_effects(details, summary)
    profiles, cycles = cyclic_effects(features, coefficients)
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(), "model": "LogisticRegression",
        "model_refitted": False, "threshold_changed": False, "new_predictions_computed": False,
        "feature_count": len(features), "intercept": float(model.intercept_[0]),
        "train_rows": expected_rows, "low_support_cutoff": LOW_SUPPORT,
        "feature_details": details, "category_comparisons": categories, "numeric_effects": numeric,
        "cyclic_profiles": profiles, "cyclic_summary": cycles,
        "test_results": test, "calibration_summary_validation": calibration["metrics_validation"],
        "inputs": inputs, "model_load_warnings": [f"{item.category.__name__}: {item.message}" for item in captured],
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
                     "matplotlib": matplotlib.__version__, "joblib": joblib.__version__},
    }
    for name, path in paths.items():
        check(identity(path), inputs[name], name)
    print("[3/4] Menyusun CSV, grafik, JSON, dan laporan perbandingan.")
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".interpretation-", dir=output_dir) as temporary:
        stage = Path(temporary)
        tables = {"feature-coefficients.csv": details, "category-comparisons.csv": categories,
                  "numeric-effects.csv": numeric, "cyclic-profiles.csv": profiles, "cyclic-summary.csv": cycles,
                  "model-comparison.csv": list(TEST_HELPERS["flat_rows"](test["methods_validation"], "validation"))
                                           + list(TEST_HELPERS["flat_rows"](test["methods_test"], "test"))}
        for name, rows in tables.items():
            TRAIN["save_csv"](stage / name, list(rows[0]), rows)
        save_category_plot(stage / "category-effects.png", categories)
        save_cycle_plot(stage / "cyclic-effects.png", profiles)
        (stage / "interpretation-results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (stage / "interpretation-report.md").write_text(render_report(result), encoding="utf-8")
        for path in stage.iterdir():
            path.replace(output_dir / path.name)
    print(f"[4/4] Selesai. Laporan tersedia di:\n{output_dir / 'interpretation-report.md'}")
    return result


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        raise SystemExit("\nInterpretasi dibatalkan.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError, OverflowError) as exc:
        raise SystemExit(f"\nInterpretasi gagal: {exc}")

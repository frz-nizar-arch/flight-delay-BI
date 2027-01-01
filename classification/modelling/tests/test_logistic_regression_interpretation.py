"""Uji interpretasi dengan data sintetis; tidak membaca dataset proyek."""

import contextlib
import csv
import io
import json
import math
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
from scipy import sparse
from sklearn.linear_model import LogisticRegression


ROOT = Path(__file__).resolve().parents[1]
M = runpy.run_path(str(ROOT / "logistic-regression-interpretation.py"), run_name="interpretation_test_module")


def small_data():
    features = ["category__AIRLINE_CODE_AA", "category__AIRLINE_CODE_UA",
                "category__ORIGIN_AAA", "category__ORIGIN_BBB",
                "category__DEST_CCC", "category__DEST_DDD",
                "continuous__CRS_ELAPSED_TIME", "continuous__DISTANCE"]
    for source in M["CYCLES"]:
        features.extend([f"cyclic__{source}_SIN", f"cyclic__{source}_COS"])
    features += [f"missing__{source}_MISSING" for source in
                 ("SCHEDULED_DEP_MINUTES", "SCHEDULED_ARR_MINUTES", "CRS_ELAPSED_TIME", "DISTANCE")]
    x = np.zeros((4, len(features)), dtype=np.float32)
    x[:, :8] = [[1, 0, 1, 0, 1, 0, -1, 1],
                 [1, 0, 1, 0, 1, 0, 1, -1],
                 [1, 0, 1, 0, 0, 1, -1, -1],
                 [0, 1, 0, 1, 0, 1, 1, 1]]
    coefficients = np.linspace(-0.2, 0.2, len(features))
    coefficients[:2] = [0.1, 0.7]
    return features, sparse.csr_matrix(x), coefficients


def preprocessing_summary():
    return {"splits": {"train": {"rows": 4}}, "fitted_on_train": {"numeric": {
        "CRS_ELAPSED_TIME": {"scale": 70.0, "median": 125.0, "mean": 140.0},
        "DISTANCE": {"scale": 500.0, "median": 648.0, "mean": 800.0},
    }}}


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def write_coefficients(path, features, coefficients):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["feature_index", "feature_name", "coefficient"])
        writer.writeheader()
        writer.writerows({"feature_index": i, "feature_name": name, "coefficient": float(value)}
                         for i, (name, value) in enumerate(zip(features, coefficients)))


def fixture(folder):
    features, x, coefficients = small_data()
    paths = {name: folder / ("X_train.npz" if name == "X_train" else "model.joblib" if name == "model"
                            else "coefficients.csv" if name == "coefficients" else name + ".json")
             for name in M["INPUTS"]}
    sparse.save_npz(paths["X_train"], x)
    # Fixture terkontrol: tetapkan bobot model kecil tanpa training.
    parameters = dict(M["TRAIN"]["MODEL_PARAMETERS"])
    model = LogisticRegression(**parameters)
    model.classes_ = np.array([0, 1])
    model.n_features_in_ = len(features)
    model.coef_ = coefficients.reshape(1, -1)
    model.intercept_ = np.array([-0.2])
    model.n_iter_ = np.array([1])
    joblib.dump(model, paths["model"])
    write_coefficients(paths["coefficients"], features, coefficients)
    write_json(paths["feature_contract"], {"target": "DELAYED_15", "preprocessing_fitted_on": "train",
                                           "output_feature_names": features})
    write_json(paths["preprocessing_summary"], preprocessing_summary())
    identity = M["TEST_HELPERS"]["THRESHOLD"]["file_identity"]
    metadata = {"model": "LogisticRegression", "intercept": -0.2, "model_parameters": parameters,
                "data": {"train": {"rows": 4, "features": len(features)}},
                "input": {"X_train": identity(paths["X_train"])}}
    write_json(paths["training_metadata"], metadata)
    policy = {"model": "LogisticRegression", "selection_split": "validation", "target": "DELAYED_15",
              "positive_class": 1, "decision_rule": "probability_class_1 >= threshold",
              "test_used": False, "model_refitted": False, "preprocessing_refitted": False,
              "threshold": 0.16221063848697995}
    write_json(paths["threshold_policy"], policy)
    y = np.array([0, 1, 0, 1], dtype=np.int8)
    probability = M["TEST_HELPERS"]["model_probability"](model, x)
    archive = folder / "validation-predictions.npz"
    np.savez_compressed(archive, probability_class_1=probability, y_true=y)
    ranking = M["TEST_HELPERS"]["ranking_metrics"](y, probability)
    methods, _ = M["TEST_HELPERS"]["compare_methods"](y, probability, policy["threshold"], 0, ranking)
    test_inputs = {name: identity(paths[name]) for name in ("model", "training_metadata", "feature_contract", "threshold_policy")}
    test_inputs["validation_predictions"] = identity(archive)
    test = {"evaluation_split": "test", "test_used": True, "model_refitted": False,
            "preprocessing_refitted": False, "threshold_retuned": False, "calibrator_fitted": False,
            "selected_threshold": policy["threshold"], "methods_test": methods, "methods_validation": methods,
            "inputs": test_inputs}
    write_json(paths["test_results"], test)
    mean, observed = float(probability.mean()), float(y.mean())
    write_json(paths["calibration_results"], {
        "evaluation_split": "validation", "calibrator_fitted": False,
        "metrics_validation": {"mean_probability": mean, "observed_delay_rate": observed,
                               "observed_minus_predicted": observed - mean},
        "inputs": {"training_metadata": identity(paths["training_metadata"]), "predictions": identity(archive)},
    })
    return paths


class InterpretationTests(unittest.TestCase):
    def test_reference_support_and_contrast_are_explicit(self):
        features, x, coefficients = small_data()
        details = M["feature_details"](features, coefficients, x)
        rows = M["category_comparisons"](details, x.shape[0])
        ua = next(row for row in rows if row["source_feature"] == "AIRLINE_CODE" and row["category"] == "UA")
        self.assertEqual(ua["reference_category"], "AA")
        self.assertEqual(ua["train_count"], 1)
        self.assertAlmostEqual(ua["log_odds_difference"], 0.6)
        self.assertAlmostEqual(ua["odds_ratio_vs_reference"], math.exp(0.6))
        self.assertTrue(ua["low_train_support"])
        constants = [row for row in details if row["group"] == "missing"]
        self.assertTrue(all(row["constant_on_train"] for row in constants))

    def test_category_contrast_is_invariant_to_common_coefficient_shift(self):
        features, x, coefficients = small_data()
        details = M["feature_details"](features, coefficients, x)
        before = M["category_comparisons"](details, x.shape[0])
        shifted = [{**row, "coefficient": row["coefficient"] + 10.0} for row in details]
        after = M["category_comparisons"](shifted, x.shape[0])
        for a, b in zip(before, after):
            self.assertAlmostEqual(a["log_odds_difference"], b["log_odds_difference"])
            self.assertAlmostEqual(a["odds_ratio_vs_reference"], b["odds_ratio_vs_reference"])

    def test_cycles_combine_sin_cos_and_keep_discrete_grid(self):
        features, _, coefficients = small_data()
        coefficients[:] = 0
        coefficients[features.index("cyclic__MONTH_SIN")] = 1
        coefficients[features.index("cyclic__SCHEDULED_DEP_MINUTES_SIN")] = 1
        profiles, summaries = M["cyclic_effects"](features, coefficients)
        self.assertEqual(len(profiles), 12 + 7 + 96 + 96)
        month = next(row for row in summaries if row["source_feature"] == "MONTH")
        self.assertEqual(month["highest_contribution_at"], "bulan 4")
        self.assertEqual(month["lowest_contribution_at"], "bulan 10")
        self.assertAlmostEqual(month["odds_ratio_high_vs_low_on_grid"], math.exp(2))
        departure = next(row for row in summaries if row["source_feature"] == "SCHEDULED_DEP_MINUTES")
        self.assertEqual(departure["highest_contribution_at"], "06:00")
        self.assertEqual(departure["lowest_contribution_at"], "18:00")

    def test_numeric_units_and_coefficient_csv_alignment(self):
        features, x, coefficients = small_data()
        details = M["feature_details"](features, coefficients, x)
        numeric = M["numeric_effects"](details, preprocessing_summary())
        self.assertEqual(numeric[0]["original_units_per_scaled_unit"], 70.0)
        self.assertEqual(numeric[0]["unit"], "menit")
        self.assertAlmostEqual(numeric[0]["odds_ratio_per_scaled_unit"], math.exp(coefficients[6]))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "coefficients.csv"
            write_coefficients(path, features, coefficients)
            np.testing.assert_allclose(M["load_coefficients"](path, features, coefficients), coefficients)
            with self.assertRaisesRegex(ValueError, "Urutan"):
                M["load_coefficients"](path, list(reversed(features)), coefficients)
            with self.assertRaisesRegex(ValueError, "bobot"):
                M["load_coefficients"](path, features, coefficients + 1)

    def test_complete_report_does_not_fit_predict_or_modify_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            paths = fixture(folder)
            before = {path: path.read_bytes() for path in folder.iterdir() if path.is_file()}
            output = folder / "output"
            with patch.object(LogisticRegression, "fit", side_effect=AssertionError("Tidak boleh fit")), \
                 patch.object(LogisticRegression, "predict_proba", side_effect=AssertionError("Tidak boleh prediksi baru")):
                with contextlib.redirect_stdout(io.StringIO()):
                    result = M["run"](paths, output)
            self.assertEqual(len(list(output.iterdir())), 10)
            self.assertFalse(result["model_refitted"])
            self.assertFalse(result["threshold_changed"])
            self.assertFalse(result["new_predictions_computed"])
            self.assertEqual(result["feature_count"], 20)
            self.assertEqual(result["test_results"]["selected_threshold"], 0.16221063848697995)
            self.assertTrue(all(path.read_bytes() == value for path, value in before.items()))
            with (output / "model-comparison.csv").open(encoding="utf-8-sig", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 6)
            report = (output / "interpretation-report.md").read_text(encoding="utf-8")
            self.assertIn("bukan bukti sebab-akibat", report)

    def test_changed_source_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            paths = fixture(folder)
            metadata = json.loads(paths["training_metadata"].read_text(encoding="utf-8"))
            metadata["intercept"] += 1
            write_json(paths["training_metadata"], metadata)
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Identitas"):
                M["run"](paths, folder / "output")
            self.assertFalse((folder / "output").exists())


if __name__ == "__main__":
    unittest.main()

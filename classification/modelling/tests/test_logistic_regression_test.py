"""Uji sintetis evaluasi test LR; tidak membuka dataset penerbangan proyek."""

import contextlib
import csv
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
from scipy import sparse
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score


ROOT = Path(__file__).resolve().parents[1]
M = runpy.run_path(str(ROOT / "logistic-regression-test.py"), run_name="final_test_module")


def fixture(folder):
    data = folder / "data"
    data.mkdir()
    x, y = make_classification(n_samples=320, n_features=8, n_informative=5,
                               weights=[0.7, 0.3], random_state=7)
    x = sparse.csr_matrix(x, dtype=np.float32)
    y = y.astype(np.int8)
    x_train, y_train = x[:160], y[:160]
    for name, selection in (("validation", slice(160, 240)), ("test", slice(240, 320))):
        sparse.save_npz(data / f"X_{name}.npz", x[selection])
        np.save(data / f"y_{name}.npy", y[selection])
    parameters = dict(M["TRAIN"]["MODEL_PARAMETERS"])
    model = LogisticRegression(**parameters).fit(x_train, y_train)
    model_path = folder / "model.joblib"
    joblib.dump(model, model_path)
    contract_path = folder / "contract.json"
    contract_path.write_text(json.dumps({
        "target": "DELAYED_15", "preprocessing_fitted_on": "train",
        "output_feature_names": [f"f{i}" for i in range(8)],
        "split_boundaries": {"test": ["2023-01-01", "2023-08-31"]},
    }), encoding="utf-8")
    probability = model.predict_proba(x[160:240])[:, 1]
    y_valid = y[160:240]
    predictions_path = folder / "predictions.npz"
    np.savez_compressed(predictions_path, dataset_row=np.arange(1, 81), y_true=y_valid,
                        y_pred=(probability >= 0.5).astype(np.int8), probability_class_1=probability)
    info = M["TRAIN"]["file_info"]
    metadata = {
        "model": "LogisticRegression", "converged": True, "evaluation_split": "validation",
        "test_used": False, "threshold": 0.5, "model_parameters": parameters,
        "intercept": float(model.intercept_[0]),
        "data": {"train": {"rows": 160, "features": 8, "label_0": int((y_train == 0).sum()), "label_1": int(y_train.sum())},
                 "validation": {"rows": 80, "features": 8}},
        "confusion_matrix": confusion_matrix(y_valid, probability >= 0.5, labels=[0, 1]).tolist(),
        "metrics_validation": M["ranking_metrics"](y_valid, probability),
        "input": {"feature_contract": info(contract_path), "X_validation": info(data / "X_validation.npz"),
                  "y_validation": info(data / "y_validation.npy")}, "versions": {},
    }
    metadata_path = folder / "metadata.json"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    policy = {
        "model": "LogisticRegression", "selection_split": "validation", "target": "DELAYED_15",
        "positive_class": 1, "decision_rule": "probability_class_1 >= threshold",
        "test_used": False, "model_refitted": False, "preprocessing_refitted": False,
        "criterion": "fixed_fixture_threshold", "threshold": 0.237654321,
        "inputs": {"predictions": info(predictions_path), "training_metadata": info(metadata_path)},
    }
    policy_path = folder / "policy.json"
    policy_path.write_text(json.dumps(policy), encoding="utf-8")
    args = {"data_dir": data, "contract_path": contract_path, "model_path": model_path,
            "metadata_path": metadata_path, "predictions_path": predictions_path,
            "policy_path": policy_path, "output_dir": folder / "output"}
    return args


class FinalEvaluationTests(unittest.TestCase):
    def test_evaluation_keeps_model_threshold_and_sources_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = fixture(Path(temporary))
            files = [path for path in Path(temporary).rglob("*") if path.is_file()]
            before = {path: path.read_bytes() for path in files}
            with patch.object(LogisticRegression, "fit", side_effect=AssertionError("Evaluasi tidak boleh fit")):
                with contextlib.redirect_stdout(io.StringIO()):
                    result = M["run"](**args)
            self.assertEqual(result["selected_threshold"], 0.237654321)
            self.assertTrue(result["test_used"])
            for key in ("model_refitted", "preprocessing_refitted", "threshold_retuned", "calibrator_fitted"):
                self.assertFalse(result[key])
            model = joblib.load(args["model_path"])
            x = sparse.load_npz(args["data_dir"] / "X_test.npz")
            y = np.load(args["data_dir"] / "y_test.npy", allow_pickle=False)
            probability = model.predict_proba(x)[:, 1]
            selected = probability >= result["selected_threshold"]
            metrics = result["methods_test"]["lr_selected_threshold"]["metrics"]
            self.assertAlmostEqual(metrics["f1_class_1"], f1_score(y, selected))
            self.assertAlmostEqual(metrics["roc_auc"], roc_auc_score(y, probability))
            self.assertEqual(result["methods_test"]["lr_selected_threshold"]["confusion_matrix"],
                             confusion_matrix(y, selected, labels=[0, 1]).tolist())
            self.assertEqual(len(list(args["output_dir"].iterdir())), 9)
            with np.load(args["output_dir"] / "test-predictions.npz", allow_pickle=False) as saved:
                np.testing.assert_array_equal(saved["y_true"], y)
                np.testing.assert_array_equal(saved["y_pred_selected"], selected)
                np.testing.assert_array_equal(saved["dataset_row"], np.arange(1, len(y) + 1))
                np.testing.assert_allclose(saved["probability_class_1"], probability)
            with (args["output_dir"] / "test-predictions.csv").open(encoding="utf-8-sig", newline="") as handle:
                exported = list(csv.DictReader(handle))
            np.testing.assert_array_equal([int(row["y_pred_selected"]) for row in exported], selected)
            self.assertTrue(all(path.read_bytes() == value for path, value in before.items()))

    def test_changed_metadata_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = fixture(Path(temporary))
            metadata = json.loads(args["metadata_path"].read_text(encoding="utf-8"))
            metadata["intercept"] += 1
            args["metadata_path"].write_text(json.dumps(metadata), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Identitas"):
                M["run"](**args)
            self.assertFalse(args["output_dir"].exists())

    def test_wrong_model_is_rejected_by_validation_reproduction(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = fixture(Path(temporary))
            model = joblib.load(args["model_path"])
            model.coef_[0, 0] += 1.0
            joblib.dump(model, args["model_path"])
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "mereproduksi"):
                M["run"](**args)
            self.assertFalse(args["output_dir"].exists())

    def test_policy_rejects_test_selection_and_invalid_threshold(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = fixture(Path(temporary))
            original = json.loads(args["policy_path"].read_text(encoding="utf-8"))
            for change in ({"selection_split": "test"}, {"threshold": float("nan")}, {"threshold": True}, {"threshold": 1.1}):
                policy = {**original, **change}
                with self.subTest(change=change), self.assertRaises(ValueError):
                    M["verify_policy"](policy)


if __name__ == "__main__":
    unittest.main()

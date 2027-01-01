"""Uji sintetis pemeriksaan kalibrasi; belum dijalankan oleh asisten."""

import contextlib
import csv
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from sklearn.metrics import brier_score_loss, confusion_matrix, log_loss


ROOT = Path(__file__).resolve().parents[1]
M = runpy.run_path(str(ROOT / "logistic-regression-calibration.py"), run_name="calibration_test_module")


def fixture(folder):
    y = np.array([0, 1, 0, 1, 1, 0, 0, 1], dtype=np.int8)
    scores = np.array([0.1, 0.2, 0.2, 0.3, 0.4, 0.4, 0.5, 0.8])
    predictions = folder / "predictions.npz"
    metadata = folder / "metadata.json"
    old = (scores >= 0.5).astype(np.int8)
    np.savez_compressed(predictions, dataset_row=np.arange(1, len(y) + 1),
                        y_true=y, y_pred=old, probability_class_1=scores)
    metadata.write_text(json.dumps({
        "model": "LogisticRegression", "converged": True,
        "evaluation_split": "validation", "test_used": False, "threshold": 0.5,
        "data": {"train": {"rows": 10, "label_0": 8, "label_1": 2}, "validation": {"rows": len(y)}},
        "confusion_matrix": confusion_matrix(y, old, labels=[0, 1]).tolist(),
    }), encoding="utf-8")
    return predictions, metadata, y, scores


class CalibrationTests(unittest.TestCase):
    def test_probability_metrics_match_reference(self):
        y = np.array([0, 0, 1, 1])
        scores = np.array([0.0, 0.2, 0.7, 1.0])
        metrics = M["probability_metrics"](y, scores)
        self.assertAlmostEqual(metrics["brier_score"], brier_score_loss(y, scores))
        self.assertAlmostEqual(metrics["log_loss"], log_loss(y, scores, labels=[0, 1]))
        self.assertAlmostEqual(metrics["observed_minus_predicted"], y.mean() - scores.mean())

    def test_uniform_boundaries_include_zero_one_and_leave_empty_bins(self):
        y = np.array([0, 1, 0, 1])
        scores = np.array([0.0, 0.1, 0.2, 1.0])
        rows, summary = M["reliability_table"](y, scores)
        self.assertEqual([row["count"] for row in rows], [1, 1, 1, 0, 0, 0, 0, 0, 0, 1])
        self.assertEqual(sum(row["positives"] for row in rows), int(y.sum()))
        self.assertIsNone(rows[3]["mean_probability"])
        self.assertIsNone(rows[3]["observed_delay_rate"])
        self.assertEqual(rows[3]["direction"], "empty")
        self.assertTrue(rows[-1]["upper_inclusive"])
        self.assertEqual(summary["empty_bins"], 6)

    def test_groupwise_calibration_and_nonzero_brier(self):
        y = np.array([1, 0, 0, 0, 1, 1, 1, 0])
        scores = np.array([0.25] * 4 + [0.75] * 4)
        rows, summary = M["reliability_table"](y, scores, n_bins=4)
        self.assertAlmostEqual(summary["ece"], 0.0)
        self.assertAlmostEqual(summary["max_bin_gap"], 0.0)
        self.assertEqual([row["count"] for row in rows], [0, 4, 0, 4])
        self.assertAlmostEqual(M["probability_metrics"](y, scores)["brier_score"], 0.1875)

    def test_quantile_ties_keep_equal_scores_together(self):
        y = np.array([0, 1, 0, 1])
        scores = np.full(4, 0.3)
        rows, summary = M["reliability_table"](y, scores, "quantile")
        occupied = [row for row in rows if row["count"]]
        self.assertEqual(len(occupied), 1)
        self.assertEqual(occupied[0]["count"], 4)
        self.assertLess(summary["actual_bins"], 10)
        self.assertAlmostEqual(summary["ece"], 0.2)
        self.assertEqual(occupied[0]["direction"], "underestimation")

    def test_invalid_configuration_or_scores(self):
        y, scores = np.array([0, 1]), np.array([0.1, 0.8])
        for kwargs in ({"strategy": "invalid"}, {"n_bins": 0}, {"n_bins": 1.5}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                M["reliability_table"](y, scores, **kwargs)
        with self.assertRaises(ValueError):
            M["reliability_table"](y, np.array([0.1, np.nan]))

    def test_full_export_reconciles_with_inputs_and_does_not_modify_them(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            predictions, metadata, y, scores = fixture(folder)
            before = {path: path.read_bytes() for path in (predictions, metadata)}
            output = folder / "output"
            with contextlib.redirect_stdout(io.StringIO()):
                result = M["run"](predictions, metadata, output)
            self.assertEqual(len(list(output.iterdir())), 6)
            for name in ("test_used", "model_refitted", "preprocessing_refitted", "calibrator_fitted", "threshold_changed"):
                self.assertFalse(result[name])
            self.assertEqual(result["constant_train_probability"], 0.2)
            self.assertAlmostEqual(result["constant_train_baseline_metrics_validation"]["brier_score"], 0.34)
            self.assertAlmostEqual(result["metrics_validation"]["brier_score"], brier_score_loss(y, scores))
            for strategy in ("uniform", "quantile"):
                with (output / f"calibration-bins-{strategy}.csv").open(encoding="utf-8-sig", newline="") as handle:
                    rows = list(csv.DictReader(handle))
                self.assertEqual(sum(int(row["count"]) for row in rows), len(y))
                self.assertEqual(sum(int(row["positives"]) for row in rows), int(y.sum()))
            saved = json.loads((output / "calibration-results.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["rows"], len(y))
            self.assertTrue((output / "calibration-reliability.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(all(path.read_bytes() == content for path, content in before.items()))


if __name__ == "__main__":
    unittest.main()

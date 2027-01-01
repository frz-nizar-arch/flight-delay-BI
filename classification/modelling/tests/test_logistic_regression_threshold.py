"""Uji sintetis analisis threshold; tidak membaca dataset penerbangan proyek."""

import contextlib
import csv
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score


ROOT = Path(__file__).resolve().parents[1]
M = runpy.run_path(str(ROOT / "logistic-regression-threshold.py"), run_name="threshold_test_module")


def fixture(folder):
    y = np.array([0, 1, 0, 1, 1, 0, 0, 1], dtype=np.int8)
    scores = np.array([0.1, 0.2, 0.2, 0.3, 0.4, 0.4, 0.5, 0.8])
    predictions = folder / "predictions.npz"
    metadata = folder / "results.json"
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


class ThresholdTests(unittest.TestCase):
    def test_counts_match_independent_metrics_and_exact_boundary(self):
        y = np.array([0, 1, 0, 1])
        scores = np.array([0.0, 0.2, 0.2, 1.0])
        thresholds = [0.0, 0.2, np.nextafter(0.2, 1.0), 1.0]
        rows = M["evaluate_thresholds"](y, scores, thresholds)
        for threshold, row in zip(thresholds, rows):
            predicted = (scores >= threshold).astype(np.int8)
            tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
            self.assertEqual([row[k] for k in ("tn", "fp", "fn", "tp")], [tn, fp, fn, tp])
            self.assertAlmostEqual(row["f1_class_1"], f1_score(y, predicted))
            self.assertAlmostEqual(row["precision_class_1"], precision_score(y, predicted, zero_division=0))
            self.assertAlmostEqual(row["recall_class_1"], recall_score(y, predicted))
        no_alerts = M["evaluate_thresholds"](y, np.array([0.0, 0.2, 0.2, 0.9]), [1.0])[0]
        self.assertFalse(no_alerts["precision_defined"])
        self.assertEqual(no_alerts["alerts"], 0)

    def test_selection_matches_brute_force_with_repeated_scores(self):
        rng = np.random.default_rng(42)
        for _ in range(20):
            y = np.r_[0, 1, rng.integers(0, 2, 28)].astype(np.int8)
            scores = rng.integers(0, 11, len(y)) / 10
            expected = max(np.unique(scores), key=lambda t: (f1_score(y, scores >= t), t))
            selected, count = M["select_threshold"](y, scores)
            self.assertEqual(selected, expected)
            self.assertEqual(count, len(np.unique(scores)))

    def test_tied_f1_prefers_highest_threshold(self):
        # Pada threshold 0,9 dan 0,7, F1 sama-sama 2/3.
        y = np.array([1, 0, 0, 1])
        scores = np.array([0.9, 0.8, 0.8, 0.7])
        selected, _ = M["select_threshold"](y, scores)
        self.assertEqual(selected, 0.9)

    def test_invalid_labels_scores_and_thresholds(self):
        cases = [([0, 2], [0.1, 0.2]), ([0, 0], [0.1, 0.2]),
                 ([0, 1], [0.1, np.nan]), ([0, 1], [0.1, np.inf]),
                 ([0, 1], [-0.1, 0.2]), ([0, 1], [0.1, 1.1]),
                 ([0, 1], [0.2]), ([0, 1], [[0.1, 0.2]])]
        for y, scores in cases:
            with self.subTest(y=y, scores=scores), self.assertRaises(ValueError):
                M["select_threshold"](np.asarray(y), np.asarray(scores))
        with self.assertRaises(ValueError):
            M["evaluate_thresholds"](np.array([0, 1]), np.array([0.1, 0.2]), [-0.1])

    def test_saved_outputs_and_source_immutability(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            predictions, metadata, y, scores = fixture(folder)
            before = {path: path.read_bytes() for path in (predictions, metadata)}
            output = folder / "output"
            with contextlib.redirect_stdout(io.StringIO()):
                result = M["run"](predictions, metadata, output)
            self.assertFalse(result["test_used"])
            self.assertFalse(result["model_refitted"])
            self.assertFalse(result["preprocessing_refitted"])
            self.assertEqual(len(list(output.iterdir())), 5)
            policy = json.loads((output / "selected-threshold.json").read_text(encoding="utf-8"))
            selected = policy["threshold"]
            self.assertEqual(policy["tie_break"], "highest_threshold")
            self.assertAlmostEqual(result["selected_metrics_validation"]["f1_class_1"], f1_score(y, scores >= selected))
            with (output / "threshold-metrics.csv").open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            chosen = [row for row in rows if row["is_selected"] == "True"]
            self.assertEqual(len(chosen), 1)
            self.assertEqual(float(chosen[0]["threshold"]), selected)
            self.assertTrue((output / "threshold-curves.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(all(path.read_bytes() == content for path, content in before.items()))

    def test_mismatched_metadata_stops_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            predictions, metadata, _, _ = fixture(folder)
            content = json.loads(metadata.read_text(encoding="utf-8"))
            content["test_used"] = True
            metadata.write_text(json.dumps(content), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "test_used"):
                M["run"](predictions, metadata, folder / "output")
            self.assertFalse((folder / "output").exists())


if __name__ == "__main__":
    unittest.main()

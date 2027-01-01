# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML, CSS, and JavaScript, explicitly requested by the user. The presentation must open offline without a build step or a running backend. The existing Python research workflow remains separate.

## Users

Linda Sofiana (25.51.1762) and M. Nizar Farizi (25.51.1805) presenting flight-delay classification research to their class. The audience needs clear visual explanations rather than dense reading slides.

## Product Purpose

Explain a completed baseline experiment predicting departure delay >=15 minutes, including data evolution, Majority Baseline, Logistic Regression, validation threshold selection, probability-calibration diagnosis, held-out temporal test evaluation, and feature interpretation.

## Operating Context

A classroom presentation with eight sections, keyboard and pointer interaction, optional fullscreen, local/offline use, and separate presenter notes at root PRESENTER-NOTES.md. The user approved the eight-section storyboard in the conversation before requesting implementation.

## Capabilities and Constraints

- Short summaries on slides; illustrations, data graphics, and useful interactions carry the explanation.
- Source numbers come from the existing checked-in/local research reports, not invented benchmarks.
- Probability threshold controls use validation results only. Test results stay fixed.
- Illustrative time and classification examples are labeled as demonstrations.
- X features are NPZ, target y is NPY. CANCELLED=0 means non-cancelled.
- No experiment, model fit, threshold search, calibration fit, or test prediction is rerun to build the presentation.
- The presentation is not a live flight prediction service.

## Evidence on Hand

classification/classification-model-train-report.MD; dataset_audit_results.json; preprocessing_summary.json; feature_contract.json; modelling/output/#1 through #6 reports and result artifacts; dataset-evolution/README.md; LEARNING-NOTES.MD.

## Product Principles

- One main message per section, with optional details separated from the main visual.
- Make dataset, split, denominator, and units explicit.
- Explain false positives alongside improved recall.
- Interpret model associations without claiming causes or operational readiness.

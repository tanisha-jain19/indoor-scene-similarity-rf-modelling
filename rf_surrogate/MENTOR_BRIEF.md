# RF surrogate prototype — mentor update

We extended the earlier RF-embedding analysis into a supervised surrogate that estimates RF descriptors directly from room geometry/material summaries and transmitter–receiver positions. Sionna is used offline to generate reference examples; the trained predictor does not run or import Sionna during inference.

The dataset contains 1,815 reference links across 11 room configurations: 160 random TX/RX pairs and five auxiliary anchor links per configuration. We used seven configurations for training, two for validation/model selection, and two for testing, with anchors excluded from fitting and selection. All configurations share the same room shell, so the experiment evaluates configuration transfer rather than generalization to unrelated buildings.

The deployed prototype uses an Extra Trees regressor with 50 geometry/link features and 16 RF outputs. On 320 held-out links, its mean absolute errors were 2.66 dB for noncoherent path gain, 1.07 ns for RMS delay spread, and 0.102 for dominant-path power fraction. It outperformed a five-neighbour lookup baseline on aggregate MAE for these three outputs. On 30 matched queries in the same Colab runtime, full-output prediction took 21.31 ms versus 54.02 ms for our Sionna setup: a 2.54× warm-query speedup, including feature extraction and excluding one-time loading.

Accuracy is not yet sufficient for a general Sionna replacement. Delay prediction has near-zero R², the no-sofa configuration is substantially harder, and pooled 80-D embeddings are unreliable. The next phase should expand independent room/layout coverage, improve RF-sensitive geometry features, and validate against new untouched configurations. The full dataset, models, predictions, validation checks, timings, figures, source, and reproducible notebook are saved.

Workflow: room assets + TX/RX positions → 50 input features; offline Sionna → 16 reference descriptors; train/validate regressor → predict descriptors without Sionna → compare against held-out Sionna references and lookup baseline → assess speed and optional 80-D embeddings.

Execution record: https://colab.research.google.com/drive/1-kQDVWarOPIKBxl6kvne0cdmQ3qeB7-y

Drive deliverables: MyDrive/RF_Surrogate_20260923 and MyDrive/RF_Surrogate_Results.zip.

# RF surrogate experiment

Goal: estimate Sionna-derived link descriptors from scene geometry/materials and TX/RX positions without ray tracing at prediction time.

Scope: the 11 supplied configurations share a room shell. Held-out configurations are not proof of generalization to new buildings. Fixed 3.5 GHz, isotropic single antennas, static scenes, direct and specular paths to depth 3. Targets are simulated, not measured.

Protocol fixed before generating targets: train fullroom, nobedroom, nopartitionroom, room1, room2, room3, room5; validation fullyfurnishedroom and room4; final test nochairroom and nosofaroom. Each scene gets 160 independent random TX/RX pairs and five fixed anchor-receiver queries when physically clear. All placement uses conservative expanded furniture bounds and room interior bounds.

Features: TX/RX coordinates, distance/direction, boundary distances, aggregate geometry/material statistics, and approximate segment intersections with object bounding boxes. This approximation is cheap, but cannot encode all detailed surfaces. No simulated quantities or room IDs enter model features.

Primary targets: noncoherent summed path gain in dB (not dBm), power-weighted RMS delay spread in ns, dominant-path power fraction. Additional descriptors support a newly specified 16-feature/80-D embedding; it will not be claimed identical to the historical embedding without its exact source code.

Validation: analytic empty-scene free-space check, deterministic reproducibility, doubled-ray convergence check, disjoint scene groups, train-only preprocessing, validation-only model selection, fresh-process model reload, held-out predictions, mean and nearest-neighbour baselines. Runtime comparison includes feature extraction, synchronized Sionna solution/descriptor extraction, and separate cold scene/model loading costs.

Deliverables: executable Colab notebook, source, immutable configuration and hashes, raw paths, descriptor dataset, model and preprocessing, predictions, per-target errors, timings, plots, and a plain-language mentor report. Dataset generation is resumable and backed up to Drive.

## Execution additions

The initial gradient-boosting model was selected by normalized validation error. Its full 16-output inference had no warm-query speed advantage. A second full-output deployment candidate is therefore selected from the already specified Extra Trees leaf sizes using validation error and latency only. The latency eligibility rule is at least 3x warm validation speedup, choosing lowest validation normalized MAE among eligible candidates; otherwise the fastest candidate is retained with its limitations. The initial model and its results remain saved. Report both, and describe this as exploratory development rather than a preregistered study. After Colab reset, rerun matched simulator/predictor timings on one runtime before making a final speed claim.

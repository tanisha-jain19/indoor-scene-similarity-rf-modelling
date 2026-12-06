# Project guide

## Read in this order

1. Read the root README for the research question and evidence-backed findings.
2. Use [RESULTS.md](RESULTS.md) to inspect outcomes alongside their source files.
3. Use [DATASETS.md](DATASETS.md) to locate the data and understand label provenance.
4. Use [REPRODUCIBILITY.md](REPRODUCIBILITY.md) before running a notebook or training script.

## Repository map

```text
.
├── README.md                         Project overview
├── docs/                             Navigation, results, data and inventory
├── scripts/                          Local verification and CPU test runner
├── requirements.txt                  CPU analysis environment
├── .github/workflows/                CPU verification in GitHub Actions
├── Fourier-20260911T075117Z-1-001/     Original Blender/scene-vector archive
├── Sionna Room-20260911T075059Z-1-001/  Original RF scene/results archive
├── wrfgs_one_room/                    WRF-GS+ one-room adaptation
├── rf_surrogate/                      Baseline RF descriptor predictor
├── rf_surrogate_followup_20261004/     Controlled follow-up and saved model
├── dataset_search_20261027/            Public dataset audit and downloaded data
├── rf3dgs_dichasus/                    Measured CSI adaptation
│   └── full_dcxx/                     Larger pipeline and one-condition demo
├── room_dataset_framework/            Reconstruction and RF prototype
└── output/                            Reports, presentations and packages
```

## Relationship between experiments

The early geometry and RF similarity work compares furnished scene variants. The surrogate predicts 16 RF descriptors from geometry/material/TX/RX features; those descriptors can feed an 80-dimensional scene embedding. WRF-GS+ instead predicts normalized directional images for a single simulated room. The DICHASUS adaptation evaluates directional patterns derived from measured CSI and has a different normalization, antenna layout and split. The capture framework explores creating geometry inputs, while keeping its reconstruction and its simplified RF proxy distinct.

## Where the code is

| Task | Entry points |
|---|---|
| Baseline surrogate | `rf_surrogate/experiment.py`, `fast_model.py`, `benchmark.py`, `predict_rf.py` |
| Controlled follow-up | `rf_surrogate_followup_20261004/followup.py`, `diagnostics.py`, `benchmark_sionna.py`, `predict_followup.py` |
| WRF-GS+ | `wrfgs_one_room/generate_data.py`, `train_room.py`, `rf_math.py` |
| DICHASUS pilot | `rf3dgs_dichasus/prepare_measured.py`, `prepare_targets.py`, `prepare_geometry.py`, `train_pilot.py`, `predict.py` |
| Larger DICHASUS pipeline | `rf3dgs_dichasus/full_dcxx/preprocess.py`, `train_full.py`, `verify_completion.py` |
| Captured-room prototype | `room_dataset_framework/extract_frames.py`, `run_sfm.py`, `train_demo.py`, `clean_capture.py`, `simulate_rf.py` |

The two early export folders contain assets and results but no separate Python/notebook source files were found in those folders during preparation. They are presented as saved research artifacts; this repository does not invent missing original implementations.

## Documentation precedence

The root README and new `docs/` pages summarize the local evidence checked on 6 December 2026. Experiment final reports and machine-readable results provide the detail. Files named `LIVE_RUN.md`, `RESUME.md`, `STATUS.json` and recovery notebook backups describe historical sessions; they are not evidence that a remote process is running now.

The [inventory guide](inventory/README.md) records omissions from the upload. Original filenames and relative paths are preserved to avoid breaking notebooks, scene references and checksums.

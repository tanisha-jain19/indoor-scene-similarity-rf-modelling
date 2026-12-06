# Measured DICHASUS dc41 / TX-conditioned RF-3DGS pilot

Run date: 2026-10-31. A measured-data pilot has completed download, calibration, target generation, scene initialization, training and held-out evaluation on a Colab T4. This is a research adaptation of the official renderer, not an unmodified reproduction of the RF-3DGS paper or a full-dcxx benchmark.

## What was run

- Official RF-3DGS commit: `332ca7e16525ffc3ac95667b328a64c6bed090e7`.
- Matching NVlabs simplified hallway: `cc70d813a5ac8cd976c0b43ca811712dd5a1629a`. The original detailed Blender model was not used; there was no visual RGB pretraining.
- Public dc41 file: 1,723,122,204 bytes, verified MD5 `34976be5593101913999ec5fd8f6587c`.
- All 3,282 records passed finite-value checks of CSI, position, SNR, time and interpolation age. These checks do not establish measurement accuracy or high SNR in every channel.
- Each CSI record has 64 antennas and 1,024 complex frequency coefficients. Official dc41 CPO/STO correction was applied after fftshift. A cache retains 64 uniformly subsampled tones, preserving all raw data separately.
- Each fixed 32-antenna array produces its own frequency-dependent conventional-beamforming power image, on a 64x32 pinhole grid spanning 120x90 degrees. There is no coherent inter-array fusion. The grid density does not imply equivalent physical angular resolution.
- Front-view antenna assignments come from the official specification. The outward-facing RF camera reverses the horizontal column mapping. Array roll is inferred from world vertical and boresight.
- Per-array power references use only training data (99.9th percentile). Targets are clipped to [-40,0] dB relative to those references, then mapped to [0,1]. Raw linear beam power is retained. These values are not calibrated dBm.
- Split: 2,441 training, 303 validation, 126 test, 412 guard-excluded records. Entire 0.75 m spatial cells receive one split assignment; remaining cross-split XY distances are at least 0.20 m. Previously inspected calibration records belong to training groups. This is a small correlated spatial holdout, not 126 independent environments.
- Model: 6,000 Gaussians sampled from the matching hallway mesh, transformed into original measurement coordinates. Centers, rotations and scales stay fixed. A TX-conditioned MLP supplies colors through the official renderer's `override_color`; MLP weights and static Gaussian opacities are trained for 3,000 updates. No densification or static-SH reproduction is claimed.

## Validation performed

The official CUDA rasterizer forward/backward test passed with four visible Gaussians and finite nonzero color gradients. The conditional-model CPU checks passed TX sensitivity and optimizer restoration. The actual GPU next-update restoration differed by at most 1.49e-8. A separate eight-position training check reduced MSE from 0.05190 to 0.01776 before the full pilot began.

After a fresh-runtime restart, regenerated target arrays matched the original held-out targets exactly (max difference 0.0) and the complete target archive retained the same SHA-256. Independent `predict.py` checkpoint reload also reproduced the saved prediction exactly (max difference 0.0), with no retraining. Fourteen code/notebook/checkpoint artifacts were hashed into the Drive manifest.

The initial current-runtime build crashed during extension compilation; the logs did not establish a cause. A clean runtime with one compilation worker recovered successfully. The compatibility patch adds only `<cstdint>` to the original rasterizer header. Environment: Python 3.13.16, PyTorch 2.11.0+cu130, CUDA 13.0, Tesla T4.

## Held-out test results

All spectrum metrics below refer to normalized, clipped log-power targets. Peak error compares predicted and measured strongest beam directions; it is not a ground-truth path-angle error.

| Method | MSE (lower is better) | PSNR | Median peak error |
|---|---:|---:|---:|
| Conditional Gaussian adaptation | 0.008760 | 20.57 dB | 16.14 degrees |
| Mean training spectrum | 0.012765 | 18.94 dB | 15.48 degrees |
| Nearest training position | 0.009425 | 20.26 dB | 8.40 degrees |
| Position-only MLP | **0.005378** | **22.69 dB** | **7.14 degrees** |

The Gaussian adaptation improves spectrum MSE over mean and nearest-position baselines, but the position MLP is clearly stronger. Its peak-direction result is also worse than the baselines. This run establishes an executable pipeline, not a demonstrated benefit from Gaussian geometry. Further development must use validation data; this test set has now been observed and must not silently become a tuning set.

## Saved outputs

Google Drive root: `MyDrive/RF3DGS_DICHASUS`.

- `raw/`: verified measurements, specification, catalog and per-recording calibration.
- `processed/`: calibrated CSI, compact inference metadata, explicit split IDs and scene initialization.
- `code/`: stage scripts.
- `reports/`: finite-data audit, target definition, geometry transform, build/training logs and plots.
- `pilot_v1/`: `best.pt`, `latest.pt`, baseline weights, numeric validation/test predictions, metrics and held-out plots.
- `RF3DGS_DICHASUS_Measured_Pilot.ipynb`: clean notebook generated from the stage scripts; uses isolated subprocesses to release memory between stages.

`predict.py --tx X Y Z` loads the saved model for a transmitter position in original dataset meters. It predicts only the original two array views. No new-receiver or new-building generalization is established. Run without `--tx` for an independent checkpoint reload comparison against a saved test prediction.

Storage recovery: a fresh mount reported only about 28 MB free on Drive, and the large full target file was absent despite having been usable in the original runtime. Raw data, calibrated CSI, checkpoints, split IDs and held-out numeric predictions persisted. Large regenerable targets now use `/content/RF3DGS_DICHASUS_runtime`; rerun target generation after a runtime reset. Inference uses compact metadata and does not require the large target file. No unrelated Drive files were removed.

## Remaining research work

Validate additional same-configuration recordings with their own calibration files and a new untouched evaluation set; compare a geometry-free Gaussian ablation; improve peak-direction fidelity; run multiple seeds; quantify calibration and beamforming uncertainty. Only dc41 has been downloaded and trained so far. The separate custom-dataset/Nerfstudio/Blender/Sionna project has not been started.

## Sources

- [Official RF-3DGS repository](https://github.com/SunLab-UGA/RF-3DGS)
- [DICHASUS dcxx dataset and antenna specification](https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/)
- [Official calibration tutorial: front-view assignments](https://dichasus.inue.uni-stuttgart.de/tutorials/tutorial/calibration/)
- [Matching simplified hallway and calibration reference](https://github.com/NVlabs/diff-rt-calibration)

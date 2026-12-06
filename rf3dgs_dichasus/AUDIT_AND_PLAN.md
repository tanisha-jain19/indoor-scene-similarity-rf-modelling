# DICHASUS dcxx / official RF-3DGS compatibility audit

Date: 2026-10-30. Status: source and measurement-spec audit complete; cloud data audit pending Drive mount. No training results yet.

## Scope agreed with user

Prioritize measured dcxx. Develop a TX-conditioned research adaptation based on the official RF-3DGS repository. Explicitly distinguish it from an unmodified reproduction. No simulated replacement labels.

## Verified evidence

- Official source cloned into vendor/RF-3DGS at commit `332ca7e16525ffc3ac95667b328a64c6bed090e7`.
- `gaussian_renderer/__init__.py::render` consumes camera pose and Gaussian parameters, with no transmitter-position input. SH features depend on camera-to-Gaussian directions.
- Paper sections IV and V describe fixed illumination from one TX and varied receiver array poses: https://arxiv.org/html/2411.19420v1
- dcxx spec has two fixed 4x8 arrays, 3.438 GHz carrier, 50 MHz bandwidth, tracked moving transmitter. Array calibration is not guaranteed between arrays; small files with limited LoS can also have imperfect offset estimates.
- Same physical camera pose in the official static renderer produces the same image, regardless of the moving TX in dcxx. Assigning its changing spectra to that same pose creates conflicting targets. A single fixed array also produces zero camera-center extent in the default scene normalization.
- Reciprocity swaps link direction but does not supply unmeasured arrival angles at the mobile endpoint. Fixed-array arrival angles become departure angles at that same array in the reciprocal link. They cannot be attached to a mobile-endpoint pinhole camera.
- Visual geometry does not create missing measured angular information. Model-derived path inference would require a separate method and validation.
- `train.py` treats every `--start_checkpoint` as visual-to-RF transfer: clears RF SH features and freezes geometry. A separate resume mode is required for interruption-safe RF training.

## Initial data

Select dc41 for bounded audit: no obstacles; 66 dB receiver gain; 1,723,122,204 bytes; DaRUS file ID 269460; MD5 34976be5593101913999ec5fd8f6587c. It follows a T-Rex trajectory, so it is not sufficient alone to establish area-wide generalization. Use dc40/dc43/dc44 of the same configuration later for broader spatial coverage, with spatial grouping across recordings. Never treat a 128-record prefix audit as a representative training sample.

## Proposed implementation, requiring experiments

1. Download verified dc41 directly in Colab to Drive, inspect actual tensor schema, positions, finite values, calibration assets and array conventions.
2. Compute conventional beamforming spectra per array using calibrated/reordered CSI. Preserve linear power and numeric arrays; define frequency aggregation and train-only display normalization. Validate sign, axes, ordering, front/back ambiguity and LoS peak directions before modeling. MVDR is a later comparison if covariance estimates are reliable.
3. Keep RF camera origins at physical array centers. Condition Gaussian radiance (and only if justified, attenuation) on normalized TX coordinates. Retain official rasterizer, geometry representation and training structure; add a small conditional network and explicit geometry-based scene extent. This is a new conditional model, not established equivalent RF-3DGS.
4. Initialize scene geometry from matching hallway scene with documented transforms; account for simplified geometry and rendered visual supervision. Learn geometry cautiously given only two RF observation origins.
5. Validate differentiability, TX input sensitivity, tiny-subset overfit, save/resume equivalence and renderer compatibility. Require a held-out-position baseline comparison before scaling.
6. Use grouped spatial train/validation/test splits with exclusion distances; fit normalization only on training. Compare against mean spectrum, nearest-neighbor and position-conditioned MLP; test geometry contribution. Report normalized spectrum errors and angular peak errors, plus limitations of band-averaged spectrum targets. Do not claim full complex CSI recovery.
7. Save code, environment versions, split manifests, measured-target definitions, checkpoints, numeric metrics and plots to Drive. Report failures and limitations alongside successful results.

## Cloud session

Notebook: https://colab.research.google.com/drive/1gCoriGiRkUQEtme7N1AXNqsug6LL8RSe

Local cloud audit script: `colab_data_audit.py`. Downloads with byte count/checksum checks and resumable partial files, saves catalog/spec/report to `/content/drive/MyDrive/RF3DGS_DICHASUS`. Parsing has only been syntax checked locally; cloud execution must verify actual serialization.

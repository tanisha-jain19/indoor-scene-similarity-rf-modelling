# DICHASUS dcxx TX-conditioned RF3DGS experiment

This guide describes the implemented experiment. It is not evidence that the
full run has completed. Completion and measured results must be read from
`FULL_RUN_REPORT.md` and `reports/full_results.json`, then independently verified.

## What the experiment predicts

Input: a transmitter position in the original dataset coordinate system and a
known scene/gain condition. Output: one 32 × 64 directional power map for each of
the two original fixed receiver arrays.

The targets come from measured CSI. They are conventional beamforming power
maps averaged over 64 selected subcarriers, converted to log power and normalized
using training records. They are not photographs, complex CSI predictions, or
calibrated received-power values in dBm.

## How it uses RF3DGS

The experiment builds the official RF-3DGS repository at commit
`332ca7e16525ffc3ac95667b328a64c6bed090e7`. A small `<cstdint>` include fixes a
CUDA 13 compilation incompatibility. Rendering uses its Gaussian rasterizer.

A transmitter-conditioned neural network supplies Gaussian radiance through the
renderer’s `override_color` input. It receives transmitter position, Gaussian
position, transmitter direction/distance and receiver viewing direction. The
network and Gaussian opacity are learned. Gaussian positions, scales and
rotations are fixed from the supplied Blender scene. There is no RGB pretraining
or densification in this adaptation.

The receivers remain at their measured fixed positions; the transmitter is not
mislabelled as a moving receiver. The correct description is **a TX-conditioned
research adaptation using the official RF3DGS renderer**, not an unmodified
reproduction of the paper.

## Dataset coverage and storage

The manifest covers all 21 recordings and 426,864 raw records. Raw downloads total
224,112,991,008 bytes, so the complete raw collection cannot fit in a free 15 GiB
Drive. The pipeline stages one recording on Colab temporary disk, verifies its
published checksum, processes it, verifies the saved Drive artifact, and then
removes only that recording’s temporary raw file. Drive retains processed
targets, calibration, geometry, code, splits, checkpoints and predictions.

All raw records are audited. Records with non-finite input fields are explicitly
listed. Spatial guard exclusions and held-out data are not counted as training
records. “Full dataset coverage” does not mean training on the held-out test set.

## Five models

| Model condition | Recordings |
|---|---|
| Empty hallway, 58 dB gain | dc01, dc02, dc04 |
| South-west blocker, 58 dB gain | dc10–dc15 |
| North-west blocker, 58 dB gain | dc20, dc21 |
| North-west blocker, 66 dB gain | dc30–dc34 |
| Empty hallway, 66 dB gain | dc40–dc44 |

These are separate models for known scene and gain conditions. Results do not
establish generalization to a new building, new receiver locations or a new
blocker arrangement.

## Training and evaluation

Positions are grouped into 1 m XY cells and assigned by a fixed hash to train,
validation and test groups. The split is shared across recordings. Cells visited
in the earlier dc41 pilot are forced into training, and a 0.25 m cross-split
guard removes nearby records. Actual counts and minimum distances are saved.

Normalization uses each condition/array’s training-only 99.9th percentile log
power. Values are clipped to a 40 dB window and mapped to [0,1]. Each model runs
two full epochs over its accepted training records, using both receiver arrays
at every step. Checkpoints allow interrupted training to resume.

Model selection uses a fixed validation probe; the test set is evaluated after
selection. Comparisons include the training mean, nearest training position and
a position-only MLP on the same split. Reported metrics include normalized
log-power MSE, MAE, PSNR and median peak-direction error. Higher PSNR and lower
MSE/MAE are better for this target definition. A baseline beating the Gaussian
model remains a valid result and must be reported.

An independent inference process reloads each selected checkpoint and compares
its prediction against a saved test prediction. This verifies checkpoint
deployment consistency; it does not by itself establish prediction accuracy.

## Running and recovering

Use the existing setup notebook’s dedicated sequential resume cell. Do not run
all historical cells: they include old launchers. The clean
`RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb` is also saved in the Drive project for
reproduction.

After a runtime disconnect:

1. Connect a GPU runtime and mount the intended Drive account; the user completes
   any authentication or consent dialog.
2. Inspect saved reports, checkpoint progress and active processes. A saved
   `running` status can be stale after a runtime or Drive failure.
3. Do not launch a duplicate worker. With no active worker, resume the required
   stages. Preprocessing verifies completed targets before reusing them.
4. Preserve existing checkpoints and dataset metadata. Diagnose an actual error
   before changing scientific settings or regenerating data.
5. After the pipeline finishes, run `verify_completion.py` to audit artifact
   hashes, raw-record accounting, training traversal, prediction coverage,
   inference checks and the final report.

The timer was removed at the user’s request. Continuation now takes place in the
active chat; after an assistant usage limit, the user can request resume. Colab
execution may continue independently while its runtime remains available. This
does not guarantee that a disconnected or expired runtime keeps working.

## Output locations

Drive project: `MyDrive/RF3DGS_DICHASUS_DCXX`.

| Location | Contents |
|---|---|
| `metadata/` | Manifest, original scene, geometry variants, calibration, cameras and spatial split |
| `processed/` | Per-recording measured target maps and associated record metadata |
| `checkpoints/<condition>/` | Latest/best checkpoints, metrics, prediction arrays and inference check |
| `reports/` | Download/processing logs, stage status, figures and final machine-readable results |
| `FULL_RUN_REPORT.md` | Human-readable final results, sources and limitations |

The earlier pilot report concerns dc41 only. Do not use its metrics as full-dcxx
results. The final report is publishable as an experiment report only after all
21 audits, all five evaluations and all five independent inference checks pass.

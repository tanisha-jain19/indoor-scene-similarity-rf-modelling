# WRF-GS+ on your fullroom scene

Use `WRFGS_Fullroom_Colab.ipynb` in Google Colab. Select a **T4 GPU runtime** and run cells in order. Upload the accompanying `WRFGS_Fullroom_Package.zip` when the notebook requests it. You do not need to paste the Python files into separate cells: the notebook runs them for you.

## Completed Colab run: 14 September 2026

Executed on a Colab T4: installation, CPU numerical checks, CUDA forward/backward smoke test, 10,000 training updates and fresh-process final evaluation. The existing 600 Sionna images were reused after verifying their hash, dimensions, finite values and train/validation/test split. Saved LOS and convergence checks passed.

Final test: **MAE 0.018261, SSIM 0.862078**, median warmed GPU inference **7.491 ms**, 90 reserved examples. Validation selected iteration 5,000. Nearest-position baseline MAE was 0.020114; mean-image baseline MAE was 0.049067. These are normalized RF image metrics, not accuracy percentages. Results and checkpoints are in `MyDrive/WRFGS_fullroom`; the complete archive is `MyDrive/WRFGS_fullroom_results.zip`. The clean notebook has empty outputs for reruns; the executed notebook and saved report contain the evidence.

Colab fixes: pip 25.0.1, explicit GCC 12 and environment PATH for CUDA compilation; removed an unsupported point-cloud `normals` argument; converted loaded transmitter positions to float32. Subprocess failures now show their output and stop execution.

## The experiment we chose

| Choice | Setting and reason |
|---|---|
| Room | `fullroom`: the actual supplied room, with all ten mesh objects and explicit concrete/wood/metal assignments |
| Geometry | About 8.15 m by 5 m; about 3 m high. The exported scene is Y-up. It has no ceiling mesh; we do not invent one. |
| Material file | `fullroom_materials.xml`, not the all-concrete `fullroom_radio.xml`. The existing material mapping is a simplified assumption, not a measurement of real furniture. |
| Receiver | One fixed 4x4 array at exported coordinates `[0.85, 1.2, -4.2]` metres |
| Array | Half-wavelength spacing, isotropic V-polarised elements, zero orientation; array lies in Sionna's Y-Z plane |
| Transmitter | One antenna, moved to 600 reproducibly sampled positions at Y=1.2 m |
| Frequency | 3.5 GHz, chosen for this new experiment; not claimed to match the old simulation |
| Propagation | LOS and up to 3 specular interactions; diffuse reflection, transmission/refraction and diffraction OFF for the first controlled baseline |
| Target | 90x360 normalised linear Bartlett spatial-power image at the carrier frequency |
| Split | 420 train, 90 validation, 90 final test; all positions separated by at least 15 cm |
| Starting model | Authors' WRF-GS+ Gaussian model, deformation network and RF CUDA renderer; custom training/data adapter |
| Training | 8,000 initial Gaussians; density growth capped at 16,000; first training budget 10,000 iterations |
| Model selection | Lowest validation MAE; final test excluded from training and model selection |
| Evaluation | MAE, SSIM, warmed GPU inference time; compare against nearest training location and mean training image |

The number of examples and iterations is a practical starting budget, not a guarantee of good accuracy. All test positions are in the same room and at the same height: this evaluates interpolation in this setting, not new rooms or arbitrary heights.

## End-to-end sequence

1. **Open notebook and select T4 GPU.** Run the GPU check. If no GPU is assigned, stop and obtain a GPU runtime.
2. **Mount Google Drive and upload the package ZIP.** Code is extracted under `/content/wrfgs_one_room`; simulation and results go to `/content/drive/MyDrive/WRFGS_fullroom`. Drive keeps the outputs if Colab disconnects. The notebook rejects unsafe ZIP paths and verifies packaged source checksums.
3. **Install a separate environment.** Python 3.11, PyTorch 2.6.0/CUDA 12.4, Sionna RT 1.2.1, and the authors' custom CUDA extensions. We use a separate Python executable rather than altering Colab's kernel environment. The notebook requires an installed CUDA 12.x compiler and checks it. If the compiler has a different major version, stop and share the error rather than forcing incompatible binaries.
4. **Run runtime smoke tests.** The authors' supplied RF example is passed through their Gaussian/deformation/renderer code for three gradient updates with a reduced initial point count. This tests CUDA forward/backward and gradients; it does not reproduce their training results.
5. **Prepare and inspect the room plan.** The code checks actual mesh bounds, puts the RX and TX samples in free space using conservative object bounding boxes, and plots the training/validation/test locations. Shaded furniture footprints can have TX positions above them because phones at 1.2 m may be above low furniture. No floor-plan reconstruction or Blender re-export is needed.
6. **Generate eight pilot RF examples.** A separate empty-scene LOS test first compares the Sionna result with an analytic array response, checking the direction convention and array ordering. A doubled-ray check then tests stability for one pilot example. Inspect the RF plots and loaded material properties.
7. **Generate all 600 examples.** Each completed example is cached immediately. The same command resumes after interruption; it does not rerun completed samples. If you change physical settings or the scene, use a new output folder to avoid mixing experiments.
8. **Train WRF-GS+.** Every 500 iterations the script checks validation accuracy and saves `last.pt` and, if improved, `best.pt`. Both contain Gaussian and deformation parameters. The original repository's point-cloud-only export would not be enough for our full model.
9. **Inspect validation results.** The default is 10,000 iterations. If validation remains poor or is still improving, resume to 20,000, then at most 30,000 using the supplied optional command. Do this before final testing. If it is flat or unstable, investigate instead of running indefinitely.
10. **Reload the best checkpoint and run the final test.** This runs in a new Python process. It writes reference/prediction/error pictures, all metrics, baseline comparisons and a mentor report with actual results filled in.
11. **Archive the run and explain it to sir.** The notebook produces an archive in Drive containing scene/settings, raw paths, datasets, complete model checkpoints and evaluation outputs. Download that archive if desired.

## What each RF image means

Each pixel asks: "What power would a conventional beamformer see when looking in this direction?" It does not show a location on the floor plan.

The generator obtains complex **baseband** channel coefficients via `paths.cir(normalize_delays=False)`. This includes the carrier-delay phase. It sums paths coherently at each antenna, so contributions can reinforce or cancel. It scans an array steering vector over the directions and computes `|steering.conjugate() @ channel / number_of_antennas|^2`.

Every image is divided by its own peak, so this first model learns **relative angular shape**, not absolute received power. The raw baseband path coefficients and normalisation peak are retained. A planar array of isotropic elements has front/back ambiguity; mirrored peaks can be a property of this array, not a plotting bug. This is a basic conventional-beamformer target, not an exact recreation of the paper's measurement processing.

The implementation's angular convention is checked from the pinned CUDA source: longitude = `atan2(x,z)`, latitude = `asin(y/r)`, with receiver-centred, unrotated coordinates. Its 90 rows span -90 to +90 degrees and its 360 columns span -180 to +180 degrees. This is the **actual code's full-sphere convention**, which differs from the earlier conceptual description of a hemispherical RF image. We retain the code's convention consistently rather than silently mixing it with the paper's diagram. Image resolution is not the angular resolving power of the antenna array.

## Code locations and commands

All commands below run **inside Colab**, through the prepared notebook, not Windows PowerShell or Blender's Python console. `PY` is the isolated Python path set by the notebook; the working directory is `/content/wrfgs_one_room`.

```python
run([PY, 'verify_runtime.py'])
run([PY, '-m', 'unittest', 'test_rf_math.py', '-v'])
run([PY, 'generate_data.py', 'prepare'])
run([PY, 'generate_data.py', 'pilot'])
run([PY, 'generate_data.py', 'all'])
run([PY, 'train_room.py', 'train', '--iterations', '10000'])
# If interrupted, resume to the same target:
run([PY, 'train_room.py', 'train', '--iterations', '10000', '--resume'])
# Optional extension based on validation, before final test:
run([PY, 'train_room.py', 'train', '--iterations', '20000', '--resume'])
run([PY, 'train_room.py', 'evaluate'])
```

The notebook automatically adds `--resume` when a last checkpoint exists. When reconnecting after a runtime reset, rerun mounting, extraction, environment setup and checks; cached simulation data and saved training live in Drive. Installation/code are in temporary `/content`, while your run directory is persistent.

## Files to show your mentor

- `room_plan.png`: the exact scene and sampled positions.
- `pilot_rf_images.png`: examples of simulated RF targets.
- `config.json` and `materials.json`: assumptions and repeatable settings.
- `evaluation/validation_curve.png`: validation behaviour during training.
- `evaluation/comparisons.png`: Sionna reference / model prediction / error for predetermined test samples.
- `evaluation/metrics.csv` and `summary.json`: actual final-test metrics and simple baselines.
- `evaluation/mentor_report.md`: a factual summary with measured values inserted by the script.

## What counts as success

**Execution completed:** simulation is finished, training ran, and a fresh process reloaded the complete model and evaluated all 90 test samples without numerical errors.

**Useful prediction demonstrated:** also inspect the reference/prediction images and compare MAE/SSIM with the two simple baselines. The report explicitly states whether model MAE beats both baselines. There is no universal SSIM threshold that proves success, and the notebook does not fabricate one. If the model is worse than a simple baseline, say the implementation ran but prediction quality needs improvement.

Inference time measures warmed model + renderer GPU work. It excludes dataset creation, training and file loading. Do not compare it unqualified with total simulation time or claim the model is more accurate than Sionna when Sionna supplied the labels.

## Suggested explanation after an actual successful run

"I used our existing fullroom scene and generated RF spatial spectra in Sionna at 600 transmitter positions with a fixed receiver array. I adapted the official WRF-GS+ implementation to these data, trained on 420 positions, selected the checkpoint using 90 validation positions, and evaluated on 90 unseen positions. The outputs are predicted directional RF images, accuracy metrics and inference time. This first experiment predicts normalised simulated RF patterns within one room."

Add measured values from the generated report, and state honestly if the baselines are stronger. Until those cells finish, say **"I have prepared the one-room pipeline and am running/validating it"** instead.

## Troubleshooting

- **No CUDA GPU / `nvcc` missing:** select a GPU runtime. Installation needs the CUDA compiler as well as a GPU driver.
- **Extension build fails:** retain the full setup error; do not install the ordinary optical rasteriser as a replacement. The included RF-specific CUDA source is essential.
- **CUDA out of memory:** restart the runtime to clear GPU state; use `--points 4000` in a NEW run folder for a smaller fresh model. A resume retains the checkpoint's existing point count. Sionna and PyTorch run in separate processes to release memory between stages.
- **Free-space check, convergence check or material check fails:** stop at that cell. Share the error and pilot outputs; do not train on questionable data.
- **Training interruption:** rerun with `--resume`. Checkpoints save every 500 updates. A failed session can lose updates since the last checkpoint, but not the entire run.
- **Poor validation:** inspect labels, variation and learning behaviour before increasing training. No code package can guarantee research accuracy in advance.

## Provenance and adaptations

WRF-GSplus commit: `e564f3184463717ae08660a8b7232c6318c73ca6`. Core Python and CUDA files are included unchanged, with their original licenses. Our scripts wrap these modules, reduce initial point count, bound density growth for Colab, use floating-point RF targets, and provide full checkpointing and explicit validation/test separation. They do not replace the model with an MLP or use the optical rasteriser. No upstream benchmark score is asserted.

Sources: [WRF-GS+ authors' implementation](https://github.com/wenchaozheng/WRF-GSplus), [paper](https://arxiv.org/abs/2412.04832), [Sionna RT 1.2.1 source](https://github.com/NVlabs/sionna-rt/tree/v1.2.1). The old 80-D embeddings and similarity matrices are not training inputs for this experiment.

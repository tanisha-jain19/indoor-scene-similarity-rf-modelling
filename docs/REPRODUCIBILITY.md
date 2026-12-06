# Reproducing the work

## CPU inspection and analytical checks

Use Python 3.11 or 3.12, create a virtual environment, and install the root `requirements.txt`. From the repository root:

```bash
python scripts/check_repository.py
python scripts/run_cpu_checks.py
python scripts/check_repository.py --verify-hashes
```

The first command checks original project Python syntax without importing GPU libraries, checks notebooks as JSON, validates local numerical evidence and verifies required paths. The second runs the original surrogate and WRF-GS analytical tests in separate working directories. Hash verification reads every included asset and may take longer.

The root requirements support CPU analysis and the analytical checks; they are not a combined CUDA training environment. The historical `environment_final.txt` captures an entire Colab image and should not be installed wholesale on Windows.

## GPU experiments

| Workstream | Notebook / instructions | Environment |
|---|---|---|
| WRF-GS+ | `wrfgs_one_room/WRFGS_Fullroom_Colab.ipynb`, `START_HERE.md` | Prepared Linux/Colab environment: Python 3.11, Torch 2.6.0/CUDA 12.4, Sionna RT 1.2.1, GCC 12; built by `setup_colab.py` |
| Surrogate | `rf_surrogate/RF_Surrogate_Room_Generalization.ipynb` | Sionna RT 1.2.1, scikit-learn 1.6.1 and notebook-managed dependencies; source ZIP required by notebook |
| Follow-up | `followup.py --help`, `PROTOCOL.md`, `saved_results/REVIEW_RESULTS.ipynb` | Requires the complete original surrogate run for retraining; saved outputs can be inspected independently |
| Measured DICHASUS pilot | `rf3dgs_dichasus/RF3DGS_DICHASUS_Measured_Pilot.ipynb` | Historical successful run: Python 3.13.16, Torch 2.11.0+cu130, CUDA 13.0, T4; custom renderer compilation |
| Larger DICHASUS | `rf3dgs_dichasus/full_dcxx/RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb`, `EXPERIMENT_GUIDE.md` | Separate measured-data pipeline, stage-specific storage and CUDA setup |
| Room reconstruction | `room_dataset_framework/README.md`, `BASIC_DEMO_REPORT.md`, setup scripts | COLMAP/Nerfstudio/Blender; completed RF demo used Sionna RT 2.2.0 |

Do not install these incompatible historical stacks into one environment. The original setup scripts specify their expected compiler and CUDA versions; read their checks before execution. Repository preparation does not promise compatibility with a future Colab image.

## What can be reproduced from this checkout alone?

- CPU analytical checks; scene bounds/split checks; saved result tables and diagrams.
- Inspection of all included raw-path NPZ/CSV assets and result predictions.
- Construction of the supplied source packages, subject to the original packaging scripts' local path expectations.
- Fresh GPU experiments after installing their documented environments, obtaining the required public/Drive inputs, and providing compute/storage.

The checkout alone does not supply remote-only model checkpoints, the entire raw DICHASUS collection, or the personal source video. Use [DATASETS.md](DATASETS.md) to locate those gaps. Do not fabricate missing files or infer completion from an old status message.

## Integrity and safe model loading

Use `--verify-hashes` after cloning or downloading. Text checksums normalize line endings without changing character encoding; binary checksums use exact bytes. Pickle, joblib and PyTorch checkpoint files can execute code during loading; only deserialize trusted artifacts. The repository checks read numeric and metadata evidence without deserializing model files or running notebook cells.

## Validation performed for this GitHub preparation

Actual local results, runtime versions and checks are recorded in [VALIDATION.md](VALIDATION.md). The GitHub Actions workflow runs CPU verification only; an Actions pass is not a rerun of Sionna, Gaussian training or reconstruction.

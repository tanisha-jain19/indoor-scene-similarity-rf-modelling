<div align="center">

# Indoor Scene Similarity and Radio Propagation Modelling

**Airtel Digital Internship · Research code, datasets, experiments and evidence**

Tanisha Jain · Project Intern, Data Science Team · 25 May–20 November 2026

**Python · Jupyter Notebook · Google Colab · Blender · Sionna RT · Machine Learning · RF Gaussian Splatting · Nerfstudio**

[![CPU verification](https://github.com/tanisha-jain19/indoor-scene-similarity-rf-modelling/actions/workflows/verify.yml/badge.svg)](https://github.com/tanisha-jain19/indoor-scene-similarity-rf-modelling/actions/workflows/verify.yml)

[Project guide](docs/PROJECT_GUIDE.md) · [Results](docs/RESULTS.md) · [Run the code](docs/REPRODUCIBILITY.md) · [Data catalogue](docs/DATASETS.md)

</div>

## Research question

How well do indoor scene representations capture radio propagation differences, and how far can learned models approximate simulation or measured directional RF patterns?

This internship investigates that question through linked experiments: geometry and Fourier representations of furnished rooms, Sionna channel descriptors, fast RF surrogates, RF Gaussian splatting, public measured-data evaluation, and a room reconstruction prototype. Each experiment retains its own assumptions, splits and evidence.

![Research workflow](docs/assets/workflow.svg)

## Explore the work

| Workstream | What is included | Start here |
|---|---|---|
| Scene similarity | 11 Blender variants, object-coordinate CSVs, scene vectors and distance/Fourier heatmaps | [Geometry archive](Fourier-20260911T075117Z-1-001/Fourier) |
| RF similarity | Sionna scene exports, saved paths, descriptors, embeddings and similarity matrices | [RF archive](Sionna%20Room-20260911T075059Z-1-001/Sionna%20Room) |
| WRF-GS+ adaptation | One-room data generation, custom training adapter, numerical checks and Colab notebook | [Experiment guide](wrfgs_one_room/START_HERE.md) |
| RF surrogate | Geometry/link features, descriptor regression, standalone inference and matched timing | [How it works](rf_surrogate/HOW_IT_WORKS.md) |
| Controlled follow-up | Separate model heads, validation diagnostics, saved predictor and numeric results | [Final report](rf_surrogate_followup_20261004/saved_results/FINAL_REPORT.md) |
| Public dataset audit | Measured/simulated label audit, metadata, calibration and a downloaded LiDAR/RSSI archive | [Dataset shortlist](dataset_search_20261027/SHORTLIST_AND_RECOMMENDATION.md) |
| Measured RF-3DGS | Calibrated DICHASUS pilot and a larger one-condition demonstration | [Pilot report](rf3dgs_dichasus/PILOT_REPORT.md) · [Larger experiment](rf3dgs_dichasus/full_dcxx/README.md) |
| Room capture framework | Video-to-reconstruction scripts, Blender review, cleaned mesh and dimension-based RF demo | [Demo report](room_dataset_framework/BASIC_DEMO_REPORT.md) |

Original directory names are retained because scripts, notebooks and manifests refer to them. [The project guide](docs/PROJECT_GUIDE.md) provides a readable map across those directories.

## Selected findings

| Experiment | Saved result | Scope and interpretation |
|---|---|---|
| WRF-GS+, simulated fullroom | Test MAE **0.018261**, SSIM **0.862078** | 90 held-out positions in one room; peak-normalized directional images |
| Original fast RF surrogate | Path-gain MAE **2.664111 dB** | 320 test links across two held-out configurations of a shared room geometry |
| Surrogate follow-up | Path-gain MAE **2.187291 dB**; delay MAE **1.280075 ns** | Gain/fraction errors improved; delay, embedding quality and runtime regressed |
| DICHASUS dc41 pilot | Gaussian MSE **0.008760**; position-MLP MSE **0.005378** | The simpler MLP performed better on normalized measured-data targets |
| DICHASUS empty-hallway demo | Gaussian MSE **0.009146**; position-MLP MSE **0.008250** | 8,347 test records; one condition completed, not all five planned conditions |
| Room RF demonstration | **81/81** links passed consistency checks | Simulated empty-room proxy; captured mesh remains unscaled |

See [results and evidence](docs/RESULTS.md) for exact sources, baseline comparisons and timing definitions. These are different tasks and target scales; their numbers should not be ranked against one another. Image metrics are not accuracy percentages or absolute received power.

<table>
<tr>
<td width="50%"><img src="Fourier-20260911T075117Z-1-001/Fourier/Fourier_Heatmap.png" alt="Saved Fourier scene-similarity heatmap" width="100%" /></td>
<td width="50%"><img src="rf3dgs_dichasus/heldout_comparison.png" alt="DICHASUS pilot held-out measured and predicted RF maps" width="100%" /></td>
</tr>
<tr><td align="center">Scene representation comparison</td><td align="center">Measured-data RF prediction</td></tr>
</table>

## Start locally

Use Python 3.11 or 3.12 for the documented CPU environment. From the repository root:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check_repository.py
python scripts/run_cpu_checks.py
```

The checks inspect saved evidence and run the existing analytical RF tests. They do not retrain models or run Sionna/CUDA. GPU workflows use their individual notebooks and environments; [reproduction instructions](docs/REPRODUCIBILITY.md) explain the differences.

## Files, datasets and reports

- Available local source, scene assets, numeric datasets, saved results and deliverables are retained in their original workstreams.
- [The data catalogue](docs/DATASETS.md) distinguishes files present here from outputs referenced only on Google Drive or at their original public hosts. A local source package is not a complete trained-run archive.
- [The file inventory](docs/inventory/README.md) accounts for included files and local-only material, with SHA-256 hashes for uploaded files.
- Reports, editable sources, slides and handover packages are under [output](output). They are internship deliverables; older status notes may predate the newer evidence summarized here.
- Temporary build trees, installed libraries, browser consent screenshots and historical recovery state stay local. No original file is deleted during repository preparation.

## Research limits

The room variants mostly share wall geometry; no experiment establishes reliable transfer to unrelated buildings. The surrogate's 80-dimensional embeddings remain unreliable. The Gaussian models are documented research adaptations using upstream renderers, rather than unmodified paper reproductions. The personal-room RF labels come from a dimension-based empty-room proxy, not the reconstructed mesh. The complete five-condition DICHASUS experiment is not claimed as finished.

## Attribution and reuse

This repository documents internship work by Tanisha Jain in the Airtel Digital Data Science Team. It does not imply official Airtel publication or endorsement. Internship supervision and acknowledgements are recorded in the supplied reports.

Third-party implementations and data keep their own licenses and credits; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). No blanket open-source license is assigned to internship-owned work or to the combined collection. See [LICENSE](LICENSE) before reuse.

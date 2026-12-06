# Data catalogue

Local presence and experimental use are separate. This catalogue describes the supplied workspace; a mention of Google Drive does not mean its contents were downloaded into this repository.

| Collection | Local assets | Important limits |
|---|---|---|
| Blender scene family | 11 `.blend` files, 11 extracted-object CSVs, 11 scene-vector CSVs, `scene_vectors.pkl` and heatmaps in the Fourier archive | Variants of a shared room family; original extraction scripts were not separately found in that folder |
| Early Sionna work | Scene XML/PLY files, 11 raw-path NPZ files and RX summary CSVs, normalized embeddings, PCA/similarity and robustness CSVs | Labels are simulated; different summary quantities must retain their units |
| WRF-GS+ | Source, scene assets, notebook and delivery ZIP | The complete 600-image training run/checkpoints are referenced at `MyDrive/WRFGS_fullroom`; local source package is not that results archive |
| RF surrogate | Source, 11 scene variants, source ZIP and result summary | Consolidated reference training data and original trained models are referenced at `MyDrive/RF_Surrogate_20260923`; not independently found as a complete local run |
| Surrogate follow-up | `saved_results/`: predictor `.joblib`, test predictions, 80-D embeddings, validation diagnostics, per-target errors, benchmarks and original archive | Reuses baseline labels; test configurations were already observed; model deserialization requires trusted files and a compatible environment |
| Indoor LiDAR/RSSI public release | `dataset_search_20261027/pcd_rssi_toolbox.zip`, source README, checksum manifest and archive audit | 1,027 measured RSSI readings versus 1,060 processed populated cells; filled entries are not independent measurements |
| Campus public dataset audit | Station catalogue, README and provenance audit | Bulk drive-test measurements and map products are not locally downloaded; measured, simulated and filled labels differ |
| DICHASUS | Specification/catalogue/calibration snapshots, scene geometry, scripts, pilot metrics and larger demo metrics | Complete raw CSI files and processed training tensors remain at the original host/Drive; all 21 raw files are not bundled locally |
| Personal room | Reconstruction/cleanup scripts, Blender/PLY review assets, SQLite recovery snapshot, room demo ZIPs and project settings | Personal capture; raw video and full visual training run are not locally present; reconstructed geometry remains unscaled |
| Reports and evidence | `output/`: report PDFs, editable TeX sources, figures, slides, evidence copies and delivery ZIPs | Contains personal academic details and historical document snapshots; review before public redistribution |

## Original public sources and attribution

- DICHASUS: [dcxx dataset](https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/), [DaRUS release](https://darus.uni-stuttgart.de/dataset.xhtml?persistentId=doi:10.18419/DARUS-3831). The local audit records CC BY 4.0; retain the release's exact attribution and calibration metadata.
- Matching geometry: [NVlabs/diff-rt-calibration](https://github.com/NVlabs/diff-rt-calibration). The included NVIDIA license limits the supplied work to research/evaluation use; this license is distinct from the measurement-data license.
- LiDAR/RSSI release: [Zenodo version 3](https://zenodo.org/records/20411480). Its local audit records CC BY 4.0, a differing example-notebook checksum and an absent listed requirements file. The downloaded archive is retained unchanged rather than silently repaired.
- Campus release: [Mendeley version 3](https://data.mendeley.com/datasets/7gs87p73sg/3), with the downloaded provenance notes. The local audit records CC BY 4.0.

These links identify sources already documented in the project. Repository preparation did not repeat the full original online dataset audit or authenticate remote Drive content.

## File-level accounting

See [inventory/README.md](inventory/README.md). Uploaded files are hashed; omitted originals have an explicit reason and remain local. ZIP member catalogues expose what is inside retained packages without claiming each package is a full experiment result.

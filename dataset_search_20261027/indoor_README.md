# An Indoor Radio Mapping Dataset Combining 3D Point Clouds and RSSI

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.17804464.svg)](https://doi.org/10.5281/zenodo.17804464)

This dataset combines high-resolution 3D LiDAR point clouds of a multi-room
indoor environment with spatially registered Wi-Fi Received Signal Strength
Indicator (RSSI) measurements collected using a single Access Point (AP).
It is intended to support research on Radio Environment Map (REM)
estimation, indoor wireless propagation modelling, and machine-learning
methods that incorporate physical environment geometry.

The dataset includes 20 unique single-AP setups across two scenarios:
unoccupied office and office during regular working activity (7–10 occupants).
The combination of measured RSSI and accurate 3D geometry allows
investigation of how room layout, walls, furniture and human presence
affect indoor signal propagation.

---

## Quick start

```bash
pip install -r requirements.txt
jupyter notebook example_operations.ipynb
```

`example_operations.ipynb` shows how to load the point clouds, register
them, load and visualise the RSSI data, and fit log-distance path-loss
models per setup.

---

## File manifest

| File                                   | Format       | Description |
|----------------------------------------|--------------|-------------|
| `office_pcd_20250619_134824.ply`       | PLY          | Office point cloud (raw merged scan from the six Avia stations; XYZ only) |
| `corridor_pcd_20250619_134851.ply`     | PLY          | Corridor and elevator-hall point cloud (raw merged scan from three Avia + two VLP-16 stations; XYZ only) |
| `example_registration.ply`             | PLY          | Example combined point cloud after manual office-to-corridor registration |
| `RSSI_raw_data.csv`                    | CSV          | Per-measurement RSSI readings preserving all original Wi-Fi Analyzer fields |
| `WiFi_RSSI_data2025-06-25_11-32-25.h5` | HDF5         | Compiled RSSI data on a 28×30 spatial raster (see schema below) |
| `setups_metadata.csv`                  | CSV          | Per-setup fit results, scenario, occupancy, and room (one row per setup) |
| `lidar_positions.csv`                  | CSV          | LiDAR sensor positions (Tables 2 and 3 of the paper, machine-readable) |
| `example_operations.ipynb`             | Jupyter      | Sample workflows for loading, registration, visualisation, and fitting |
| `RSSI_utils.py`                        | Python       | Loaders and helpers for the RSSI data |
| `RSSI_visual.py`                       | Python       | Plotting and visualisation helpers for RSSI fields |
| `utils.py`                             | Python       | General utilities used by the toolbox |
| `requirements.txt`                     | Text         | Pinned Python dependencies |
| `SHA256SUMS.txt`                       | Text         | SHA-256 checksums for download verification |
| `LICENSE`                              | Text         | CC-BY-4.0 licence text |

---

## Conventions

### Units

| Quantity              | Unit                |
|-----------------------|---------------------|
| Spatial coordinates   | metres (m)          |
| RSSI                  | dBm                 |
| Path loss             | dB                  |
| AP transmit power     | dBm (fixed at 20)   |
| Channel frequency     | MHz                 |

### Coordinate frames

The 3D point clouds (`.ply` files) are stored as per-point XYZ coordinates
without a fixed absolute origin. Users are free to re-anchor the clouds to a different
frame appropriate to their use case.

The point clouds contain XYZ only — no colour, intensity, or normal
attributes — and are provided as raw merged scans without any
downsampling, voxelisation, or outlier filtering applied.

### Setup, scenario, and measurement-point numbering

- Setup identifiers run from **1 to 20**.
- Measurement-point identifiers run from **1 to 53**, distributed on a 2 m
  grid across the office (points 1–30), corridor A (points 31–45) and
  corridor B (points 46–53).
- Scenarios:
  - **Scenario 1 (empty office):** setups 1–12, no occupants.
  - **Scenario 2 (occupied office):** setups 13–20, 7–10 occupants
    engaged in normal working activity.
- Within Scenario 2, four AP positions reuse Scenario 1 placements (1, 18,
  26, 30) to enable direct empty-vs-occupied comparison; four are new
  positions (14, 20, 35, 47).

Per-setup scenario, occupancy, room, and AP location are also available
in tabular format in `setups_metadata.csv`.

---

## HDF5 schema (`WiFi_RSSI_data2025-06-25_11-32-25.h5`)

| Field          | Shape            | Dtype    | Units                   | Description |
|----------------|------------------|----------|-------------------------|-------------|
| `data`         | (20, 28, 30)     | float64  | dBm                     | RSSI per setup over a 28×30 spatial raster at 1 m resolution. Only the 53 measured cells (on a 2 m grid) are populated; intermediate cells are empty and are filled by interpolation only when the toolbox is used for visualisation or REM validation. |
| `indices`      | (20, 28, 30)     | float64  | —                       | Mirrors the spatial structure of `data`; stores the measurement-point identifier (1–53) at the corresponding raster cells (empty elsewhere). |
| `ap_locations` | (20,)            | int64    | measurement-point index | All possible AP placement locations across the 20 setups, given as measurement-point indices (1–53). |
| `setup`        | (20,)            | int64    | —                       | Integer setup identifier (1–20). |

---

## CSV schemas

### `RSSI_raw_data.csv`

One row per individual measurement. Preserves the full set of fields
returned by the Wi-Fi Analyzer Android application, including (but not
limited to) the timestamp, SSID, BSSID, RSSI value (dBm), channel
frequency (MHz), channel number, link speed, estimated distance to AP,
and the setup identifier. The complete column dictionary can be inspected
directly by opening the file or by running the loader in
`example_operations.ipynb`.

### `setups_metadata.csv`

One row per setup (20 rows total).

| Column        | Description |
|---------------|-------------|
| `setup`       | Setup identifier (1–20) |
| `ap_location` | Measurement-point index where the AP was placed for this setup |
| `room`        | Room of the AP location (`Office`, `Corridor A`, `Corridor B`) |
| `occupancy`   | `empty` or `occupied` |
| `n`           | Fitted log-distance path-loss exponent |
| `PL_d0`       | Fitted reference path loss at d₀ = 1 m, in dB |
| `RMSE`        | RMSE of the path-loss fit, in dB |
| `R2`          | Coefficient of determination of the fit |
| `n_points`    | Number of measurement points used in the fit |

### `lidar_positions.csv`

One row per LiDAR sensor (11 rows total, matching Tables 2 and 3 of the
paper).

| Column    | Description |
|-----------|-------------|
| `area`    | `Office` or `Hallway` |
| `sensor`  | Sensor model (`Avia1`–`Avia6`, `VLP1`, `VLP2`) |
| `station` | Station number within the area |
| `x_m`     | X coordinate, metres, in the area's local frame |
| `y_m`     | Y coordinate, metres, in the area's local frame |
| `z_m`     | Sensor height above the floor, metres |

---

## Acquisition timing

The LiDAR scans and the RSSI measurements were collected during the same
2024 measurement campaign. The June 2025 timestamps that appear in the
`.ply` filenames correspond only to the date when the raw scans were
post-processed and exported to PLY format; no structural changes
(partitions, repositioned furniture, etc.) occurred between acquisition
and processing. The deposited point clouds therefore faithfully represent
the environment at the time of the RSSI campaign.

---

## Data integrity

Every file in this deposit has a SHA-256 checksum recorded in
`SHA256SUMS.txt`. To verify a download:

```bash
# Linux / macOS
shasum -a 256 -c SHA256SUMS.txt

# Windows (PowerShell)
Get-FileHash -Algorithm SHA256 <filename>
```

For reference, the SHA-256 checksums of the deposited files are:

```
da6bc8fe6a6a433704bafcfc23559b92840e000c25e7ad2e78ccf17f2a863864  corridor_pcd_20250619_134851.ply
4c76682672700523ae8e9b7e7018b09b1e17e5fdcfcbf9d3cdb60ee2b27f7303  example_registration.ply
7810b05560c92e173b23d91c29133c9d33ca7efee7a38e6e2f6586294894d6e7  office_pcd_20250619_134824.ply
630f9e9125ca153d9c89621c8e16bba02a02fcb5ff0cfd0bcbe33d7286bfb786  lidar_positions.csv
19cdd3f0c15747a9e2b64d7426fb14d1665531f524446575498b7e1f55424e8f  RSSI_raw_data.csv
2dc9b412a1805817a443f29650cdbf29786be22ec2db1c976a617f0f5b9c77c0  setups_metadata.csv
76006cac738f4d86458540dfddc578be84cb4ea53ad0efdd98dcadbb5be38a2b  WiFi_RSSI_data2025-06-25_11-32-25.h5
e710187b47b37089425fadbcf8ffa6b1907dadfba4d329aa8768951623fef170  RSSI_utils.py
414c6c6c3a9d96820134a985e77b2ac78580fa32e9a611182e4129b4b552ca35  RSSI_visual.py
d241eb4f4765d06319144ce99807f28dad6c3feca8c9a6f83e429bebfe934166  utils.py
99a9998e865c0a473048c520d5e190f80de26ba65ae77fa9aa49f646a34d9a11  example_operations.ipynb
d7021552edf9020def27c95f213b11297aafe99061f7227ab8f7467243428439  requirements.txt
```

---

## Licence

This dataset is released under the **Creative Commons Attribution 4.0
International (CC-BY-4.0)** licence. See `LICENSE` for the full text and
<https://creativecommons.org/licenses/by/4.0/> for a human-readable
summary. You are free to share and adapt the material for any purpose,
including commercially, provided you give appropriate credit (see
*How to cite* below).

---

## How to cite

If you use this dataset in your research, please cite both the dataset and
the companion paper:

**Dataset:**
Milosheski, L., Akiyama, K., Bertalanič, B., Hribar, J., Shinkuma, R.
(2025). *An Indoor Radio Mapping Dataset Combining 3D Point Clouds and
RSSI* (v1.0). Zenodo. <https://doi.org/10.5281/zenodo.15791300>

**Paper:**
Milosheski, L., Akiyama, K., Bertalanič, B., Hribar, J., Shinkuma, R.
*An Indoor Radio Mapping Dataset Combining 3D Point Clouds and RSSI*.
Data in Brief, 2026. (DOI to be added on acceptance.)

---

## Contact

For questions about the dataset, contact the corresponding author:
**Ljupcho Milosheski**, Jožef Stefan Institute,
ljupcho.milosheski@ijs.si.

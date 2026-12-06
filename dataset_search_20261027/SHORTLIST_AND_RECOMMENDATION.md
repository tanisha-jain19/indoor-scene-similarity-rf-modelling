# Public RF dataset search and initial audit

Search date: 27 October 2026. Scope: public data for geometry-aware RF prediction with multiple transmitter positions. This is a dataset audit, not a new model experiment. Previous experiments were not modified.

## What was checked

The screening distinguishes measured RF from simulated RF, physical transmitter count from transmitter-location count, available geometry from a release that merely mentions geometry, and real measurements from interpolated/map-filled values. Matching coordinates, antenna/frequency information, output compatibility, download size and licensing were also checked.

Multiple transmitter locations do not require simultaneous transmitters: a device moved to many known positions can supply a location-conditioned training task. If multiple independent radio devices are mandatory, the campus candidate explicitly supplies multiple physical stations. Neither case by itself proves transfer to unseen buildings.

## Shortlist

| Candidate | Multiple TX support | Environment information | Measured RF available | Compatibility and main issue |
|---|---|---|---|---|
| DICHASUS dcxx / institute hallway | One mobile transmitter at tracked XYZ positions; two fixed arrays, 64 receive antennas total | Corresponding simplified Blender/XML/mesh scene is publicly available from NVIDIA's calibration repository | Complex CSI, SNR, timestamps and position-quality information | Closest route to channel/delay research; calibration and bandwidth constraints; large files |
| Indoor Radio Mapping: point clouds + RSSI, Zenodo v3 | 20 sequential AP setups at 16 distinct positions, independently counted in HDF5 | Real office/corridor LiDAR scans and example combined point cloud | 1,027 raw RSSI readings; processed grid contains 1,060 populated cells | Smallest practical indoor candidate; RSSI only; 33 processed values are filled; alignment must be checked |
| Yunnan University campus 5G, Mendeley v3 | 27 physical base stations / 79 PCIs documented in released station catalogue | Terrain and simplified buildings with coordinate metadata | Drive-test RSRP/RSRQ/SINR, plus separately identified Sionna-derived map products | Strong explicit multi-station option; outdoor RSRP task and simplified geometry; avoid mixed-label leakage |

## 1. DICHASUS: best conditional candidate for richer RF descriptors

Primary sources: [DaRUS dataset](https://darus.uni-stuttgart.de/dataset.xhtml?persistentId=doi:10.18419/DARUS-3831), [NVIDIA calibration repository](https://github.com/NVlabs/diff-rt-calibration), [matching scene](https://github.com/NVlabs/diff-rt-calibration/tree/main/scenes/inue_simple).

The current `spec.json` was downloaded and inspected. It specifies 3.438 GHz, 50 MHz bandwidth, mobile-TX tachymeter coordinates, CSI, SNR, timestamps and two array locations/orientations. Receiver gains differ between recordings. Metadata warns that time/phase offset estimates may be reliable within arrays but not between them. Data license is CC BY 4.0; the companion NVIDIA code has its own license. The raw catalogue contains 21 TFRecord recordings plus the specification. No raw CSI recording has been downloaded in this search.

Assessment/inference: this is the strongest shortlist option for measured channel/delay work. It is not a ready-made copy of our 16 Sionna targets. CSI-to-delay processing requires calibration, noise handling and a declared delay window. The ordinary inverse-bandwidth delay scale is about 20 ns; zero-padding does not create finer physical resolution. Exact ray count, separate geometric path amplitudes and all AoD statistics are not directly supplied. Absolute gain needs calibration. Use the matching measurement/geometry configuration; do not treat the 64 antenna elements as 64 independent transmitter sites. The complete archive is large; start with metadata and a bounded recording subset.

Data/code changes needed: replace the old CSV/NPZ loader with a calibrated TFRecord/CSI loader; transform TX and array coordinates into the scene frame; recompute appropriate geometry/link features; define only identifiable measured-channel targets; group splits by spatial region/trajectory and account for nearby correlated samples. Train a separate model; the old weights are not directly transferable.

## 2. Indoor LiDAR + Wi-Fi: fastest modest pilot, with verified caveats

Primary sources: [Zenodo v3](https://zenodo.org/records/20411480), [paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13279763/), and the exact downloaded README/archive saved beside this report.

The 10,785,866-byte public ZIP was downloaded. Its CRC passed. HDF5 inspection found 20 setups, 16 distinct AP indices and 53 populated raster positions per setup. The raw CSV contains 1,027 readings. By independently reproducing the distributed loader's filling rules, all 20 processed setups matched exactly: 3 inserted averages plus 30 repetitions of each setup's last available reading explain the 33 additional populated cells. These are not 33 new RF measurements. The combined PLY header reports 312,795 points. The licence is CC BY 4.0. This remains one office/corridor environment.

Important next audit: mask the 33 filled cells before evaluation; verify actual measurement-point mapping and cloud-to-raster rotation/translation; confirm which positions are genuinely observed. The README does not supply a fixed absolute cloud origin. Office-to-corridor registration alone is not proof that RF coordinates are already aligned to mesh coordinates. No material-labelled object mesh is supplied for directly rebuilding the old wood/metal/concrete features.

Published checksums match the raw RSSI, HDF5, PLYs, metadata and core processing helper. The example notebook checksum differs, and a requirements file listed by the checksum manifest is absent from this ZIP. Those inconsistencies are recorded in `indoor_archive_audit.json`; downloaded notebook/code was inspected but not executed.

Data/code changes needed: use only observed readings as labels, keep an explicit observed/filled mask, build and save the coordinate transform, replace unavailable material features with geometry features, and train an RSSI-in-dBm regressor. Do not call RSSI the old noncoherent path gain. Do not infer delay/path-count/AoD labels from RSSI. Keep all setups sharing the same AP location in the same TX-location split; empty/occupied repeats must not leak across that split. Avoid using RSSI-derived distance or fitted path-loss parameters as input features.

## 3. Campus 5G: best explicit multiple-physical-station option

Primary sources: [Mendeley version 3, published 12 October 2026](https://data.mendeley.com/datasets/7gs87p73sg/3), [companion README](https://github.com/13256749212-oss/data), and the downloaded station catalogue/provenance snapshots.

The source documents 12 drive-test sessions, terrain/building geometry, 27 physical stations and 79 PCIs. The catalogue with station XYZ values was fetched and inspected. Data are CC BY 4.0. Measured tables, raw simulation maps and measurement-filled/calibration-adjusted products are distinct. Coordinates use WGS84, Web Mercator and Blender-local frames. The source notes simplified building geometry and limitations to one campus; it does not model detailed furniture or facade structures. Bulk measurements/maps were not downloaded.

Assessment/inference: suitable if the immediate objective is measured multi-base-station signal-strength prediction. RSRP is a different quantity from our old summed path-gain descriptor; the original indoor model cannot simply score it unchanged. Independent raw or held-out observations must be the evaluation reference, not map cells filled from those same observations.

Data/code changes needed: load PCI-specific RSRP records, map PCIs/sectors to physical stations, use correct projection/metric distances, add frequency/antenna/station-parameter information when available, replace indoor boundary/furniture features with terrain/building obstruction features, and preserve trajectory/station/spatial grouping. Refit on the new target; do not combine measured and simulated labels silently. The existing calibrated-map evaluation is internal to its own campaign, not proof of new-campus transfer.

## Other candidates screened

- [Coverage@CS-KAU](https://zenodo.org/records/22681162): real indoor Wi-Fi/3GPP and UWB CIR measurements with responder/AP positions and floor maps. Promising smaller-channel fallback, but no 3D point cloud/mesh is documented and point counts are limited. Only documentation was checked; no raw data downloaded.
- [DICHASUS adxx / ARENA2036](https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-adxx/): industrial CSI with point cloud/video and mobile TX. Potential second independent environment; much larger data and additional alignment/processing audit needed.
- [NeRF2](https://github.com/XPengZhao/NeRF2): real moving-transmitter BLE/RFID data are relevant. Public matching geometry, receiver subset and release-specific counts require verification; no bulk cloud download was attempted.
- [DeepSense 6G](https://deepsense6g.net/data-collection): real multimodal/mobile-TX measurements, but beam-power outputs, frequency and sensor-to-world alignment differ substantially from our present descriptor task. Lower priority for this first audit.
- [UWB mine tunnel](https://zenodo.org/records/18835599): real CIR plus point cloud/mesh is attractive, but multiple distinct measured TX positions are not confirmed by its landing page; pending that check.
- [WiSegRT](https://arxiv.org/abs/2312.11245) and [RxGS simulated release](https://huggingface.co/datasets/kyang73/RxGS-data): useful multi-position simulation benchmarks, but do not meet the immediate priority of measured RF validation. The RxGS card explicitly identifies its hosted multi-RX data as simulated.

## Recommendation

There are credible online routes; personal room capture is not the first necessity.

For retaining a channel/delay-oriented research question, prioritize DICHASUS dcxx metadata/calibration and a bounded data subset. For the fastest small measured indoor demonstration, the LiDAR/RSSI dataset is already locally available, but needs a measured-only mask and alignment audit and changes the task to RSSI. For multiple independent physical transmitters and outdoor geometry, prioritize the campus dataset.

No shortlisted dataset has yet been verified to supply all 16 original outputs as directly comparable measured labels. Reuse the surrogate approach and Extra Trees baseline; retrain for the new input/target definition. A new acquisition system or Gaussian-splatting model is not needed simply to begin measured-data validation. Each main candidate is still largely one site; stronger new-building generalization requires later independent-site testing.

## What is saved / what is not done

Saved: source-linked shortlist, downloaded indoor archive/README/checksums, reproducible archive/HDF5 audit, DICHASUS current specification/catalogue, and campus source metadata. Installed only `h5py` into this search folder's `_deps` directory for HDF5 inspection. No downloaded third-party code was executed, no model was retrained, no new model result was generated, and no author was contacted.

Current evidence level: indoor dataset inspected at file level; DICHASUS current metadata and companion scene listing checked; campus repository metadata/catalogue checked. Full coordinate registration, channel calibration, complete measurement downloads and a learning experiment remain future steps.

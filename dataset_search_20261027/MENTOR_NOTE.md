# Brief update for the mentor

I searched for public datasets with measured RF, several transmitter locations, known TX/RX coordinates and corresponding environment geometry. Three promising routes are:

1. **DICHASUS hallway:** real measured CSI from a tracked mobile transmitter and two fixed receive arrays, with a corresponding public simplified 3D scene. This is the closest route for continuing channel/delay prediction, but requires channel calibration and a suitable recording subset.
2. **Indoor LiDAR + Wi-Fi RSSI:** downloaded and inspected. It has 20 AP setups at 16 distinct physical positions in one office/corridor environment. The raw file has 1,027 readings; the processed grid adds 33 filled values, which must be excluded from measured test labels. It is a quick measured indoor pilot for RSSI, with coordinate alignment still to verify.
3. **Yunnan campus 5G:** public measured drive-test data, 27 physical base stations, station coordinates and 3D terrain/building geometry. This suits outdoor multi-station RSRP prediction; measured and simulation-derived products must be kept distinct.

The present Extra Trees algorithm can be reused, but existing indoor weights and all 16 targets cannot be evaluated unchanged on these releases. RSSI/RSRP data validate signal strength; they do not provide measured delay/path-count/angle labels. DICHASUS provides richer channels but also needs carefully defined measurable targets. Each first pilot would still be site-specific; independent-building transfer is a later test.

Sources: [DICHASUS](https://darus.uni-stuttgart.de/dataset.xhtml?persistentId=doi:10.18419/DARUS-3831), [matching 3D scene](https://github.com/NVlabs/diff-rt-calibration), [indoor LiDAR/RSSI](https://zenodo.org/records/20411480), [campus 5G](https://data.mendeley.com/datasets/7gs87p73sg/3).

# Repository preparation validation

Date: 6 December 2026. Local platform: Windows; bundled Python 3.12.14, NumPy 1.26.2. The root dependency files describe a separate installable environment; the entire analysis stack was not reinstalled during documentation preparation.

## Checks

- Existing surrogate analytical suite: 4/4 passed. Covers box/segment intersection, equal-path descriptor calculations, invalid-path exclusion and angular wraparound.
- Existing WRF-GS analytical suite: 3/3 passed. Covers direction/pixel round trip, beamforming sign/coherent cancellation, room placement, deterministic 420/90/90 split and separation.
- Saved-evidence checks: compare the original/follow-up gain and delay findings, DICHASUS pilot MLP comparison, one-condition demo completion/test count, independent-inference tolerance and captured-mesh scale status.
- Project Python source is parsed without importing CUDA/Sionna; notebooks are checked as JSON rather than executed.
- Full upload contents are checked against the SHA-256 manifest. Binary assets use exact bytes; text hashes normalize line endings for cross-platform checkouts, including legacy-encoded upstream C++ sources.
- Text scanning found no matches for the credential/private-key patterns checked. All 11 retained ZIPs were read successfully, including 2,034 members; no matching credentials or unsafe member paths were found in the archive scan. Pattern scanning is a bounded check, not a guarantee that every possible sensitive value is recognizable.
- Existing visual assets used in the README were inspected: Fourier similarity heatmap and held-out DICHASUS measured/predicted images.

The upload inventory accounts for 24,990 original files: 15,044 retained at original paths, 18 historical authoring sources copied into the archive, and 9,928 local-only files such as installed packages, caches, temporary render output and recovery state. See the machine-readable inventory for final counts, hashes and reasons.

## Boundaries

GPU simulation, Gaussian training, Nerfstudio reconstruction and original remote Drive experiments were not rerun. Remote-only datasets/checkpoints were not silently claimed as local. The complete five-condition DICHASUS run is not claimed as finished. Existing reports and scene assets were preserved, rather than regenerated with changed scientific assumptions.

GitHub Actions provides an additional CPU check on Python 3.11/3.12 with the minimal pinned check dependency. Its actual execution status must be read from GitHub after publication; the workflow file alone does not prove a successful run.

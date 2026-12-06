# Third-party notices

Original third-party license files are retained with the included source snapshots. This repository does not relicense those works or claim their authors' implementations as original internship code.

| Component | Included location | Local license |
|---|---|---|
| WRF-GS+ | `wrfgs_one_room/vendor/WRF-GSplus` | [MIT](wrfgs_one_room/vendor/WRF-GSplus/LICENSE) |
| Sionna RT reference | `wrfgs_one_room/vendor/sionna-rt-reference` | [Supplied license](wrfgs_one_room/vendor/sionna-rt-reference/LICENSE) |
| RF-3DGS | `rf3dgs_dichasus/vendor/RF-3DGS` | [Apache 2.0](rf3dgs_dichasus/vendor/RF-3DGS/LICENSE) |
| NVIDIA differential RT calibration / geometry | `rf3dgs_dichasus/vendor/diff-rt-calibration` | [NVIDIA license](rf3dgs_dichasus/vendor/diff-rt-calibration/LICENSE.txt), including research/evaluation use limitation |

Renderer submodules and bundled libraries, including Gaussian rasterization, simple-knn, GLM and fused-SSIM, retain their nested licenses. A top-level MIT or Apache notice does not override a submodule's separate terms.

The DICHASUS pilot records upstream RF-3DGS commit `332ca7e16525ffc3ac95667b328a64c6bed090e7` and matching simplified NVIDIA hallway commit `cc70d813a5ac8cd976c0b43ca811712dd5a1629a`. See the experiment setup scripts and manifests for pinning. Vendored snapshots exclude caches and compiled build artifacts; the original source and license notices remain.

Dataset source links, locally recorded licenses and known archive inconsistencies are described in [docs/DATASETS.md](docs/DATASETS.md). Public availability alone does not remove attribution or license obligations.

Blender, NVIDIA Sionna, Nerfstudio, COLMAP, NumPy, SciPy, scikit-learn, PyTorch and other dependencies are credited for their respective software. The root requirements install dependencies rather than redistribute local installed package trees.

Airtel names identify internship context. No Airtel trademark or corporate endorsement license is implied.

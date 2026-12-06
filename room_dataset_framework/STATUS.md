# Demonstration status (verified Nov 13)

Completed: video audit; 280 photos; COLMAP; 131-view Nerfstudio input; 3000-step training with final checkpoint; 13-view evaluation; TSDF export; Blender import/review; dimension-based room Blender scene; 81-link Sionna RF dataset; heatmap; independent RF checks; report.

Visual metrics: PSNR18.279 dB, SSIM0.7000, LPIPS0.3286. Raw mesh:467974 vertices,919565 triangles. Mesh is noisy and unscaled; not accepted as RF geometry.

RF demo: explicitly uses empty-room proxy from user dimensions, not the captured mesh. 81/81 valid links; noncoherent gain -53.244 to -34.498dB. Free-space and all-link consistency checks passed.

Remaining for fully capture-derived pipeline: usable reconstruction and defensible metric alignment, followed by RF simulation on that captured geometry. This is a documented limitation, not completed work.

Read BASIC_DEMO_REPORT.md for precise scope, files, reuse and supervisor write-up. No training is currently needed for the completed basic visual demo.

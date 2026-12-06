# MyRoom visual + simulated RF dataset

## Scope
A minimal reusable prototype using a private room video, Nerfstudio, Blender and Sionna RT. Visual input is captured; RF labels are simulated, not measured. Reconstruction quality and RF realism are separate questions.

## Input
- Drive account: jain.tanisha1905@gmail.com
- My Drive/myroom.mp4 (195.89 seconds, 1080 x 1920)
- User room dimensions: 3.9116 x 3.9116 x 3.048 metres
- Drive output: My Drive/ROOM_DATASET_FRAMEWORK

## Stages
1. Audit video and visually review a contact sheet.
2. Select approximately 280 relatively sharp, ordered images; retain their source timestamps.
3. Estimate camera positions with standalone COLMAP, then convert the saved solution to Nerfstudio format without repeating matching. Inspect registration count and reconstruction before training.
4. Train a modest Nerfacto model and export a mesh. Save config/checkpoint and a visual example.
5. Bring mesh into Blender, establish metric scale/orientation using known room dimensions, remove obvious artifacts and assign approximate RF materials. Any manual simplification must be documented.
6. Simulate one transmitter and a small set/grid of receiver positions in Sionna. Save coordinates, path coefficients, delays and aggregate gain. Produce a heatmap.
7. Check units, valid positions, output finiteness and a simple free-space reference. Package a short report and rerun instructions.

## Essential limits
Known outer room dimensions alone do not uniquely determine camera scale or furniture dimensions. Scale alignment must use identifiable reconstructed boundaries/reference points. Blank walls, reflections and insufficient camera translation can cause reconstruction gaps. If an approximate box room or manually placed furniture is needed, label that as a simplified geometry fallback rather than claiming that it was reconstructed from the video.

## Status
Basic visual training/export and dimension-based RF demonstration are verified complete. The captured mesh is noisy and unscaled, so the full captured-mesh-to-RF connection remains unverified. See STATUS.md and BASIC_DEMO_REPORT.md for measured results and limitations.

## Short visual demonstration
`train_demo.py` copies saved input to temporary local storage for speed, trains Nerfacto for 3,000 steps and saves checkpoints every 500 steps directly to Drive. It resumes from a saved checkpoint when one exists. `export_demo.py` exports a modest TSDF mesh and held-out rendered images/metrics. The mesh must still be visually reviewed and aligned to metres before radio simulation. A low image error alone does not prove correct physical geometry.

## Recovery
Do not run every historical notebook cell. Mount the same project Drive, inspect saved outputs, and resume only the necessary stage. `run_sfm.py` restores the newest uniquely named SQLite snapshot and reuses existing features/matches. Snapshots are consistent SQLite backups; cloud availability should be verified separately because DriveFS writes can lag behind notebook output. The live runtime can be disconnected by Colab and no keepalive or quota bypass is used.


# MyRoom visual and RF framework — demonstration report

## Result and scope
A basic two-part demonstration is complete: (1) room-video processing, short Nerfstudio training and Blender mesh import, and (2) a Blender-to-Sionna simulated RF dataset using the supplied room dimensions.

IMPORTANT: The reconstructed mesh is noisy/incomplete and has no defensible metric alignment. The RF dataset therefore uses an explicitly simplified empty-room proxy, NOT the captured mesh. The fully connected captured-mesh-to-RF pipeline remains unverified. This is a reusable prototype with a documented manual geometry review step, not an exact room replica.

## Visual work completed
- Input: myroom.mp4, 195.89 seconds, 1080 x 1920 pixels.
- Selected 280 relatively sharp photos and retained source timestamps.
- COLMAP matching completed. Largest connected reconstruction: 131 views and 17801 sparse points; median reprojection error 0.530 pixels.
- Converted that component to Nerfstudio input without repeating matching.
- Trained Nerfacto for 3000 iterations; final step-000002999.ckpt verified (176000950 bytes).
- Evaluated 13 held-out views: PSNR 18.279 dB, SSIM 0.7000, LPIPS 0.3286. These describe image similarity, not physical accuracy. Frames are from the same video, so this is not an independent capture test.
- Saved 65 evaluation images, including 13 ground-truth/render comparisons.
- Exported TSDF mesh and imported it into Blender: 467974 vertices and 919565 triangles.
- Inspected two RGB comparisons and mesh review renders. Views are recognizable but blurry; mesh contains substantial artifacts. It is unsuitable as validated RF geometry.

## RF demonstration completed
- Geometry: six planar boundaries in Blender 4.2, 3.9116 x 3.9116 x 3.048 metres; no furniture or openings.
- Materials: uniform approximate ITU concrete; not measured properties.
- Sionna RT 2.2.0; frequency 3.5 GHz; single isotropic vertically polarized antennas.
- TX: (0.6, 0.6, 1.5) m. RX: 9 x 9 grid, 0.4 m spacing, height 1.2 m.
- LOS plus specular reflections up to depth 3; 100000 samples per source. No diffraction, diffuse scattering or refraction.
- 81 NPZ link files and 81 CSV rows; 81/81 positions have paths, 55–63 paths per link.
- Noncoherent path gain range: -53.244 to -34.498 dB.
- Each link contains TX/RX coordinates, complex coefficients a and delays tau_s.
- Gain is 10log10(sum(abs(a)^2)); it is not received dBm and excludes coherent interference between paths.

## Verification
- Free-space 2 m reference: expected -49.349744 dB, simulated -49.349747 dB; delay matches distance/speed of light.
- All 81 links: finite coefficients/delays, matching shapes, at least one path and correct direct-path delay.
- All TX/RX coordinates lie inside the specified room. Complete XML includes all six boundaries; cutaway hides surfaces only for display.
- Blender and RF heatmap visually inspected. These checks establish software consistency, not measured RF accuracy.

## Workflow
Video -> selected photos -> COLMAP camera poses -> Nerfstudio short training -> visual renders + mesh -> Blender review.

For this demonstration: supplied dimensions -> simple Blender room -> approximate materials + TX/RX grid -> Sionna -> NPZ/CSV + gain map.

For a fully capture-derived run: replace the proxy with a clean, reviewed mesh, establish metric scale using identifiable references, assign materials, then use the same RF stage. Better multi-view capture and/or reconstruction refinement are needed here; outer dimensions alone cannot establish the missing alignment.

## Where to find things in My Drive/ROOM_DATASET_FRAMEWORK
- processed/: 131-view visual input.
- outputs/myroom_demo/nerfacto/basic3000/: config, final checkpoint and training logs.
- visual_renders/: held-out image comparisons and depth/accumulation outputs.
- visual_mesh/tsdf_mesh.ply: raw exported mesh.
- visual_review_bundle.zip: Blender import, review views and mesh statistics (unscaled).
- rf_basic/basic_room.blend: editable dimension-based room.
- rf_basic/scene.xml, meshes/, queries.json: RF scene and explicit coordinates.
- rf_basic/dataset/: 81 NPZ links, summary.csv, gain_map.png, manifest and free-space check.
- reports/: visual metrics, capture/camera audits and RF verification.
- scripts/ and framework_scripts.zip: reusable processing code.

## Rerunning
Do not run all historical recovery cells. Mount the same account, inspect saved outputs, and run only the necessary stage. The model checkpoint is already trained. For inference/export after a runtime reset, restore the pinned Nerfstudio environment and copy processed/ to /content/room_processed (the saved config refers to that path). For the RF demo, install sionna-rt==2.2.0 in an isolated environment and run scripts/simulate_rf.py with ROOM_RF_SUBDIR=rf_basic. Unchanged saved RF links are reused. Changed inputs require a separate output folder.

## Short supervisor write-up
I developed a basic room-data framework using video, COLMAP/Nerfstudio, Blender and Sionna. From 280 selected images, 131 connected views were used for a 3000-step visual model, with saved renders and an exported Blender mesh. The mesh is currently too noisy for reliable RF use, so I demonstrated the RF stage with a clearly labelled dimension-based empty-room model. It produces 81 simulated links with complex path coefficients, delays and a gain map, and basic physics/consistency checks passed. The remaining improvement is a clean metric reconstruction connecting the captured geometry directly to the RF stage.

Suggested sharing: this report, one RGB comparison, room_cutaway.png and gain_map.png; give the notebook/project Drive link for code and data. Avoid describing the RF labels as measurements or the room as an exact reconstruction.

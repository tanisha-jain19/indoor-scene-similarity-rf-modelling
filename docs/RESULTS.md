# Results and evidence

These are saved internship outcomes, inspected during repository preparation on 6 December 2026. CPU checks can verify local arithmetic, schema and analytical conventions. GPU training and remote Drive archives have not been re-executed or exhaustively recovered as part of repository preparation.

## Simulated one-room WRF-GS+

The saved [completed-run report](../output/wrfgs_one_room/COMPLETED_RUN.md) and [experiment guide](../wrfgs_one_room/START_HERE.md) record 600 examples split 420/90/90. Validation selected iteration 5,000 of 10,000 updates. Final normalized-image test MAE is 0.018261 and SSIM is 0.862078; nearest-position MAE is 0.020114 and mean-image MAE is 0.049067. Warmed GPU inference is 7.491 ms, excluding loading, generation and training.

The RF images are normalized independently to their peaks. This evaluates angular shape at held-out TX positions in one room; it does not predict calibrated dBm or establish transfer across buildings. Complete training checkpoints and the generated 600-example dataset are referenced on Drive rather than assumed to be present locally.

## RF descriptor surrogate and follow-up

Source: [original results](../rf_surrogate/RESULTS_SUMMARY.md), [follow-up report](../rf_surrogate_followup_20261004/saved_results/FINAL_REPORT.md), [machine-readable comparison](../rf_surrogate_followup_20261004/saved_results/main_comparison.csv).

| Test quantity | Original fast model | Controlled follow-up |
|---|---:|---:|
| Path-gain MAE, dB | 2.664111 | 2.187291 |
| RMS-delay MAE, ns | 1.067580 | 1.280075 |
| Dominant-fraction MAE | 0.101891 | 0.090214 |
| Path-gain R² | 0.796934 | 0.762026 |
| RMS-delay R² | 0.010818 | -0.290489 |

The dataset has 1,815 queries: 1,120 train, 320 validation, 320 test and 55 auxiliary anchors, from 11 configurations sharing a wall mesh. The follow-up is exploratory because the original test results were already observed. It improves gain/fraction MAE but worsens delay, embedding quality and runtime. It is not an overall upgrade.

Two separate warm timing measurements must remain distinct:

| Measurement | Sionna | Original fast predictor | Follow-up |
|---|---:|---:|---:|
| Original benchmark | 54.016 ms | 21.306 ms (2.535× speedup) | — |
| Later matched benchmark | 52.20 ms | 19.15 ms (2.73× speedup) | 60.96 ms (0.856× speed ratio) |

Timing includes synchronized solving plus descriptor extraction for Sionna, and CPU feature extraction plus all 16 predicted descriptors for the regressors. It excludes imports, loading, compilation, training and disk I/O. The follow-up is slower than Sionna in that matched benchmark.

## DICHASUS dc41 pilot

Source: [pilot report](../rf3dgs_dichasus/PILOT_REPORT.md) and [numeric metrics](../rf3dgs_dichasus/pilot_metrics.json).

| Method | Normalized log-power MSE | PSNR, dB | Median peak error, degrees |
|---|---:|---:|---:|
| Conditional Gaussian adaptation | 0.008760 | 20.57 | 16.14 |
| Mean training spectrum | 0.012765 | 18.94 | 15.48 |
| Nearest training position | 0.009425 | 20.26 | 8.40 |
| Position-only MLP | 0.005378 | 22.69 | 7.14 |

The 3,282 measured records are divided into 2,441 training, 303 validation, 126 test and 412 guard-excluded records. Normalization uses training data only. The MLP is stronger than the Gaussian adaptation; Gaussian geometry benefit is not demonstrated. Peak error compares strongest beam directions rather than ground-truth physical path angles.

## Larger DICHASUS one-condition demonstration

The local [demo_results.json](../rf3dgs_dichasus/full_dcxx/demo_results.json) is newer evidence than the historical November 2 live-run notes. It records 426,864 preprocessed raw records, and a completed `empty_58dB` condition trained for 148,088 steps with 8,347 test records.

| Method | Normalized log-power MSE | MAE | PSNR, dB | Median peak error, degrees |
|---|---:|---:|---:|---:|
| Conditional Gaussian adaptation | 0.009146 | 0.075957 | 20.39 | 10.99 |
| Mean | 0.023437 | 0.126832 | 16.30 | 7.11 |
| Nearest position | 0.012142 | 0.085435 | 19.16 | 6.19 |
| Position-only MLP | 0.008250 | 0.071832 | 20.84 | 7.09 |

Independent saved prediction comparison passed its 0.001 tolerance, with maximum absolute difference 0.000243902. This is one-condition completion, not five-condition completion. Full five-condition reports/checkpoints have not been recovered or independently verified locally.

## Captured room and simplified RF demo

Source: [basic demo report](../room_dataset_framework/BASIC_DEMO_REPORT.md), [cleanup record](../room_dataset_framework/capture_cleanup/cleanup.json).

The visual pipeline selected 280 frames, used a 131-view reconstruction and trained Nerfacto for 3,000 steps. Thirteen held-out views produced PSNR 18.279 dB, SSIM 0.7000 and LPIPS 0.3286. These describe image quality within the same capture, not physical reconstruction accuracy.

The captured mesh remains without verified metric scale. Its cleanup record retains 17,191 faces across 47 components and explicitly sets `metric_scale_verified` to false. RF simulation instead uses a dimension-based empty-room proxy: 81 valid links, noncoherent path gain from -53.244 to -34.498 dB, with analytic free-space and link-consistency checks. This does not establish RF fidelity of the captured geometry.

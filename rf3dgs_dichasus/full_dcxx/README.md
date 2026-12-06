# DICHASUS dcxx: larger experiment and basic demo

This directory contains the five-condition implementation and saved evidence for one completed condition. Start with [EXPERIMENT_GUIDE.md](EXPERIMENT_GUIDE.md) for target definitions and setup.

## Verified local evidence

The local [demo_results.json](demo_results.json) records:

- All 426,864 raw records preprocessed.
- `empty_58dB` training completed at 148,088/148,088 steps.
- Held-out evaluation on 8,347 test records.
- Gaussian normalized log-power MSE 0.0091463; position-only MLP MSE 0.0082499.
- Independent prediction check passed: maximum absolute difference 0.000243902 against tolerance 0.001.

The MLP beats the Gaussian model here. These results do not establish that all five planned conditions finished, nor transfer to a new building or receiver configuration.

Use [RF3DGS_DCXX_Basic_Demo.ipynb](RF3DGS_DCXX_Basic_Demo.ipynb) for the demo path and [RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb](RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb) for a clean full pipeline. Actual training needs the separate public data and GPU environment.

Historical `LIVE_RUN.md`, conflict backups and old remote notebook snapshots describe recovery sessions. Their old process status is not current. The repository overview uses the newer local demo evidence; full five-condition completion remains unverified.

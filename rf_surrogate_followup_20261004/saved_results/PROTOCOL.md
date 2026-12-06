# RF surrogate follow-up — 4 October 2026

Original experiment is read-only. All new outputs belong to this directory or
MyDrive/RF_Surrogate_Followup_20261004. The new notebook is
https://colab.research.google.com/drive/1Nyv6Va1BYxsEKEiiAIbIWwtkxkdsCi6V.

Reuse the original 1,815 samples, 50 features, 16 targets, and room splits.
Fit on 1,120 random links in seven training configurations; select on 320
validation links; evaluate once on 320 previously examined test links.
The 55 anchor links are excluded from fitting and selection. This follow-up
is exploratory because previous test outcomes motivated it.

Prespecified comparisons:
- Saved Extra Trees baseline and saved gradient boosting baseline.
- Joint 16-output Extra Trees with limited leaf/feature-fraction changes.
- Separate primary-target heads (gain, delay, dominant fraction): Extra Trees
  and histogram gradient boosting, testing log/direct delay targets.
- Geometry-derived features: ideal wall-reflection excess delays and material
  obstruction-length fractions. These are approximate geometry, not Sionna outputs.
- Delay feature-group ablations; no feature selection using test outcomes.

Selection: lowest mean validation MAE divided by training-target standard
deviations over the three primary descriptors. Separate heads are selected by
their validation MAE, with the original prediction always a candidate. The
best joint model and hybrid are compared with the original. A changed model
is selected only if its normalized validation score improves. No guaranteed
test improvement or speedup. Report inference overhead explicitly.

Diagnostics: per-configuration MAE/R2, training-room leave-one-configuration-out
checks for fixed selected settings (diagnostic, not unbiased nested CV), feature
ablation, full16 metrics, anchor embedding comparison using original saved
embedding scaling, saved-model reload consistency, and same-runtime old/new
feature-extraction-plus-inference timing. Historical Sionna timings cannot
establish a new same-runtime speedup. New Sionna benchmark only if accessible.

Save source, protocol, hashes, every validation candidate, chosen configuration,
models, test predictions/metrics, timing, figures, concise report and resume
status separately. Hash original key artifacts before/after to verify preservation.

# Airtel internship handover | Tanisha Jain

Read report.pdf for the six-month account. Open report.tex to edit it. The figures directory must stay next to the TeX file. Compile twice with pdfLaTeX using a standard MiKTeX or TeX Live installation with geometry, graphicx, booktabs, xcolor and hyperref. The source uses A4 paper.

## Finding and reproducing the results

The evidence folder uses the original project directory names. It contains the compact source tables and run summaries cited below. Paths in the implementation column refer to the original Airtel_Similarity workspace. The complete raw measurements, room video and large trained model checkpoints are stored separately.

| Report section | Evidence in this package | Implementation / reproduction route |
|---|---|---|
| Indoor scenes | Fourier export folders with the coordinate CSVs, 24-value room vectors and master list | Early project archive, Desktop/Airtel Report. Inspect projectpart1.py, clipdinoemb.py, fourier.py and fourierencoding.py. The July combined-embedding archive supplied the multi-view heatmap. |
| Simulated radio behaviour | Sionna Room export with normalized embeddings, mapped RF similarities and receiver robustness | Align by room name. Reshape each saved 24-value vector into 8 by 3, compute all Euclidean distances, flatten, then compare vectors by cosine. Compare upper triangles against rf_similarity_0_1.csv. Older presentation values differ slightly from the recomputation. Use the report's file-derived values together. |
| WRF-GS+ | output/wrfgs_one_room/COMPLETED_RUN.md | wrfgs_one_room/START_HERE.md and WRFGS_Fullroom_Colab.ipynb. The recorded Drive archive is WRFGS_fullroom_results.zip. Reload the selected model and compare against saved predictions on the 90 reserved positions. |
| RF surrogate | rf_surrogate/RESULTS_SUMMARY.md and HOW_IT_WORKS.md | Use the model from RF_Surrogate_20260923 on Drive with rf_surrogate/predict_rf.py. Supply --model, --scene, --tx X Y Z and --rx X Y Z. Start with a valid query in rf_surrogate/results/queries.json. Compare each returned descriptor in its original unit. |
| Surrogate follow-up | saved_results CSVs and FINAL_REPORT.md | Filter test_predictions.csv by model and query_id, compute absolute predicted-minus-reference error per target, then average by room. Keep the two warm timing runs distinct. |
| Dataset audit | dataset_search_20261027/SHORTLIST_AND_RECOMMENDATION.md | Use cited dataset releases and their matching coordinate conventions. The shortlist records which raw data were inspected. |
| Measured pilot | rf3dgs_dichasus/PILOT_REPORT.md | RF3DGS_DICHASUS_Measured_Pilot.ipynb and predict.py in rf3dgs_dichasus. Use matching calibration and original fixed arrays. |
| Expanded hallway | demo_results.json and five_condition_completion.txt | rf3dgs_dichasus/full_dcxx/RF3DGS_DCXX_Basic_Demo.ipynb is the single-condition example. Full results, checkpoints and five demos are recorded under MyDrive/RF3DGS_DICHASUS_DCXX. Use verify_completion.py with that project to audit a restored copy. Only the one-condition detailed JSON is packaged here. |
| Room framework | room_dataset_framework/BASIC_DEMO_REPORT.md and capture_cleanup/cleanup.json | See MyDrive/ROOM_DATASET_FRAMEWORK, the saved Nerfstudio configuration and basic_room.blend. For the RF proxy use the documented sionna-rt==2.2.0 environment, the saved inputs and simulate_rf.py. Expect 81 link records. The later cleaned captured mesh still needs metric alignment. |

## Reading the handover

The figures are embedded in the PDF and available individually in figures/. The new scatterplots use actual saved coordinate vectors or test predictions. Other figure panels are the archived project outputs. The early RF-3DGS example is entry 00000 from the test/ours_40000 reference and renders directories of rf3dgs_result.zip.

The completion excerpt records the expanded experiment as observed on 5 November. Its aggregate score is distinct from the detailed JSON for empty_58dB. The source package supports report reproduction without access to Colab. Scientific reruns that require checkpoints or private project data depend on the team's access to the original storage.

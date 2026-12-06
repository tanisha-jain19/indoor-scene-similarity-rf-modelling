# What this experiment does

The input is a room's exported geometry/materials plus one transmitter and one receiver position. The output is an estimate of RF descriptors. The predictor does not run Sionna.

## Teaching examples

Sionna is the offline teacher. It calculates direct and reflected paths for 160 random transmitter/receiver pairs in each of the 11 supplied configurations. Five additional anchor queries per configuration support room embeddings. This produces 1,815 reference examples.

All eleven rooms share the same wall mesh. The test therefore measures transfer to different configurations of this room family, not to unrelated buildings. Seven configurations supply training examples, two select model settings, and two supply evaluation examples. The anchors are excluded from model fitting and selection.

## What the predictor sees

Fifty numbers summarize positions, TX/RX distance and direction, distances to room boundaries, and geometry statistics grouped by wood, metal and concrete. Cheap line-versus-bounding-box intersections approximate obstruction. This approximation is imperfect: it is not exact ray tracing and does not capture every detailed reflection surface. There is no room-name feature and no RF measurement among the inputs.

## What it learns

Regression learns how these input numbers relate to the Sionna answers. Gradient boosting combines small decision trees that correct previous prediction errors. Extra Trees averages many randomized decision trees. Nearest-neighbour lookup supplies a simple baseline that retrieves similar training examples.

The primary outputs are summed-path gain in dB, power-weighted RMS delay spread in nanoseconds, and the strongest path's fraction of summed path power. Path gain is not received power in dBm. It is a noncoherent sum across paths and does not include narrowband constructive/destructive interference between them.

There are 16 total descriptors. Four positive-valued targets use log1p during fitting. All targets are standardized using training examples only. Predictions are transformed back to the original descriptor units.

## Embedding output

For each room, predict the descriptors at five anchor receivers. For each descriptor take mean, standard deviation, minimum, maximum and median. Sixteen descriptors times five statistics gives 80 dimensions. Fit scaling on reference anchors from training configurations only, balance four RF families, and normalize each vector. These embeddings are a newly specified construction and are not asserted to reproduce the historical embeddings exactly.

## Checking the result

1. Check mesh references and material assignments.
2. Check physical clearance of all TX/RX positions.
3. Compare empty-scene power and delay against analytical free-space results.
4. Double the launched-ray count on two pilot queries per configuration and compare primary descriptors.
5. Keep entire configurations separate between training, validation and testing.
6. Reload saved models and compare predictions against Sionna, lookup and a training-mean baseline.
7. Measure warm query time including feature extraction. Report model/scene loading separately. A standalone process that reloads a model every query does not obtain the warm-service speedup.

Prediction errors and runtime both matter. A faster model is not automatically accurate enough, and an accurate output does not establish accuracy for every other RF descriptor. The final results report must be read with the supplied room-family and simulation assumptions.

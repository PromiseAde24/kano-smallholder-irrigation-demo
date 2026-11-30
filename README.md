# Mapping dry-season irrigation in the Kano River Irrigation Project: AlphaEarth embeddings vs Sentinel-2

**Status:** seventh and final run, 29 November 2026 (labels version 12). Each run fixed a problem found in the one before (see "What changed between runs").

## Question

For mapping dry-season irrigated cropland on smallholder farms, do AlphaEarth satellite embeddings outperform conventional Sentinel-2 seasonal features, and do they need fewer labelled points?

## Main finding

No, not in this test. On the final sample of 200 points spread across the whole 44 × 44 km area, the embeddings and Sentinel-2 were equally accurate, Sentinel-2 was better with very few labels, and a single dry-season NDVI threshold beat both.

- **Accuracy:** with a random forest, the embeddings reached a macro F1 of 0.945 (11 errors) against 0.940 for Sentinel-2 (12 errors). The two were right on different points almost equally often (6 vs 5; exact McNemar p = 1.0). With k-nearest neighbours and logistic regression, Sentinel-2 was slightly ahead (0.940 vs 0.935 and 0.930).
- **Labels needed:** Sentinel-2 was ahead on average at every training size, most clearly with 5 points per class (0.926 vs 0.895; Sentinel-2 won 65% of the paired repeats, the embeddings 15%). From 10 to 80 points per class the two were close: Sentinel-2 ahead by 0.006–0.013 on average, with the repeats split evenly.
- **The simplest method won:** one January–March NDVI threshold (0.225–0.238, chosen on the training folds) scored 0.965 with 7 errors, the best of all, though not significantly better than the embedding random forest (p = 0.39). This mostly reflects how the labels were made: from the same dry-season NDVI signal.
- **Different mistakes:** the embeddings caught 3 irrigated fields that look dull in the January–March median (NDVI 0.18–0.23) and that Sentinel-2 missed. But 5 of their 6 false alarms fell on a group of not-irrigated points inside the scheme, where 53–96% of the embedding map within about 500 m is irrigated, against 9% around not-irrigated points on average. The embeddings appear to blend in their surroundings, as in run 6.
- **Why run 6 came out differently:** labels version 12 replaced 35 of the 200 run-6 points, 34 of them irrigated. The irrigated points removed had a median January–March NDVI of 0.30 (53% below 0.30); those added, 0.51 (9% below 0.30). Sentinel-2's errors fell from 18 to 12 and the embeddings' rose from 10 to 11, so run 6's embedding lead (0.950 vs 0.910) appears to have come from those dull irrigated fields. With clearer irrigated labels, the lead disappeared.

**In short:** the embeddings encode the dry-season greenness that irrigation mapping depends on (R² = 0.93 against January–March NDVI), but here they added no measurable accuracy over Sentinel-2. Whether they appeared to help depended on how the ambiguous fields were labelled.

## Study area and data

- **Area:** the 0.4° × 0.4° box around the Kano River Irrigation Project (8.25–8.65 °E, 11.45–11.85 °N), Kano State, Nigeria; the points span 8.258–8.647 °E and 11.454–11.849 °N.
- **Year:** 2023.
- **Classes:** 0 = irrigated (a crop in the dry season), 1 = not irrigated (rainfed fields, fallow, savanna, settlements and water).
- **Reference points:** 200 (100 per class), labels version 12, labelled in the Earth Engine Code Editor from each pixel's Sentinel-2 NDVI time series (`relabel_helper.js`). Ambiguous pixels were skipped.
- **Feature set A, Sentinel-2 seasonal (15 features):** median reflectance of B2, B3, B4, B8, B11 and B12 for January–March and August–September 2023, NDVI in each season, and the dry-minus-wet NDVI difference. Clouds masked with Cloud Score+.
- **Feature set B, AlphaEarth embeddings (64 bands):** the 2023 annual layer of `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`.

![Run 7 sample and NDVI by class](corrected/label_check_run7.png)

The points cover the scheme, the river corridors and the surrounding rainfed land. Irrigated points have a median January–March NDVI of 0.47 (range 0.18–0.71), not-irrigated points 0.16 (range −0.15 to 0.29). Fifteen irrigated points are below 0.30; no not-irrigated point is above it. Fourteen not-irrigated points form a tight group inside the scheme (8.418–8.450 °E, 11.643–11.668 °N), several with near-zero or negative NDVI, as for built-up land or water.

## Method

- **Models:** random forest (300 trees), k-nearest neighbours (k = 5) and logistic regression, in scikit-learn.
- **Spatial validation:** grid blocks of 0.02° (about 2.2 km), held out whole in 5-fold group cross-validation. The sample spans 158 blocks (median 1 point per block); the median distance from a point to its nearest neighbour is 1.8 km, and 5.5% of points are within 300 m of another.
- **Learning curve:** random forest trained on 5, 10, 20, 40 and 80 points per class drawn from the training blocks, tested on held-out blocks, 20 repeats per size. Both feature sets get the same draws, so the repeats are paired.
- **Checks** (`corrected/checks_run7.py`, run on the exported table): a random forest given only longitude and latitude; a single January–March NDVI threshold chosen on the training folds; Wilson 95% intervals; exact McNemar tests; and a ridge regression predicting seasonal NDVI from the embedding bands.

## Results

Spatial cross-validation, 200 points. A random guess scores about 0.50.

| Features | Model | Errors (missed irrigated / false alarms) | Overall accuracy (95% CI) | Macro F1 |
| --- | --- | --- | --- | --- |
| Sentinel-2 seasonal | Random forest | 12 (7 / 5) | 0.940 (0.898–0.965) | 0.940 |
| Sentinel-2 seasonal | k-nearest neighbours | 12 (7 / 5) | 0.940 (0.898–0.965) | 0.940 |
| Sentinel-2 seasonal | Logistic regression | 12 (8 / 4) | 0.940 (0.898–0.965) | 0.940 |
| AlphaEarth embeddings | Random forest | 11 (5 / 6) | 0.945 (0.904–0.969) | 0.945 |
| AlphaEarth embeddings | k-nearest neighbours | 13 (4 / 9) | 0.935 (0.892–0.962) | 0.935 |
| AlphaEarth embeddings | Logistic regression | 14 (9 / 5) | 0.930 (0.886–0.958) | 0.930 |
| Check: location only | Random forest | 54 (25 / 29) | 0.730 (0.665–0.787) | 0.730 |
| Check: one January–March NDVI threshold (0.225–0.238) | – | 7 (5 / 2) | 0.965 (0.930–0.983) | 0.965 |

- **Significance** (exact McNemar tests, points right only with A vs only with B): embeddings vs Sentinel-2, random forest 6 vs 5 (p = 1.0), k-nearest neighbours 7 vs 8 (p = 1.0), logistic regression 4 vs 6 (p = 0.75). NDVI threshold vs embedding random forest 8 vs 4 (p = 0.39); vs Sentinel-2 random forest 5 vs 0 (p = 0.062).
- **Sentinel-2 errors:** 7 missed irrigated points, all with a January–March NDVI of 0.18–0.26, and 5 false alarms.
- **Embedding errors:** 5 missed irrigated points and 6 false alarms. The embeddings caught 3 of Sentinel-2's misses (NDVI 0.18–0.23). Five of their false alarms are in the group of not-irrigated points inside the scheme; Sentinel-2 got 4 of those 5 right.
- **Two doubtful labels:** two irrigated points (8.448 °E, 11.488 °N and 8.472 °E, 11.849 °N) were called not irrigated by every method. Both have a January–March NDVI of 0.18 and a wet-season peak, like rainfed fields. They may be labelling errors or crops grown outside January–March.
- **Location:** coordinates alone score 0.730. With points spread over 158 blocks, this reflects real geography (irrigation is concentrated in the scheme and along the rivers) rather than a clustered sample.

![Learning curve](corrected/learning_curve.png)

| Labelled points per class | 5 | 10 | 20 | 40 | 80 |
| --- | --- | --- | --- | --- | --- |
| AlphaEarth, mean macro F1 (10th percentile) | 0.895 (0.797) | 0.915 (0.797) | 0.921 (0.817) | 0.928 (0.874) | 0.938 (0.874) |
| Sentinel-2, mean macro F1 (10th percentile) | 0.926 (0.838) | 0.928 (0.849) | 0.931 (0.850) | 0.939 (0.874) | 0.944 (0.898) |
| Mean difference (embeddings − Sentinel-2) | −0.030 | −0.013 | −0.010 | −0.011 | −0.006 |
| Paired repeats: embeddings / tie / Sentinel-2 | 15 / 20 / 65% | 40 / 20 / 40% | 40 / 20 / 40% | 40 / 20 / 40% | 30 / 35 / 35% |

With 5 points per class Sentinel-2 is clearly better; with more, the two are close. The embeddings did not reduce the number of labels needed here.

## What the embeddings capture

![Embeddings vs dry-season NDVI](corrected/embedding_ndvi_run7.png)

A ridge regression on the 64 embedding bands, validated on the same spatial blocks, predicts January–March NDVI with R² = 0.93, wet-season NDVI with R² = 0.60, and the dry-minus-wet difference with R² = 0.60. Within the irrigated class the dry-season R² is still 0.84, so the embeddings track how green a field is, not just its class (0.45 within the not-irrigated class, where the NDVI range is narrow). One band, A58, alone correlates with dry-season NDVI at |r| = 0.87. Irrigation mapping here rests on the dry-season signal, which the embeddings carry but do not improve on.

## Map

![Irrigated cropland, AlphaEarth embeddings](corrected/map_alphaearth_run7.jpg)

Random forest on AlphaEarth embeddings, trained on the 200 points and applied to the whole box. Green = irrigated, grey = not irrigated. Both maps show the scheme in the centre, the river corridors to the north and north-east, and smaller irrigated strips along the rivers to the south and east.

Comparison with the Sentinel-2 map (`corrected/map_sentinel2_run7.png`), on the 900 × 900 pixel exports (about 49 m per pixel):

- **Irrigated share:** 14.2% of pixels (embeddings) vs 14.4% (Sentinel-2).
- **Agreement:** 94.7% of pixels; the irrigated areas overlap with an intersection over union of 0.69.
- **Texture:** the Sentinel-2 map is speckled: about 2.7% of its irrigated pixels have no irrigated neighbour, against under 0.1% for the embeddings, which give smoother, field-shaped patches. The embedding map is a JPEG, so this figure is approximate.

These are shares of map pixels, not area estimates.

## What changed between runs

| Run | Labels | Embeddings (random forest) | Sentinel-2 (random forest) | NDVI threshold |
| --- | --- | --- | --- | --- |
| 1 (10 Nov) | 3 classes; each class in its own part of the area; "irrigated" points not green in the dry season | 0.456 | 0.367 | – |
| 2 (12 Nov) | 2 classes from NDVI time series; the classes in separate parts of the landscape | 0.920 | 0.870 | – |
| 3 (12 Nov) | 2 classes, mixed within one 3.9 × 3.0 km patch | 0.995 | 0.985 | – |
| 4 (13 Nov) | As run 3, with 13 points replaced; 7.3 × 3.3 km patch, 8 blocks | 0.995 | 0.985 | – |
| 5 (29 Nov) | Labels version 9; 8.3 × 6.1 km patch, 13 blocks | 0.985 | 0.995 | – |
| 6 (29 Nov) | Labels version 10; points across the whole 44 × 44 km box, 155 blocks | 0.950 | 0.910 | 0.935 |
| 7 (29 Nov) | Labels version 12; as run 6 with 35 points replaced, mostly dull irrigated fields swapped for clearly green ones; 158 blocks | 0.945 | 0.940 | 0.965 |

Macro F1 under spatial block cross-validation; chance is 0.33 for run 1 and 0.50 for runs 2 to 7. The run 1 label check is in `label_check.png`, and example NDVI curves for each class are in `ndvi_examples.png`.

The lesson of the seven runs: the answer to "do embeddings help?" changed with the sample. A badly labelled sample (run 1) and a clustered one (run 2) flattered the embeddings; small patches of clear-cut fields (runs 3–5) made the two equal; a spread sample with many ambiguous irrigated fields (run 6) favoured the embeddings; the same spread sample with clearer labels (run 7) made them equal again, with a simple threshold ahead of both.

## Conclusion

1. **No measurable advantage.** On the final, spread, cleaned sample, AlphaEarth embeddings and Sentinel-2 seasonal features were equally accurate (0.945 vs 0.940), and the simplest method, one dry-season NDVI threshold, was the most accurate (0.965).
2. **No saving in labels.** The main claim for foundation-model embeddings, that they need fewer labels, did not hold here: Sentinel-2 was better with 5 points per class and level from 10 upwards.
3. **Different strengths.** The embeddings help with irrigated fields that look dull in a fixed seasonal window, and give cleaner maps. But they raise false alarms on not-irrigated plots surrounded by irrigation, which matters for small, scattered smallholder plots.
4. **The benchmark decides the answer.** Across seven runs the apparent winner changed with sample layout and label definition. Claims that embeddings help in smallholder systems need spread-out samples, labels independent of the features, and simple baselines alongside the models.

## Limitations

- **Circular labels:** the labels come from Sentinel-2 NDVI, the same signal the Sentinel-2 features and the NDVI threshold use. This favours both, and is why the threshold scored best. The labels were not checked in the field or on dated high-resolution imagery.
- **Ambiguous fields:** irrigated fields that are dull in January–March are exactly where the methods differ, and labels version 12 kept fewer of them than version 10. Without independent reference data it is not known which version is closer to the truth.
- **Small sample:** with 200 points, a difference of about 5 points in accuracy cannot be confirmed.
- **A simple baseline:** seasonal medians over fixed windows. Monthly NDVI or the dry-season maximum might change the picture; this was not tested.
- **One year and one region,** and the annual embeddings merge both seasons into one vector.
- **Maps from thumbnails:** the map comparison uses 900 × 900 pixel exports, not full-resolution maps.

## What I would do next

1. **Independent labels:** check the points on dated high-resolution imagery or against field surveys, starting with the 34 dull irrigated fields that changed between versions 10 and 12, and the two doubtful points above.
2. **A stronger baseline:** add monthly or dry-season-maximum NDVI to the Sentinel-2 features, and test whether a threshold still wins.
3. **More points:** about 400 or more, to detect differences of a few points.
4. **Transfer:** train on this area and test on a second scheme or year (`transfer_test_cell.py`; set `NDVI_THRESHOLD` to about 0.24 to match this run).
5. **Context:** test whether embedding false alarms rise for isolated not-irrigated plots inside irrigated areas, as runs 6 and 7 both suggest.
6. **A third feature set:** TESSERA embeddings.

## How to run

Open `kano_river_irrigation.ipynb` in Google Colab with an Earth Engine account. All steps after feature extraction can be rerun from `corrected/krip_labels_2023_v12.csv` without Earth Engine. `python corrected/checks_run7.py corrected/krip_labels_2023_v12.csv corrected/learning_curves.csv corrected` reproduces the checks and the two run-7 figures. Use scikit-learn 1.6: with 1.6.1 it reproduces the Colab results exactly, while newer versions assign blocks to folds differently.

## Files

| File | Contents |
| --- | --- |
| `kano_river_irrigation.ipynb` | Full workflow |
| `corrected/krip_labels_2023_v12.csv` | Features at the 200 run-7 points |
| `corrected/results_spatial_cv.csv` | Run 7 results from Colab |
| `corrected/checks_run7.py`, `corrected/checks_run7.csv` | Extra checks and their results |
| `corrected/mcnemar_run7.csv` | Paired significance tests |
| `corrected/errors_run7.csv` | Points misclassified by at least one method |
| `corrected/learning_curves.csv`, `corrected/learning_curve.png` | Learning curve |
| `corrected/learning_curve_paired_run7.csv` | Paired comparison of the learning-curve repeats |
| `corrected/confusion_matrices.png` | Random forest confusion matrices |
| `corrected/label_check_run7.png` | Run 7 sample layout and NDVI by class |
| `corrected/embedding_ndvi_run7.png` | Dry-season NDVI predicted from the embeddings |
| `corrected/map_alphaearth_run7.jpg`, `corrected/map_sentinel2_run7.png` | Classified maps |
| `label_check.png`, `ndvi_examples.png` | Run 1 label check; example NDVI curves |
| `relabel_helper.js` | Code Editor script for labelling from NDVI time series |
| `transfer_test_cell.py` | Notebook cell for the transfer test |

## Attribution

The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind (CC-BY 4.0). Sentinel-2 data: Copernicus, European Union.

Promise Adebayo, Erasmus Mundus SUSTAGRI, 2026.

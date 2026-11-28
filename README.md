# Crop Recommendation System + Out-of-Range Check (Final Take-Home Exam)

This repo has the full group project pipeline for crop suitability in Thailand, plus my individual extension for the take-home exam in **1501418 Selected Topics in Data Science and AI**.

- **Student:** Tanapon Buaekam (6631501045)
- **Group project:** Crop Recommendation System Based on Soil and Climate Conditions
- **Exam report (Part 2):** [`report/1501418_Exam_6631501045_TanaponBuaekam.pdf`](report/1501418_Exam_6631501045_TanaponBuaekam.pdf)

## The idea in one paragraph

The group model recommends the top 3 crops from a soil test (N, P, K, pH) and season weather (temperature, humidity, rainfall). It scores 99.55% on the test set but only 0.23 F1 against real planted area in Thailand (group final report). Notebook 03 **clips** every Thai soil value that is outside the training data and predicts as normal. My notebook 04 counts these values first (`out_count`) and turns them into a flag, so the officer knows when the model is guessing outside its experience.

| out_count | Level | Action |
|---|---|---|
| 0 | In range | Use the normal probability rules (Clear / Compare / Low) |
| 1 | Partly out | "Caution": the officer checks that input |
| 2 or more | Far out | "Do not use model": re-test the soil |

## Steps (run in this order)

| Step | File | Who | What it does | Main outputs |
|---|---|---|---|---|
| 0 | Group repo [Project_CropRecommendation](https://github.com/6631501036-dev/Project_CropRecommendation): `00_prepairData`, `01_data_cleaning_and_eda`, `02_model_training_and_export` | Group | Cleans the Kaggle data, adds a Thai province, trains 5 models, exports Random Forest | `data/reference/enriched_crop_dataset_cleaned.csv`, `models/enriched_crop_pipeline.pkl` (already copied here) |
| 1 | `notebooks/03_crop_suitability_map.ipynb` | Group | Loads the model, predicts top 3 crops for 125,855 LDD soil points, checks against OAE planted area, builds the map | `outputs/crop_suitability_map.html`, `outputs/amphoe_crop_suitability.csv`, `outputs/soil_predictions.csv`, `outputs/model_test_metrics.csv`, `outputs/model_check_actual_area.csv` |
| 2 | `notebooks/04_out_of_range_check.ipynb` | **Me** | Rebuilds the same Random Forest, runs the range check on every soil point, compares confidence, applies the new decision rules, summarises districts | everything in `outputs/out_of_range/` |

Step 0 is already done, and its results are in this repo, so you can start at step 1 or go straight to step 2.

### How to run

```bash
pip install -r requirements.txt
jupyter lab
```

1. Open `notebooks/03_crop_suitability_map.ipynb` and choose **Run All** to rebuild the map and the files in `outputs/`.
2. Open `notebooks/04_out_of_range_check.ipynb` and choose **Run All**. It takes about 1 minute and needs only the files in `data/`.

The soil file `data/soil/thailand_soil_samples.csv` is included, so no download is needed. If you delete it, notebook 03 downloads it again from SISoil.

## Results of notebook 04 (rainy season, 125,855 soil points)

| Level | Soil points | Share | Mean top-1 probability* |
|---|---|---|---|
| In range | 61,637 | 49.0% | 0.48 |
| Partly out (1 input) | 52,637 | 41.8% | 0.49 |
| Far out (2+ inputs) | 11,581 | 9.2% | 0.48 |

![Share of soil points outside the training range](figures/outrange.png)

- About **half of real Thai soils** are outside what the model learned from. Phosphorus is the main cause (38.0%), followed by potassium (12.2%) and rainfall (9.1%).
- The model is **just as confident** on these soils, so its probability cannot warn the officer. An explicit flag is needed.
- **389 of 922 districts (42.2%)** have fewer than half of their points in range. These are marked "Low data fit" in `outputs/out_of_range/amphoe_range_check.csv`.
- The dry season and the whole year give similar results (in range: 51.7% and 52.1%).

\*Confidence check on a random sample of 20,000 points, with the location columns left at the reference level. Treat it as a rough check only.

## Folder structure

```text
├── notebooks/
│   ├── 03_crop_suitability_map.ipynb      # group (final version): prediction, evaluation and map
│   └── 04_out_of_range_check.ipynb        # me: out-of-range check (exam extension)
├── data/
│   ├── raw/                               # Kaggle CSV, TMD climate normals (XML), old LDD soil.xml
│   ├── reference/                         # training table, OAE planted area, province boundaries
│   └── soil/thailand_soil_samples.csv     # 125,855 QA-filtered LDD soil points
├── models/                                # group Random Forest pipeline + Naive Bayes baseline
├── outputs/                               # notebook 03 results (map, district table, metrics)
│   └── out_of_range/                      # notebook 04 results
│       ├── soil_range_flags.csv           #   out_count and out inputs per point, per season
│       ├── amphoe_range_check.csv         #   % in range per district + "Low data fit" flag
│       ├── example_farms.csv              #   3 example farms with the new decision rule
│       ├── ood_result.json                #   summary numbers used in the report
│       └── outrange_rainy.png             #   report Figure 3
├── figures/                               # report Figures 1–3 (.dot = Graphviz source)
├── report/                                # exam Part 2 report (PDF)
├── archive/v1_station_map/                # old group versions (reference only)
└── README_group_th.md                     # original group README (Thai)
```

## Data sources

- Ingle, A. (2020). *Crop recommendation dataset*. Kaggle. https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
- Land Development Department. *Soil analysis results (osd01)*, CC BY, via SISoil: https://github.com/Navavit/sisoil
- Thai Meteorological Department. *Climate normals 1981–2010*. https://www.tmd.go.th
- Office of Agricultural Economics. *Planted area by province*. https://catalog.oae.go.th

## Credits

- **Group code:** Natthawat Anantapon, Tanakrit Somboon, Thanakit Boonsanga, Tanapon Buaekam, Tanawat Keunkaew and Tanakorn Siriwongpaisal. Original repos: [6631501036-dev/Project_CropRecommendation](https://github.com/6631501036-dev/Project_CropRecommendation) and [Kritt007/soil_prediction](https://github.com/Kritt007/soil_prediction).
- **Individual extension** (notebook 04, `outputs/out_of_range/`, report): Tanapon Buaekam.
- **AI use:** generative AI (Claude, Anthropic) helped write notebook 04, draw the diagrams and draft the report text. This is declared in the report's AI Use Declaration.

# Crop Recommendation: Out-of-Range Check (Final Take-Home Exam)

Supporting files for my individual take-home exam in **1501418 Selected Topics in Data Science and AI**.

- **Student:** Tanapon Buaekam (6631501045)
- **Group project:** Crop Recommendation System Based on Soil and Climate Conditions
- **Report:** [`report/1501418_Exam_6631501045_TanaponBuaekam.pdf`](report/1501418_Exam_6631501045_TanaponBuaekam.pdf)

## What this repo adds to the group project

The group model recommends the top 3 crops from soil tests (N, P, K, pH) and weather (temperature, humidity, rainfall). It scored 99.55% accuracy on the test set, but only 0.23 F1 when compared with real planted area in Thailand.

The group pipeline **clips** any Thai soil value that is outside the training data to the training min or max, and then predicts as normal. This repo adds an **out-of-range check**. Before clipping, it counts how many inputs are outside the training range (`out_count`) and gives each soil test a flag:

| out_count | Level | What happens |
|---|---|---|
| 0 | In range | Use the group's normal probability rules |
| 1 | Partly out | "Caution": the officer checks that input first |
| 2 or more | Far out | "Do not use model": re-test the soil |

## Results (all 125,855 LDD soil points, rainy season)

| Level | Soil points | Share | Mean top-1 probability* |
|---|---|---|---|
| In range | 61,637 | 49.0% | 0.48 |
| Partly out (1 input) | 52,637 | 41.8% | 0.49 |
| Far out (2+ inputs) | 11,581 | 9.2% | 0.48 |

Share of points outside the training range, by input: **P 38.0%**, K 12.2%, rainfall 9.1%, pH 0.8%, N 0.4%, temperature 0%, humidity 0%.

![Share of soil points outside the training range](figures/outrange.png)

**What this means:** about half of real Thai soils are outside what the model learned from, and the model is just as confident on them. So the probability alone cannot warn an officer, and an explicit flag is needed.

\*Probability check on a random sample of 20,000 points, with the location columns left at the reference level. Treat it as a rough check only.

The P and K shares match the group's own `outputs/soil_predictions.csv` in [Kritt007/soil_prediction](https://github.com/Kritt007/soil_prediction).

## How to reproduce

**1. Install**

```bash
pip install -r requirements.txt
```

**2. Get the data** (not stored in this repo)

```bash
mkdir data
# training data and climate normals from the group repo
curl -L -o data/enriched_crop_dataset_cleaned.csv https://raw.githubusercontent.com/Kritt007/soil_prediction/main/data/reference/enriched_crop_dataset_cleaned.csv
curl -L -o data/climate_normal.xml https://raw.githubusercontent.com/Kritt007/soil_prediction/main/data/raw/climate_normal.xml
# LDD soil tests (SISoil, about 35 MB)
curl -L -o data/sites.csv https://raw.githubusercontent.com/Navavit/sisoil/main/data/osd/sites.csv
```

**3. Run the check**

```bash
python src/ood_check.py data/enriched_crop_dataset_cleaned.csv data/climate_normal.xml data/sites.csv results/ood_result.json
python src/make_outrange_chart.py results/ood_result.json figures/outrange.png
```

`ood_check.py`:

1. Rebuilds the group's Random Forest with the same settings: StandardScaler, 100 trees, `random_state=42`, stratified 80/20 split. It reaches 0.9955 accuracy, the same as the group model.
2. Prepares the LDD soil points the same way as the group notebook: QA-flag filter, N = OM% × 20, and rainy-season weather from the nearest TMD station.
3. Counts the inputs outside the training min–max for every point and saves the results to `results/ood_result.json`.

## Repo contents

| Path | Content |
|---|---|
| `src/ood_check.py` | Out-of-range check and sample output |
| `src/make_outrange_chart.py` | Draws Figure 3 |
| `results/ood_result.json` | Output of `ood_check.py` |
| `figures/` | Data pipeline (Figure 1), model workflow (Figure 2), out-of-range chart (Figure 3); `.dot` files are the Graphviz sources |
| `report/` | Part 2 exam report (PDF) |

## Data sources

- Ingle, A. (2020). *Crop recommendation dataset*. Kaggle. https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
- Land Development Department. *Soil analysis results (osd01)*, via SISoil: https://github.com/Navavit/sisoil
- Thai Meteorological Department. *Climate normals 1981–2010*. https://www.tmd.go.th
- Group code: [6631501036-dev/Project_CropRecommendation](https://github.com/6631501036-dev/Project_CropRecommendation), [Kritt007/soil_prediction](https://github.com/Kritt007/soil_prediction)

## AI use

Generative AI (Claude, Anthropic) helped write the code, draw the diagrams and draft the report text. This is declared in the report's AI Use Declaration.

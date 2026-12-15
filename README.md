# Automated wildfire burn perimeters from Sentinel-2

2026 ASPRS GeoChallenge · UGA–NC State GeoChallenge Team
(Amandeep Kaur Dhaliwal, University of Georgia · Titilayo Tajudeen, North Carolina State University)

Give the workflow an **area** and the **fire dates**. It finds Sentinel-2 imagery on the
Microsoft Planetary Computer, computes dNBR, sets its own thresholds from the scene,
and returns a clean burn-perimeter polygon with its acreage and a run report.
The same settings are used for every fire.

| Fire | Acres inside perimeter | Official | Difference | IoU vs MTBS |
|---|---|---|---|---|
| Pine Gulch, CO (2020) | 126,030 | 138,178 (MTBS) | −8.8 % | 0.873 |
| First Point, FL (2026) | 7,823 | 8,612 (reported) | −9.2 % | – |

## Install

Python 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

No account or API key is needed: Planetary Computer data are read anonymously.

## Run

```bash
python run_fire.py pine_gulch_2020          # fires listed in fires.json
python run_fire.py first_point_2026

# any other fire: a point of origin + radius, or a bounding box
python run_fire.py my_fire --point -80.868 27.097 --radius-km 12 --start 2026-02-12 --end 2026-02-14
python run_fire.py my_fire --bbox -108.86 39.23 -108.21 39.59 --start 2020-07-31 --end 2020-09-23
```

Each run writes `outputs/<name>/`:

| File | Contents |
|---|---|
| `<name>_perimeter.geojson`, `.gpkg` | Perimeter polygon (burned acres, acres inside perimeter, thresholds, image dates) |
| `<name>_dNBR.tif` | Offset-corrected dNBR, 20 m, UTM |
| `<name>_report.json` | Inputs, every parameter, computed thresholds, image dates, validation scores |

The notebook `burn_perimeter_workflow.ipynb` runs both fires end to end.
`python scripts/make_figures.py` rebuilds every StoryMap figure.

## Method

| Step | Module | What it does |
|---|---|---|
| 1 | `imagery.py` | The 3 clear Sentinel-2 L2A dates nearest before the start and after the end (scene cloud < 40 %) |
| 2 | `imagery.py` | Mask cloud, cirrus, snow, saturation (SCL); median composite per period |
| 3 | `pipeline.py` | NBR = (B8A − B12)/(B8A + B12); dNBR = pre − post, minus the median dNBR of the outer 8 % border |
| 4 | `threshold.py` | Core = Otsu threshold, held to 0.15–0.44; grow = 3 × border noise (robust std), ≥ 0.05. Core patches ≥ 4 ha grow into connected pixels above the grow threshold |
| 5 | `vector.py` | Water masked; opening/closing; 4 ha minimum mapping unit; drop fragments < 1 % of total |
| 6 | `vector.py` | Polygonise; smooth ±40 m; simplify 20 m; fill unburned islands < 50 ha |
| 7 | `validate.py`, `export.py` | IoU, F1, precision, recall, Hausdorff vs a reference; GeoJSON, GPKG, GeoTIFF, JSON |

All defaults are in `burnperim/config.py`.

## Data
- Copernicus Sentinel-2 Level-2A, via Microsoft Planetary Computer
- MTBS burned-area boundaries (USDA Forest Service / USGS), `data/reference/`
- NIFC WFIGS incident locations (First Point point of origin and reported size)

## Limitations
- Needs at least one clear image before and after the fire.
- The area must include unburned land around the fire.
- Herbaceous fuels give a weak, short-lived signal; light-burn edges can be missed.
- First Point is validated on area only until an official perimeter is published.

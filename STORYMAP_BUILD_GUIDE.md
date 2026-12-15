# Building the StoryMap in ArcGIS (UGA account)

The preview page is the blueprint. Rebuild it block by block in ArcGIS StoryMaps
(storymaps.arcgis.com, sign in with your UGA account). Text can be copied straight from the preview.

## 1. Theme (do this first)
Design → Theme → **Create a custom theme** (Theme builder):

| Role | Colour |
|---|---|
| Background | `#FFFFFF` |
| Text / headings | `#161616` |
| Accent (buttons, links) | `#E4002B` |
| Secondary panels | `#EFEEEA` |

Fonts: pick a **condensed or geometric sans** for titles and a **plain sans** for body text
from the Theme builder list (choose the closest match to Archivo / Bahnschrift). Avoid serif fonts.
Turn **Navigation** on (Design → Navigation) so section headings become the top menu.

## 2. Blocks, in order

| Preview section | StoryMaps block | Files to upload (storymap_assets/) |
|---|---|---|
| Cover | Cover: **Full** layout, image | pine_gulch_2020_hero.jpg |
| Four key numbers | Text block (large) or a **Table** block | – |
| The problem | Heading + Text | – |
| Workflow | **Image** + Text, then **Table** for parameters | workflow_diagram.png |
| Reproducible example | Table (inputs) → **Swipe** (two images) → **Map** | pine_gulch_2020_1_prefire.png, _2_postfire.png |
| Pine Gulch results | Image gallery or **Sidecar** (one slide per map) | pine_gulch_2020_3_dnbr.png, _4_perimeter.png |
| Interactive map | **Map** block: new map in Map Viewer, add `outputs/pine_gulch_2020/pine_gulch_2020_perimeter.geojson` and `data/reference/pine_gulch_2020_mtbs.geojson`; red outline for ours, white dashed for MTBS; Imagery basemap | – |
| First Point | Sidecar or two Images side by side | first_point_2026_3_dnbr.png, _4_perimeter.png |
| Automatic thresholds | Image + Text | thresholds_histogram.png |
| Validation | Table + Image | validation.png |
| How to use it | Text + **Code** block (the run_fire.py command) | – |
| Limitations | Bulleted text | – |
| Code, data, references | Text + **Button** linking to the GitHub repository | – |

Use the full-resolution PNGs from `storymap_assets/` in ArcGIS (the JPEGs in storymap_preview/img are web copies).
Add every figure caption from the preview as the image caption, and add alt text.

## 3. Before submitting
- [ ] Replace "teammate name" with the NC State teammate's name.
- [ ] Put the code in a public GitHub repository and paste the link (button + footer text).
- [ ] Share the story: **Share → Everyone (public)** so the judges can open it.
- [ ] Open the public link in a private browser window to check it works without signing in.
- [ ] Submit the link through the form in the ASPRS registration email by **18 December 2026**.

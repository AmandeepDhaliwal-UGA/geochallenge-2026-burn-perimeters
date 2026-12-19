# Repeating the Pine Gulch burn map in ENVI and ENVI Agent

Goal: show that the same method runs in NV5's own tools, and that ENVI's perimeter agrees with ours.
Time: about 1 hour after ENVI is installed and activated.

**Input:** `outputs/pine_gulch_2020/envi/pine_gulch_2020_pre_post_B8A_B12.tif`
(make it with `python scripts/export_for_envi.py pine_gulch_2020`)

| Band | Content |
|---|---|
| 1 | pre-fire B8A (narrow NIR), median of 18, 23, 28 July 2020 |
| 2 | pre-fire B12 (SWIR), same dates |
| 3 | post-fire B8A, median of 26 Sep, 1 and 6 Oct 2020 |
| 4 | post-fire B12, same dates |

Values are surface reflectance (0–1), 20 m pixels, UTM zone 12N. No-data is NaN.

**Compare against:** our perimeter `outputs/pine_gulch_2020/pine_gulch_2020_perimeter.geojson`
and the MTBS boundary `data/reference/pine_gulch_2020_mtbs.geojson`.

Take a screenshot at every step marked 📸. These go into the StoryMap.

---

## Part A: ENVI (classic tools)

1. **Open the file.** File → Open → choose the `.tif` above.
2. **dNBR in one step.** Toolbox → Band Algebra → **Band Math**. Enter:

   ```
   (float(b1)-b2)/(b1+b2) - (float(b3)-b4)/(b3+b4)
   ```

   Map the variables: b1 = band 1, b2 = band 2, b3 = band 3, b4 = band 4.
   Save as `pg_dNBR_envi.dat`. 📸 *the Band Math dialog*
3. **Look at it.** Display the result with a grey stretch. Burned areas are bright. 📸 *the dNBR image*
4. **Automatic threshold.** Type **Auto Threshold** in the Toolbox search box and open it.
   Input: `pg_dNBR_envi`. Method: **Otsu**. Run it, then write the threshold value it reports here: `_____`.
   For comparison, our pipeline's core threshold is 0.335 (plus a +0.025 offset correction), and its grow threshold is 0.161. 📸
5. **Clean up.** Toolbox → Classification → Post Classification:
   1. **Classification Aggregation**, minimum size 100 pixels (= 4 ha, our minimum mapping unit).
   2. **Classification Smoothing**, kernel size 3.
6. **To a vector.** Toolbox → Classification → Post Classification → **Classification to Vector**.
   Keep the "burned" class only. Export as shapefile: `pg_perimeter_envi.shp`. 📸 *the outline over the post-fire image*
7. **Compare.** Load our GeoJSON and the MTBS GeoJSON in the same view.
   📸 *all three outlines together*. Write the ENVI area here: `_____` acres.

Then send Claude the `.shp` (all its files) and the threshold value. Claude computes the overlap (IoU) with MTBS and with our perimeter, using the same code as in the story.

## Part B: ENVI Agent (plain-English request)

Set up the OpenAI key once, as the GeoChallenge slide deck shows. **Type it yourself, and never put it in a file in this folder.**
Then open ENVI Agent, load the same `.tif`, and try these prompts one at a time:

1. `This raster has 4 bands: pre-fire NIR, pre-fire SWIR, post-fire NIR, post-fire SWIR. Compute the differenced Normalized Burn Ratio (dNBR).`
2. `Find a burned / unburned threshold automatically using Otsu's method and tell me the value.`
3. `Remove burned patches smaller than 4 hectares, smooth the result, and export the burned area as a polygon shapefile.`
4. `How many acres are inside the burned polygon?`

📸 *each prompt and the Agent's reply.* Also note what it did well and where you had to correct it. That honest note is worth more to the judges than a perfect demo.

## Part C: what goes into the StoryMap

One short new section, placed after "06 · Validation": **"Cross-check in ENVI and ENVI Agent"**
- 2–3 sentences on what you did.
- One image: ENVI's outline, ours and MTBS together.
- One line comparing the three areas, for example: ENVI ___ ac · ours 126,030 ac · MTBS 138,178 ac.
- One screenshot of an ENVI Agent prompt and its answer.

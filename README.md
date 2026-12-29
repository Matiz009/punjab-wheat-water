# Punjab wheat water productivity

## Question
How many kilograms of wheat does each district of Punjab, Pakistan, produce per cubic metre of water consumed?
Covers the 2022-23 and 2023-24 seasons. Islamabad is included.

## Answer in brief
- Irrigated districts ranged from 0.65 to 1.14 kg/m³ in 2022-23, and from 0.75 to 1.28 in 2023-24.
- Results are reported as top, middle and bottom thirds. Exact places are not meaningful.
- **The cross-check does not support the ranking well.** Its rank correlation with the main result for irrigated
  districts is 0.40 in 2022-23 and 0.08 in 2023-24. Treat the thirds as indicative.

One-page summary: [outputs/summary.pdf](outputs/summary.pdf)

![District map](outputs/map.png)

## Data
| Input | Used for |
|---|---|
| Crop Reporting Service (CRS) Punjab, *Final Rabi Estimates 2023-24*, wheat tables | Area, production, yield |
| `crs_water_2023_24.csv` | Irrigation applied, 2023-24 only |
| `pak_admin_boundaries.shp.zip`, admin level 3 | District boundaries |
| FAO WaPOR v3 level 2 (100 m), AETI and NPP, through Google Earth Engine | Water consumed; plant growth |
| ESA WorldCereal 2021 v100, `wintercereals` (10 m) | Wheat mask |

The irrigation CSV was transcribed from a stored copy of the CRS PDF. Its unirrigated total is 14 thousand acres above
the PDF's, so only its water volumes are used and areas come from the PDF. The Lahore and Chakwal entries are uncertain
because the source is unclear.

## Method
- **Season:** 1 November to 30 April, 18 dekads (10-day periods). Daily rates are multiplied by the days in each dekad, then summed.
- **Mask:** 100 m pixels with at least 60% winter cereals.
- **Main result (kg/m³):** CRS yield (kg/ha) ÷ (seasonal AETI in mm × 10).
- **Cross-check (kg/m³):** NPP yield ÷ (the same AETI × 10), where NPP yield = seasonal NPP (gC/m²) × 22.222 ×
  above-ground share × harvest index ÷ (1 − moisture).
- **Irrigation (m³/kg):** million acre-feet × 1233.48 × 10⁶ ÷ production in kg.
- **Units:** 37. Murree is merged into Rawalpindi, Talagang into Chakwal, Wazirabad into Gujranwala, and Kot Addu into
  Muzaffargarh. Area and production are summed and yield is recomputed.
- **Groups:** thirds, set separately for 32 irrigated and 5 rainfed districts (Attock, Rawalpindi, Islamabad, Jhelum,
  Chakwal).
- **Stress tests:** 50% and 70% masks, and an 11 November to 20 April season. A district is "uncertain" if any test
  changes its group.

Constants in the cross-check. They change its level, but no ranking, group or correlation:

| Constant | Value | Source |
|---|---|---|
| NPP to dry matter | 22.222 | FAO WaPOR v3 wiki (0.45 gC per g dry matter). Seen as a search excerpt; page not opened |
| Harvest index | 0.37 | [IHE Delft, WaPOR Biomass Production Validation Exercise, Annex 1](https://ocw.un-ihe.org/mod/resource/view.php?id=20003); range 0.15–0.50 |
| Moisture | 0.15 | Same annex, which gives 14–17% |
| Above-ground share | 0.70 | **Provisional.** From a search excerpt saying roots are about 30% of wheat dry matter; paper not confirmed |

FAO's WaPOR v2 methodology gives a harvest index of 0.48 (also seen only as an excerpt). Using it would raise the
cross-check by about 30%.

## Results
`*` = uncertain.

**Irrigated districts**

| | 2022-23 | 2023-24 |
|---|---|---|
| Top | Bahawalnagar, Bahawalpur*, Chiniot, Faisalabad, Hafizabad, Kasur, Lahore, Nankana Sahib, Okara, Pakpattan, Toba Tek Singh | Bahawalnagar, Chiniot, Faisalabad, Kasur, Lahore, Nankana Sahib, Okara, Pakpattan, Sahiwal*, Toba Tek Singh, Vehari |
| Middle | Bhakkar, Gujranwala, Jhang, Khanewal, Lodhran, Mianwali, Multan*, Rahim Yar Khan, Sahiwal*, Sheikhupura, Vehari | Bahawalpur*, Dera Ghazi Khan, Gujranwala, Hafizabad, Jhang, Khanewal, Lodhran, Multan, Rahim Yar Khan, Rajanpur*, Sheikhupura |
| Bottom | Dera Ghazi Khan, Gujrat, Khushab, Layyah, Mandi Bahauddin*, Muzaffargarh, Narowal, Rajanpur, Sargodha, Sialkot | Bhakkar, Gujrat, Khushab, Layyah, Mandi Bahauddin*, Mianwali, Muzaffargarh, Narowal, Sargodha, Sialkot |

**Rainfed districts**

| | 2022-23 | 2023-24 |
|---|---|---|
| Top | Attock, Jhelum | Islamabad, Rawalpindi |
| Middle | Islamabad, Rawalpindi | Chakwal, Jhelum |
| Bottom | Chakwal | Attock |

**Main result against cross-check**

| | 2022-23 | 2023-24 |
|---|---|---|
| Spearman, irrigated (32) | 0.40 | 0.08 |
| Spearman, rainfed (5) | -0.30 | 0.50 |
| Same third in both, irrigated | 15 of 32 | 9 of 32 |
| Same third in both, rainfed | 0 of 5 | 3 of 5 |

![Water productivity with stress-test range](outputs/ranked.png)

![Yield against water consumed](outputs/scatter.png)

**Irrigation applied against water consumed, 2023-24**

| | Applied (mm) | Consumed (mm) | Applied ÷ consumed |
|---|---|---|---|
| Bhakkar | 437 | 295 | 1.48 |
| Layyah | 468 | 324 | 1.44 |
| Other irrigated districts | | | 0.21–1.07 |

Across Punjab, 0.78 m³ of irrigation was applied per kg of wheat. Water consumed also includes rain and soil moisture.

The same results are in an interactive page in `site/` (map, sortable table, method and limits).

Full results: `data/processed/ranking.csv` and `data/processed/water_applied_vs_consumed.csv`.

## Limits
- The mask is from 2021 but used for both seasons, and it includes barley and rye.
- In 2023-24 the mask covers 81% of the CRS wheat area overall. It covers under 40% in Rawalpindi, Jhelum, Islamabad,
  Gujrat, Khushab and Bhakkar, and more than 110% in Bahawalpur, Rajanpur, Muzaffargarh and Pakpattan.
- CRS yields describe a whole district, while water is measured only on masked pixels.
- Thirteen of 37 districts change group between the two seasons, including all five rainfed ones. This is separate from
  the "uncertain" label.
- The shorter season raises every district's value, because it counts less water against the same yield.
- Two seasons are too few to show a trend.
- The results describe differences between districts. They do not show what causes them.

## How to rerun
Needs Python 3.13 and a Google Earth Engine project. Put the three input files in `data/raw/`.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\earthengine authenticate
$env:EE_PROJECT = "your-project-id"
$env:PYTHONUTF8 = "1"

.venv\Scripts\python scripts\extract_wheat.py   # wheat tables from the PDF
.venv\Scripts\python scripts\boundaries.py      # check: district names
.venv\Scripts\python scripts\wapor_meta.py      # check: image counts, units, scales
.venv\Scripts\python scripts\merge_wheat.py     # 37 units
.venv\Scripts\python scripts\water_use.py --variants mask60 mask50 mask70 mask60_short
.venv\Scripts\python scripts\ranking.py         # results and stress tests
.venv\Scripts\python scripts\outputs.py         # map, charts, PDF
.venv\Scripts\python scripts\site_data.py       # website data and downloads
```

The `water_use.py` step takes about three minutes; it is the main one that uses Earth Engine.

### Website
`site/` is a static page with no build step. Open `site/index.html` in a browser to view it. To deploy on Vercel, set the
project's Root Directory to `site` and the framework preset to Other. The figures written into `site/index.html` are
typed in, so update them by hand if the results change.

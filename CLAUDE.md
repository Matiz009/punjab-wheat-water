## Inputs (data/raw/, never edit; write to data/processed/)
- Final Rabi Estimates 2023-24.pdf: official CRS estimates. Use only the WHEAT
  tables. Has 2023-24 and 2022-23. Source for area, production, yield.
- crs_water_2023_24.csv: irrigation applied, 2023-24 only.
  water_applied_maf is TOTAL volume in million acre-feet, not per kg.
  Use only that column; take areas from the Rabi PDF. Lahore and
  Chakwal are uncertain.
- pak_admin_boundaries.shp.zip: use admin 3 (districts; admin 2 is
  divisions), Punjab plus Islamabad.
If a file is missing or unreadable, stop and tell me.

## Earth Engine
- Python API, project "firstagent-502410". I have already run
  "earthengine authenticate". If login fails, ask me to fix it.
- Water: projects/UNFAO/wapor/v3/L2-AETI-D
- Growth: projects/UNFAO/wapor/v3/L2-NPP-D
- Wheat mask: ESA/WorldCereal/2021/MODELS/v100, product
  "wintercereals". It includes barley and rye; state this as a limit.

## Method
- Seasons: 1 Nov to 30 Apr, 2022-23 and 2023-24 (18 dekads each).
- AETI and NPP are daily rates. Multiply each image by the days in its
  dekad (third dekad = 8 to 11 days), then sum.
- Mask: wheat share per 100 m pixel from the 10 m map; keep >= 60%.
- Yield kg/ha = maund/acre * 98.84.
- HEADLINE kg/m3 = CRS yield / (seasonal AETI mm * 10).
- CROSS-CHECK = NPP yield / (same AETI * 10), where NPP yield kg/ha =
  seasonal NPP gC/m2 * 22.222 * above-ground share * harvest index /
  (1 - moisture). Cite a source for each constant.
- Irrigation m3/kg = maf * 1233.48e6 / production kg.
- Use 37 units. Merge Murree>Rawalpindi, Talagang>Chakwal,
  Wazirabad>Gujranwala, Kot Addu>Muzaffargarh, Taunsa>D.G. Khan where
  present. Sum area and production, then recompute yield. Never
  average yields. Show me name mismatches before merging.
- Rank rainfed districts separately: Attock, Rawalpindi, Islamabad,
  Jhelum, Chakwal.

## Rules
- Read scale factors and units from metadata. Never assume them.
- Never invent, fill or estimate missing data. Stop and tell me.
- Don't change the method to get a nicer result.
- Report top/middle/bottom groups, not exact ranks.
- Don't claim causes, or that this is the first study of its kind.
- I am the only commit author. No co-author lines. Don't push to
  GitHub or deploy without my OK.
- After each phase, show the checks and wait for my OK.

## Phases
1. DATA. Set up folders, a virtual environment, requirements.txt and
   .gitignore. Print WaPOR image counts, dates, bands, units, scales.
   Extract the wheat tables to CSV. Print the boundary district list
   and all name mismatches.
   Checks: 18 images per season; district areas and production sum to
   the PDF's Punjab totals; show Okara, Layyah, Attock, Bahawalnagar
   and Lahore for me to compare with the PDF.
2. WATER USE. Mean seasonal AETI, NPP and wheat pixel area per
   district and season.
   Checks: flag wheat pixels under 5,000 ha, and irrigated districts
   outside 250-500 mm (a rough range, not a hard limit).
3. RANKING. Headline and cross-check for both seasons. Stress-test
   with 50% and 70% masks and an 11 Nov-20 Apr season. Spearman
   between the two methods. Compare mask area with CRS area. Label
   districts that change group "uncertain".
   Compare water consumed with irrigation applied for 2023-24,
   especially Layyah and Bhakkar.
   Checks: Okara near 1 kg/m3 (0.1 or 10 means a unit error);
   Punjab irrigation about 0.78 m3/kg.
4. OUTPUTS. District map, yield vs water scatter, ranked chart with
   stress-test ranges, one-page PDF, and README (question, data,
   method, results, limits, how to rerun). State that the irrigation
   CSV was transcribed from a stored copy of the CRS PDF, and that its
   unirrigated total is 14 (000 acres) above the PDF's.
5. WEBSITE. Static page ready for Vercel: clickable district map,
   sortable table, method and limits. Must work on mobile.

Start Phase 1 now. Stop when its checks are done.

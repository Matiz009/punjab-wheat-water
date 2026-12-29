"""Print WaPOR counts, dates, bands, units and scales. Metadata only."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import ee

COLLECTIONS = ["projects/UNFAO/wapor/v3/L2-AETI-D", "projects/UNFAO/wapor/v3/L2-NPP-D"]
SEASONS = {"2022-23": ("2022-11-01", "2023-05-01"), "2023-24": ("2023-11-01", "2024-05-01")}


def season_info(cid, season):
    start, end = SEASONS[season]
    return ee.ImageCollection(cid).filterDate(start, end).sort("system:time_start").getInfo()


def main():
    project = os.environ.get("EE_PROJECT")
    if not project:
        sys.exit("Set EE_PROJECT to your Earth Engine project ID.")
    ee.Initialize(project=project)
    jobs = [(c, s) for c in COLLECTIONS for s in SEASONS]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda j: season_info(*j), jobs))
    for (cid, season), info in zip(jobs, results):
        feats = info["features"]
        print(f"\n{cid} {season}: {len(feats)} images", "OK" if len(feats) == 18 else "CHECK FAILED")
        print("  collection properties:", info.get("properties"))
        for f in feats:
            print("  ", f["id"].split("/")[-1], [b["id"] for b in f["bands"]])
        if feats:
            print("  first image properties:", feats[0]["properties"])
            print("  first image bands:", feats[0]["bands"])


if __name__ == "__main__":
    main()

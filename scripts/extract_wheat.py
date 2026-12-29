"""Extract the five CRS wheat tables (PDF pages 3-7) to CSV and check them.

Columns are assigned by x position, so a blank cell stays blank.
District names are kept exactly as printed; nothing is merged here.
"""
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/raw/Final Rabi Estimates 2023-24.pdf"
OUT = ROOT / "data/processed"
TABLES = {  # page: (title fragment, column prefix)
    3: ("(Area in '000 acres)", "area_000ac"),
    4: ("(Production in '000 tons)", "production_000t"),
    5: ("(Avg.Yield in maund/acre)", "yield_maund_ac"),
    6: ("(Area in '000 hect)", "area_000ha"),
    7: ("(Avg.Yield Kg/Hect)", "yield_kg_ha"),
}
SEASONS = ["2023-24", "2022-23"]
KINDS = ["irrigated", "unirrigated", "total"]


def read_page(page, title, prefix):
    text = page.extract_text()
    if "WHEAT" not in text or title not in text:
        raise SystemExit(f"page {page.page_number}: expected WHEAT {title}")
    lines = page.extract_text_lines(return_chars=False)
    words = page.extract_words()
    header = next(l for l in lines if l["text"].startswith("Districts"))
    heads = [w for w in words if abs(w["top"] - header["top"]) < 3 and w["text"] != "Districts"]
    if [w["text"] for w in heads] != ["IRRI", "UN-IRRI", "TOTAL"] * 3:
        raise SystemExit(f"page {page.page_number}: unexpected header {[w['text'] for w in heads]}")
    centres = [(w["x0"] + w["x1"]) / 2 for w in heads]
    left = heads[0]["x0"] - 15
    rows = []
    division = None
    for line in lines:
        if line["top"] <= header["top"] + 3 or line["text"].startswith("Source"):
            continue
        ws = [w for w in words if abs(w["top"] - line["top"]) < 3]
        name = " ".join(w["text"] for w in ws if w["x0"] < left and not w["text"][0].isdigit())
        cells = {}
        for w in ws:
            try:
                value = float(w["text"])
            except ValueError:
                continue
            c = (w["x0"] + w["x1"]) / 2
            i = min(range(9), key=lambda k: abs(centres[k] - c))
            if i in cells:
                raise SystemExit(f"page {page.page_number}: two values in one cell, {name}")
            cells[i] = value
        if not name or not cells:
            continue
        if name in ("PUNJAB", "NORTH PUNJAB", "SOUTH PUNJAB"):
            level = "province" if name == "PUNJAB" else "region"
        elif "DIV" in name or name.endswith("DV:"):
            level, division = "division", name
        else:
            level = "district"
        for s, season in enumerate(SEASONS):
            row = {"name": name, "level": level, "season": season,
                   "division": division if level in ("district", "division") else None}
            row.update({f"{prefix}_{k}": cells.get(3 * s + j) for j, k in enumerate(KINDS)})
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    merged = None
    with pdfplumber.open(PDF) as pdf:
        for page_no, (title, prefix) in TABLES.items():
            df = read_page(pdf.pages[page_no - 1], title, prefix)
            keys = ["name", "level", "season", "division"]
            merged = df if merged is None else merged.merge(df, on=keys, how="outer", validate="1:1")
    OUT.mkdir(parents=True, exist_ok=True)
    merged.to_csv(OUT / "crs_wheat_as_printed.csv", index=False)

    d = merged[merged.level == "district"]
    print("districts as printed:", d.name.nunique())
    print("\nDISTRICT SUMS vs PDF PUNJAB ROW")
    for season in SEASONS:
        p = merged[(merged.level == "province") & (merged.season == season)].iloc[0]
        for prefix in ("area_000ac", "production_000t", "area_000ha"):
            for k in KINDS:
                col = f"{prefix}_{k}"
                s = d.loc[d.season == season, col].sum()
                print(f"{season} {col:30s} sum={s:10.1f} pdf={p[col]:10.1f} diff={s - p[col]:+.1f}")
    print("\nDIVISION SUMS that differ from the printed row by more than 1 (000 ac) or 0.3 (000 t)")
    for prefix, tol in (("area_000ac", 1.01), ("production_000t", 0.31)):
        col = f"{prefix}_total"
        sums = d.groupby(["division", "season"])[col].sum()
        divs = merged[merged.level == "division"].set_index(["name", "season"])[col]
        for key, v in divs.items():
            if abs(sums[key] - v) > tol:
                print(col, key, "sum", round(sums[key], 1), "printed", v)
    print("\nROW CHECK: maund/acre * 98.84, and production/area, vs printed kg/ha (over 1% off)")
    a = d["yield_maund_ac_total"] * 98.84
    b = d["production_000t_total"] / d["area_000ha_total"] * 1000
    y = d["yield_kg_ha_total"]
    bad = d[((a / y - 1).abs() > 0.01) | ((b / y - 1).abs() > 0.01) | y.isna()]
    print(bad[["name", "season", "yield_maund_ac_total", "yield_kg_ha_total"]].assign(
        from_maund=a.round(0), from_prod=b.round(0)).to_string(index=False) if len(bad) else "none")
    cols = ["name", "season"] + [f"{t[1]}_total" for t in TABLES.values()]
    show = d[d.name.isin(["Okara", "Layyah", "Attock", "Bahawalnagar", "Lahore"])]
    print("\nCOMPARE WITH PDF (total columns)")
    print(show[cols].to_string(index=False))


if __name__ == "__main__":
    main()

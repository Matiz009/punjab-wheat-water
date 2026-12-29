"""The 37 analysis units and the confirmed name matches. Unit names follow the boundary file."""
BOUNDARY_TO_UNIT = {"Murree": "Rawalpindi"}
PDF_TO_UNIT = {
    "D.G. Khan": "Dera Ghazi Khan", "M.B.Din": "Mandi Bahauddin", "T.T. Singh": "Toba Tek Singh",
    "Rajan Pur": "Rajanpur", "Muzzafargargh": "Muzaffargarh", "Kot Addu": "Muzaffargarh",
    "Muree": "Rawalpindi", "Talagang": "Chakwal", "Wazirabad": "Gujranwala",
}
RAINFED = {"Attock", "Rawalpindi", "Islamabad", "Jhelum", "Chakwal"}
KG_HA_PER_MAUND_ACRE = 98.84
KG_PER_MAUND = 40  # implied by 98.84 = 40 kg * 2.471 acre/ha

# NPP to yield. These scale all districts equally, so they never affect ranks or Spearman.
# 1 gC/m2 = 1 / 0.45 g dry matter * 10 = 22.222 kg/ha. Source: FAO WaPOR v3 wiki, NPP page
# (0.45 gC/gDM, after Ajtay et al. 1979) and TBP page (22.222).
NPP_TO_DRY_KG_HA = 22.222
# PROVISIONAL: about 30% of wheat dry matter in roots at maturity. Seen only as a search
# excerpt of a Plant and Soil root:shoot study (link.springer.com); confirm the exact paper.
WHEAT_ABOVE_GROUND = 0.70
# IHE Delft, WaPOR Biomass Production Validation Exercise, Annex 1 (ocw.un-ihe.org, id=20003):
# wheat harvest index typical 0.37 (range 0.15-0.50), moisture 14-17%.
# FAO WaPOR v2 methodology (2020) gives a reference harvest index of 0.48.
WHEAT_HARVEST_INDEX = 0.37
WHEAT_MOISTURE = 0.15  # inside the 14-17% range

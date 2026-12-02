"""GRACE/GRACE-FO groundwater storage anomaly over the Quetta region.

GWS = TWS (JPL mascon, CRI filtered) minus GLDAS Noah 2.1 soil moisture, snow and
canopy water, each as an anomaly against its own 2004-2009 mean (the GRACE baseline).
Writes outputs/grace_gws_monthly.csv.
"""
import csv
import os

import common

ee = common.init()
# Mascons are 3 degrees native; a 1 degree box around the valley picks the cells it falls in.
REGION = ee.Geometry.Rectangle([66.5, 29.7, 67.5, 30.7])
tws = ee.ImageCollection("NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI").select("lwe_thickness")
noah = ee.ImageCollection("NASA/GLDAS/V021/NOAH/G025/T3H")
SM = ["SoilMoi0_10cm_inst", "SoilMoi10_40cm_inst", "SoilMoi40_100cm_inst",
      "SoilMoi100_200cm_inst", "SWE_inst", "CanopInt_inst"]  # all kg m-2 = mm


def month_row(img):
    t0 = ee.Date(img.get("system:time_start"))
    d = ee.Date(t0.format("YYYY-MM-01"))
    tws_cm = img.reduceRegion(ee.Reducer.mean(), REGION, 55000).get("lwe_thickness")
    w = noah.filterDate(d, d.advance(1, "month")).select(SM).mean()
    w = w.reduce(ee.Reducer.sum()).rename("w")
    w_mm = w.reduceRegion(ee.Reducer.mean(), REGION, 27000).get("w")
    return ee.Feature(None, {"date": t0.format("YYYY-MM-dd"), "tws_cm": tws_cm, "sw_mm": w_mm})


rows = []
fc = ee.FeatureCollection(tws.map(month_row))
for f in fc.getInfo()["features"]:
    p = f["properties"]
    if p.get("tws_cm") is not None and p.get("sw_mm") is not None:
        rows.append((p["date"], p["tws_cm"], p["sw_mm"] / 10.0))

base = [r for r in rows if "2004" <= r[0][:4] <= "2009"]
sw0 = sum(r[2] for r in base) / len(base)
tw0 = sum(r[1] for r in base) / len(base)
out = os.path.join(common.ROOT, "outputs", "grace_gws_monthly.csv")
with open(out, "w", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["date", "tws_anom_cm", "soil_snow_canopy_anom_cm", "gws_anom_cm"])
    for d, t, s in rows:
        wr.writerow([d, round(t - tw0, 3), round(s - sw0, 3), round((t - tw0) - (s - sw0), 3)])
print(len(rows), "months written to", out)

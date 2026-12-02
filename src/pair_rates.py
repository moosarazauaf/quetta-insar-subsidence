"""Rate seen by each single interferogram at the GPS stations, short pairs against near-annual pairs.

A check that needs no time-series inversion: for every unwrapped LiCSAR pair, the displacement
at each station (300 m median, referenced to the bedrock foothills, divided by the up component)
is divided by the pair's time span. If the short (6 to 24 day) and near-annual (330 to 400 day)
pairs disagree, one of the two sets is biased, and so is any time series that mixes them.
Writes outputs/pair_rates.json.
usage: python pair_rates.py
"""
import glob
import json
import os
from datetime import datetime

import numpy as np
from osgeo import gdal

import common
import insar_lib as L

gdal.UseExceptions()
R2MM = 55.465763 / (4 * np.pi)  # Sentinel-1 C-band: mm of line-of-sight change per radian


def main():
    out = {}
    for fr in common.FRAMES:
        g = os.path.join(common.ROOT, "data", "licsar", fr, "GEOC")
        src = gdal.Open(os.path.join(g, f"{fr}.geo.hgt.tif"))
        gt, h = src.GetGeoTransform(), src.ReadAsArray()
        up = gdal.Open(os.path.join(g, f"{fr}.geo.U.tif")).ReadAsArray()
        grid = {"lat": gt[3] + gt[5] * (np.arange(h.shape[0]) + 0.5), "lon": gt[0] + gt[1] * (np.arange(h.shape[1]) + 0.5)}
        rates = {"short": [], "annual": []}
        for p in sorted(glob.glob(os.path.join(g, "20*_*", "*.geo.unw.tif"))):
            a, b = (datetime.strptime(x, "%Y%m%d") for x in os.path.basename(p)[:17].split("_"))
            days = (b - a).days
            u = gdal.Open(p).ReadAsArray().astype("float32")
            u[u == 0] = np.nan  # LiCSAR writes 0 where unwrapping failed
            ref = np.isfinite(u) & (h >= L.REF_HGT[0]) & (h <= L.REF_HGT[1])
            if ref.sum() < 1000:
                continue
            v = (u - np.nanmedian(u[ref])) * R2MM / up
            yr = days / 365.25
            rates["annual" if days >= 330 else "short"].append([L.disk_median(grid, v, la, lo, 300.0)[0] / yr for _, la, lo, *_ in L.GPS])
        # positive = sinking: the same stations sink in the LiCSBAS time series, and their pair rates here are positive
        out[fr] = {k: {"pairs": len(r), "median_sinking_mm_yr": dict(zip([s[0] for s in L.GPS], np.round(np.nanmedian(np.array(r), 0), 1).tolist()))}
                   for k, r in rates.items()}
    json.dump(out, open(os.path.join(common.ROOT, "outputs", "pair_rates.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

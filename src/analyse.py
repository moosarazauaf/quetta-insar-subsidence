"""Velocity, vertical decomposition, time series, GPS comparison and exposure numbers.

Reads the LiCSBAS output of both frames, re-references them to the foothill bedrock,
fits linear rates over the period both geometries share, decomposes to vertical and
east, and writes:
  outputs/results_<net>.json          every number quoted in the README
  outputs/gps_comparison_<net>.csv    InSAR against the published GPS rates
  outputs/centre_timeseries_<net>.csv time series at the subsidence centre
  outputs/velocity_grids_<net>.npz    grids used by figures.py
<net> is 'short' (pairs of at most 24 days) or 'all' (short plus near-annual pairs).
usage: python analyse.py short|all
"""
import csv
import json
import os
import sys

import numpy as np
from scipy.ndimage import median_filter

import common
import insar_lib as L

OUT = os.path.join(common.ROOT, "outputs")
A, D = common.FRAMES
NET = sys.argv[1] if len(sys.argv) > 1 else "short"
assert NET in ("short", "all"), NET
TS = {"short": "TS_GEOCml1_short", "all": "TS_GEOCml1"}[NET]
CLASSES = [-50.0, -100.0]  # mm/yr vertical: sinking faster than 5 and 10 cm/yr


def roads():
    data = json.load(open(os.path.join(common.ROOT, "data", "osm", "roads_main.json"), encoding="utf-8"))
    out = []
    for el in data["elements"]:
        if el["type"] == "way" and "geometry" in el:
            hw = el["tags"]["highway"].replace("_link", "")
            out.append((hw, np.array([[g["lon"], g["lat"]] for g in el["geometry"]])))
    return out


def road_lengths(a, field, ways, step_m=10.0):
    """km of road per highway class whose velocity is below each threshold (and with any data)."""
    res = {}
    for hw, xy in ways:
        lon, lat = xy[:, 0], xy[:, 1]
        dx = np.diff(lon) * 111320.0 * np.cos(np.radians(lat[:-1]))
        dy = np.diff(lat) * 111320.0
        seg = np.hypot(dx, dy)
        for k in range(len(seg)):
            n = max(1, int(np.ceil(seg[k] / step_m)))
            f = (np.arange(n) + 0.5) / n
            v = L.sample(a, field, lat[k] + f * (lat[k + 1] - lat[k]), lon[k] + f * (lon[k + 1] - lon[k]))
            r = res.setdefault(hw, {"total_km": 0.0, "data_km": 0.0, **{f"lt{int(-c)}_km": 0.0 for c in CLASSES}})
            piece = seg[k] / n / 1000.0
            r["total_km"] += piece * n
            r["data_km"] += piece * np.isfinite(v).sum()
            for c in CLASSES:
                r[f"lt{int(-c)}_km"] += piece * (v < c).sum()
    return {k: {kk: round(vv, 1) for kk, vv in r.items()} for k, r in res.items()}


def main():
    a = L.reference(L.load(A, TS))
    d = L.reference(L.load(D, TS))
    t0, t1 = max(a["dates"][0], d["dates"][0]), min(a["dates"][-1], d["dates"][-1])
    va, na = L.fit_velocity(a, t0, t1)
    vd, nd = L.fit_velocity(d, t0, t1)
    vd_on_a = L.regrid_to(d, a, vd)
    d_on_a = {"E": L.regrid_to(d, a, d["E.geo"]), "U": L.regrid_to(d, a, d["U.geo"])}
    vu, ve = L.decompose(va, vd_on_a, a, d_on_a)

    # Valley box used for summary statistics (the clip also holds the hills used as reference)
    x0, y0, x1, y1 = common.BOX
    inbox = ((a["lat"][:, None] >= y0) & (a["lat"][:, None] <= y1)
             & (a["lon"][None, :] >= x0) & (a["lon"][None, :] <= x1))
    valid = np.isfinite(vu) & inbox
    vu_s = median_filter(np.where(np.isfinite(vu), vu, 0.0), size=3)  # 3x3 median: no single-pixel peaks
    vu_s[~np.isfinite(vu)] = np.nan
    ic, jc = np.unravel_index(np.nanargmin(np.where(valid, vu_s, np.nan)), vu.shape)
    clat, clon = float(a["lat"][ic]), float(a["lon"][jc])
    sub = valid & (vu < -10.0)
    px = L.pixel_area_m2(a)

    # Time series at the centre: 3x3 mean, LOS divided by the up component (pure vertical assumption)
    ts = {}
    for f in (a, d):
        i = int(np.argmin(abs(f["lat"] - clat)))
        j = int(np.argmin(abs(f["lon"] - clon)))
        los = np.nanmean(f["cum"][:, i - 1:i + 2, j - 1:j + 2], axis=(1, 2))
        up = float(f["U.geo"][i, j])
        ts[f["frame"]] = (f["dates"], los, los / up, up)
    with open(os.path.join(OUT, f"centre_timeseries_{NET}.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "date", "los_mm", "vertical_equiv_mm"])
        for fr, (dates, los, vert, _) in ts.items():
            for x, l1, v1 in zip(dates, los, vert):
                w.writerow([fr, x.strftime("%Y-%m-%d"), round(float(l1), 1), round(float(v1), 1)])

    # Total vertical lowering at the centre over the shared period, from the fitted rate
    years = (t1 - t0).days / 365.25

    # GPS comparison, 300 m radius medians
    gps_rows = []
    for name, lat, lon, rate, period in L.GPS:
        m, n = L.disk_median(a, vu, lat, lon, 300.0)
        la, _ = L.disk_median(a, va, lat, lon, 300.0)
        ld, _ = L.disk_median(a, vd_on_a, lat, lon, 300.0)
        gps_rows.append({"station": name, "lat": lat, "lon": lon, "gps_rate_mm_yr": -rate,
                         "gps_period": period, "insar_vertical_mm_yr": round(m, 1),
                         "insar_los_asc_mm_yr": round(la, 1), "insar_los_desc_mm_yr": round(ld, 1),
                         "n_pixels": n, "difference_mm_yr": round(m + rate, 1) if np.isfinite(m) else None})
    with open(os.path.join(OUT, f"gps_comparison_{NET}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(gps_rows[0]))
        w.writeheader()
        w.writerows(gps_rows)

    # Exposure: building centroids and main roads in each sinking class
    b = np.loadtxt(os.path.join(common.ROOT, "data", "buildings", "open_buildings_v3_centroids.csv"),
                   delimiter=",", skiprows=1)
    bv = L.sample(a, vu, b[:, 1], b[:, 0])
    exposure = {"buildings_total": int(len(b)), "buildings_with_data": int(np.isfinite(bv).sum())}
    for c in CLASSES:
        exposure[f"buildings_lt{int(-c)}"] = int((bv < c).sum())
    exposure["roads"] = road_lengths(a, vu, roads())

    res = {
        "network": NET,
        "frames": {A: {"epochs": len(a["dates"]), "first": str(a["dates"][0].date()),
                       "last": str(a["dates"][-1].date()), "epochs_in_common_period": na,
                       "ref_pixels": a["ref_n"], "ref_shift_mm_yr": round(a["ref_vel_shift"], 2),
                       "licsbas_refarea": a["refarea"].decode(), "valid_pixels": int(np.isfinite(a["vel"]).sum()),
                       "pixels_in_clip": int(a["vel"].size)},
                   D: {"epochs": len(d["dates"]), "first": str(d["dates"][0].date()),
                       "last": str(d["dates"][-1].date()), "epochs_in_common_period": nd,
                       "ref_pixels": d["ref_n"], "ref_shift_mm_yr": round(d["ref_vel_shift"], 2),
                       "licsbas_refarea": d["refarea"].decode(), "valid_pixels": int(np.isfinite(d["vel"]).sum()),
                       "pixels_in_clip": int(d["vel"].size)}},
        "common_period": [str(t0.date()), str(t1.date())],
        "los_full_period_peak_mm_yr": {A: round(float(np.nanmin(median_filter(np.nan_to_num(a["vel"]), 3))), 1),
                                       D: round(float(np.nanmin(median_filter(np.nan_to_num(d["vel"]), 3))), 1)},
        "vertical": {
            "valid_pixels_in_box": int(valid.sum()),
            "peak_mm_yr_3x3median": round(float(vu_s[ic, jc]), 1),
            "peak_location": [round(clat, 4), round(clon, 4)],
            "min_single_pixel_mm_yr": round(float(np.nanmin(np.where(valid, vu, np.nan))), 1),
            "median_all_valid_mm_yr": round(float(np.median(vu[valid])), 1),
            "median_subsiding_lt10_mm_yr": round(float(np.median(vu[sub])), 1),
            "area_lt10_km2": round(float(sub.sum() * px / 1e6), 1),
            "area_lt50_km2": round(float((valid & (vu < -50)).sum() * px / 1e6), 1),
            "area_lt100_km2": round(float((valid & (vu < -100)).sum() * px / 1e6), 1),
            "volume_loss_rate_km3_yr": round(float(-np.sum(vu[sub]) / 1000.0 * px / 1e9), 4),
            "east_median_in_subsiding_mm_yr": round(float(np.nanmedian(ve[sub])), 1),
            "east_p95_abs_in_subsiding_mm_yr": round(float(np.nanpercentile(abs(ve[sub]), 95)), 1),
            "lowering_at_peak_over_common_period_cm": round(float(-vu_s[ic, jc] * years / 10.0), 1),
            "reference_area_vertical_std_mm_yr": round(float(np.nanstd(vu[a["ref_mask"]])), 1),
        },
        "centre_timeseries": {fr: {"up_component": round(up, 3),
                                   "total_los_mm": round(float(los[-1] - los[0]), 1),
                                   "total_vertical_equiv_mm": round(float(vert[-1] - vert[0]), 1),
                                   "span": [str(dts[0].date()), str(dts[-1].date())]}
                              for fr, (dts, los, vert, up) in ts.items()},
        "gps": gps_rows,
        "exposure": exposure,
    }
    json.dump(res, open(os.path.join(OUT, f"results_{NET}.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(OUT, f"velocity_grids_{NET}.npz"), vu=vu, ve=ve, va=va, vd_on_a=vd_on_a,
                        lat=a["lat"], lon=a["lon"], hgt=a["hgt"], ref=a["ref_mask"],
                        centre=np.array([clat, clon]))
    print(json.dumps({k: res[k] for k in ["common_period", "vertical", "los_full_period_peak_mm_yr"]}, indent=1))


if __name__ == "__main__":
    main()

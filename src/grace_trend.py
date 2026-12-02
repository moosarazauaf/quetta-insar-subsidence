"""Trends of the GRACE/GRACE-FO groundwater storage anomaly (outputs/grace_gws_monthly.csv).

Fits offset + trend + annual + semi-annual terms by least squares. The standard error
assumes independent monthly residuals, which they are not, so it is a lower bound.
Adds the results to outputs/grace_trends.json.
"""
import csv
import json
import os
from datetime import datetime

import numpy as np

import common

OUT = os.path.join(common.ROOT, "outputs")
REGION_KM2 = 1.0 * 111.32 * 1.0 * 111.32 * np.cos(np.radians(30.2))  # the 1 x 1 degree box


def load():
    rows = list(csv.DictReader(open(os.path.join(OUT, "grace_gws_monthly.csv"))))
    t = np.array([datetime.strptime(r["date"], "%Y-%m-%d") for r in rows])
    return t, {k: np.array([float(r[k]) for r in rows]) for k in ["tws_anom_cm", "gws_anom_cm"]}


def trend(t, y, start, end):
    use = (t >= start) & (t <= end)
    yr = np.array([x.year + (x.timetuple().tm_yday - 0.5) / 365.25 for x in t[use]])
    w = 2 * np.pi * yr
    X = np.vstack([np.ones_like(yr), yr - yr.mean(), np.sin(w), np.cos(w), np.sin(2 * w), np.cos(2 * w)]).T
    beta, res, *_ = np.linalg.lstsq(X, y[use], rcond=None)
    dof = use.sum() - X.shape[1]
    s2 = float(res[0]) / dof
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    return {"start": str(t[use][0].date()), "end": str(t[use][-1].date()), "months": int(use.sum()),
            "trend_cm_yr": round(float(beta[1]), 2), "se_cm_yr": round(float(se), 2),
            "trend_km3_yr": round(float(beta[1]) / 1e5 * REGION_KM2, 3)}


def main():
    t, s = load()
    out = {"region_km2": round(REGION_KM2, 0)}
    for key in s:
        out[key] = {
            "2002_2024": trend(t, s[key], datetime(2002, 1, 1), datetime(2024, 12, 31)),
            "2019_2024": trend(t, s[key], datetime(2019, 1, 1), datetime(2024, 12, 31)),
        }
    json.dump(out, open(os.path.join(OUT, "grace_trends.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    # self-check: a pure trend of -2 cm/yr plus a seasonal cycle is recovered
    tt = np.array([datetime(2005 + m // 12, m % 12 + 1, 15) for m in range(120)])
    yy = np.array([-2.0 * (x.year + (x.month - 0.5) / 12 - 2010) + 3 * np.sin(2 * np.pi * x.month / 12) for x in tt])
    assert abs(trend(tt, yy, tt[0], tt[-1])["trend_cm_yr"] + 2.0) < 0.05
    main()

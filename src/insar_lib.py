"""Reading LiCSBAS output and the small amount of arithmetic shared by the analysis scripts."""
import os
from datetime import datetime

import h5py
import numpy as np

import common

# GPS stations with coordinates and rates as printed in Kakar et al. (2020), Proc. IAHS 382, 595-607.
GPS = [  # name, lat, lon, rate mm/yr (subsidence positive), period
    ("QTIT", 30.16291436, 66.9888975, 120.2, "2008-08 to 2016-01"),
    ("QTAG", 30.16624095, 66.9908418, 106.8, "2006-07 to 2016-01"),
    ("JHAK", 30.18506981, 66.99151868, 88.3, "2011-06 to 2016-01"),
    ("SBKW", 30.19146625, 66.9591966, 29.0, "2012-01 to 2016-01"),
    ("KHAL", 30.30112026, 66.93319597, 35.1, "2009-04 to 2016-01"),
]
# Reference: bedrock foothills around the valley, 1900 to 2300 m, outside the alluvial floor.
REF_HGT = (1900.0, 2300.0)


def load(frame, ts="TS_GEOCml1"):
    path = os.path.join(common.ROOT, "work", frame, ts, "cum_filt.h5")
    with h5py.File(path, "r") as f:
        d = {k: f[k][()] for k in ["vel", "cum", "imdates", "mask", "coh_avg", "hgt", "E.geo",
                                   "N.geo", "U.geo", "vstd", "corner_lat", "corner_lon",
                                   "post_lat", "post_lon", "refarea"]}
    ny, nx = d["vel"].shape
    d["lat"] = d["corner_lat"] + d["post_lat"] * np.arange(ny)
    d["lon"] = d["corner_lon"] + d["post_lon"] * np.arange(nx)
    d["dates"] = [datetime.strptime(str(x), "%Y%m%d") for x in d["imdates"]]
    d["t"] = np.array([(x - d["dates"][0]).days / 365.25 for x in d["dates"]])
    ok = (d["mask"] == 1) & np.isfinite(d["vel"])
    d["vel"] = np.where(ok, d["vel"], np.nan)
    d["cum"] = np.where(ok[None], d["cum"], np.nan)
    d["frame"] = frame
    return d


def reference(d):
    """Shift velocity and time series so the median of the foothill reference pixels is zero."""
    sel = np.isfinite(d["vel"]) & (d["hgt"] >= REF_HGT[0]) & (d["hgt"] <= REF_HGT[1])
    d["ref_n"] = int(sel.sum())
    d["ref_vel_shift"] = float(np.nanmedian(d["vel"][sel]))
    d["vel"] = d["vel"] - d["ref_vel_shift"]
    d["cum"] = d["cum"] - np.nanmedian(d["cum"][:, sel], axis=1)[:, None, None]
    d["ref_mask"] = sel
    return d


def fit_velocity(d, t0, t1):
    """Least-squares linear rate (mm/yr) of the time series between two datetimes, per pixel."""
    use = np.array([(t0 <= x <= t1) for x in d["dates"]])
    t = d["t"][use]
    y = d["cum"][use].reshape(use.sum(), -1)
    good = np.isfinite(y).all(axis=0)
    A = np.vstack([t, np.ones_like(t)]).T
    v = np.full(y.shape[1], np.nan, np.float32)
    v[good] = np.linalg.lstsq(A, y[:, good], rcond=None)[0][0]
    return v.reshape(d["vel"].shape), int(use.sum())


def sample(d, field, lat, lon):
    """Nearest-pixel value of a 2-D field at lat/lon (nan if outside)."""
    i = np.rint((lat - d["corner_lat"]) / d["post_lat"]).astype(int)
    j = np.rint((lon - d["corner_lon"]) / d["post_lon"]).astype(int)
    ny, nx = field.shape
    inside = (i >= 0) & (i < ny) & (j >= 0) & (j < nx)
    out = np.full(np.shape(lat), np.nan, np.float32)
    out[inside] = field[i[inside], j[inside]]
    return out


def regrid_to(src, dst, field):
    """Put a field of frame src on the pixel grid of frame dst (nearest pixel)."""
    lat2, lon2 = np.meshgrid(dst["lat"], dst["lon"], indexing="ij")
    return sample(src, field, lat2.ravel(), lon2.ravel()).reshape(lat2.shape)


def decompose(los_a, los_d, a, d_on_a):
    """Vertical and east velocity from ascending and descending LOS, north motion assumed zero.

    LiCSAR E, N, U are the ground-to-satellite unit vector, so LOS = E*ve + N*vn + U*vu.
    """
    ea, ua = a["E.geo"], a["U.geo"]
    ed, ud = d_on_a["E"], d_on_a["U"]
    det = ea * ud - ed * ua
    vu = (ea * los_d - ed * los_a) / det
    ve = (ud * los_a - ua * los_d) / det
    return vu, ve


def disk_median(d, field, lat, lon, radius_m):
    """Median of a field within radius_m of a point, with the count of valid pixels used."""
    y = (d["lat"][:, None] - lat) * 111320.0
    x = (d["lon"][None, :] - lon) * 111320.0 * np.cos(np.radians(lat))
    inside = (x ** 2 + y ** 2 <= radius_m ** 2) & np.isfinite(field)
    return (float(np.median(field[inside])) if inside.any() else np.nan), int(inside.sum())


def pixel_area_m2(d):
    return abs(d["post_lat"] * 111320.0) * abs(d["post_lon"] * 111320.0 * np.cos(np.radians(d["lat"].mean())))


if __name__ == "__main__":
    # self-check of the decomposition on a synthetic pixel
    a = {"E.geo": np.array([-0.61]), "U.geo": np.array([0.78])}
    dd = {"E": np.array([0.60]), "U": np.array([0.79])}
    vu_true, ve_true = -100.0, 5.0
    la = a["E.geo"] * ve_true + a["U.geo"] * vu_true
    ld = dd["E"] * ve_true + dd["U"] * vu_true
    vu, ve = decompose(la, ld, a, dd)
    assert np.allclose([vu[0], ve[0]], [vu_true, ve_true]), (vu, ve)
    print("decompose self-check ok")

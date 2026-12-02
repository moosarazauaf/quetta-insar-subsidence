"""Download Quetta-sized clips of COMET LiCSAR unwrapped interferograms.

Reads only the needed part of each public LiCSAR GeoTIFF over HTTP range requests
(GDAL /vsicurl/), so the full 2.5 x 2.5 degree frames are never downloaded.
Network: every interferogram with a public unw.tif (see probe_licsar.py) between
2019-01-01 and 2025-12-31 with a temporal baseline of at most 24 days, plus all
near-annual pairs (330 to 400 days) to limit the fading bias of short pairs.
Before 2019 almost no unwrapped pairs are public for these frames. Output follows the GEOC layout LiCSBAS02 expects.

usage: python get_licsar_clips.py FRAME
"""
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from osgeo import gdal

import common

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("GDAL_HTTP_MAX_RETRY", "5")
gdal.SetConfigOption("GDAL_HTTP_RETRY_DELAY", "3")
gdal.SetConfigOption("CPL_VSIL_SHOW_NETWORK_STATS", "YES")
# 1-row strips: fetch 256 kB per request instead of one request per row
gdal.SetConfigOption("CPL_VSIL_CURL_CHUNK_SIZE", "262144")
gdal.SetConfigOption("GDAL_INGESTED_BYTES_AT_OPEN", "131072")

PUB = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public"
CLIP = [66.80, 30.33, 67.27, 30.07]  # ulx, uly, lrx, lry: valley plus hills for a reference area


def keep(pair):
    a, b = (datetime.strptime(x, "%Y%m%d") for x in pair.split("_"))
    dt = (b - a).days
    return a.year >= 2019 and b.year <= 2025 and (dt <= 24 or 330 <= dt <= 400)


def clip(src, dst):
    if os.path.exists(dst):
        return True
    try:
        gdal.Translate(dst + ".part", "/vsicurl/" + src, projWin=CLIP, format="GTiff",
                       creationOptions=["COMPRESS=DEFLATE"], callback=None)
        os.replace(dst + ".part", dst)
        return True
    except RuntimeError as e:
        print("FAIL", src, e, flush=True)
        return False


def main(frame):
    trk = str(int(frame[:3]))
    geoc = os.path.join(common.ROOT, "data", "licsar", frame, "GEOC")
    os.makedirs(geoc, exist_ok=True)
    avail = os.path.join(common.ROOT, "data", "licsar", f"{frame}_available.txt")
    pairs = [p for p, size in (ln.split() for ln in open(avail)) if int(size) > 0]
    sel = [p for p in pairs if keep(p)]
    print(frame, len(pairs), "public unwrapped pairs,", len(sel), "selected", flush=True)

    meta = f"{PUB}/{trk}/{frame}/metadata/{frame}"
    for s in ["E", "N", "U", "hgt"]:
        clip(f"{meta}.geo.{s}.tif", os.path.join(geoc, f"{frame}.geo.{s}.tif"))
    urllib.request.urlretrieve(f"{PUB}/{trk}/{frame}/metadata/baselines", os.path.join(geoc, "baselines"))

    jobs = []
    for p in sel:
        os.makedirs(os.path.join(geoc, p), exist_ok=True)
        for s in ["unw", "cc"]:
            jobs.append((f"{PUB}/{trk}/{frame}/interferograms/{p}/{p}.geo.{s}.tif",
                         os.path.join(geoc, p, f"{p}.geo.{s}.tif")))
    with ThreadPoolExecutor(6) as ex:
        ok = list(ex.map(lambda j: clip(*j), jobs))
    print(frame, sum(ok), "of", len(jobs), "files clipped", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])

"""List which LiCSAR interferograms of a frame have a public unw.tif (HEAD request each).

Writes data/licsar/<frame>_available.txt with pair and unw size in bytes.
usage: python probe_licsar.py FRAME
"""
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import common

PUB = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public"
LST = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products"


def head(url):
    req = urllib.request.Request(url, method="HEAD")
    for _ in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return int(r.headers.get("Content-Length", 0))
        except urllib.error.HTTPError:
            return -1  # listed but not public
        except OSError:
            continue  # timeouts: retry
    return -2  # never answered


frame = sys.argv[1]
trk = str(int(frame[:3]))
html = urllib.request.urlopen(f"{LST}/{trk}/{frame}/interferograms/", timeout=300).read().decode()
pairs = sorted(set(re.findall(r'href="(\d{8}_\d{8})"', html)))
urls = [f"{PUB}/{trk}/{frame}/interferograms/{p}/{p}.geo.unw.tif" for p in pairs]
with ThreadPoolExecutor(4) as ex:
    sizes = list(ex.map(head, urls))
out = os.path.join(common.ROOT, "data", "licsar", f"{frame}_available.txt")
with open(out, "w") as fh:
    for p, s in zip(pairs, sizes):
        fh.write(f"{p} {s}\n")
print(frame, len(pairs), "listed,", sum(s > 0 for s in sizes), "with public unw")

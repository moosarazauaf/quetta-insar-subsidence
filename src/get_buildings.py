"""Download Google Open Buildings v3 centroids (confidence >= 0.7) for the Quetta box.

Fetched tile by tile (resumable, retried), then merged into
data/buildings/open_buildings_v3_centroids.csv (lon, lat, area_in_meters, confidence).
"""
import os
import time
import urllib.request

import common

ee = common.init()
OUT = os.path.join(common.ROOT, "data", "buildings")
TILES = os.path.join(OUT, "tiles")
os.makedirs(TILES, exist_ok=True)
fc_all = ee.FeatureCollection("GOOGLE/Research/open-buildings/v3/polygons").filter(
    ee.Filter.gte("confidence", 0.7))
x0, y0, x1, y1 = common.BOX
n = 16
dx, dy = (x1 - x0) / n, (y1 - y0) / n
for i in range(n):
    for j in range(n):
        path = os.path.join(TILES, f"t{i:02d}_{j:02d}.csv")
        if os.path.exists(path):
            continue
        g = ee.Geometry.Rectangle([x0 + i * dx, y0 + j * dy, x0 + (i + 1) * dx, y0 + (j + 1) * dy])
        # a building belongs to the tile its centroid falls in, so tiles do not double count
        fc = fc_all.filterBounds(g).map(lambda f: f.setGeometry(f.geometry().centroid(1)))
        fc = fc.filterBounds(g).map(lambda f: f.set(
            "lon", f.geometry().coordinates().get(0), "lat", f.geometry().coordinates().get(1)))
        for attempt in range(5):
            try:
                url = fc.getDownloadURL("CSV", ["lon", "lat", "area_in_meters", "confidence"])
                body = urllib.request.urlopen(url, timeout=600).read().decode()
                break
            except Exception as e:  # EE returns transient 500s under load
                print("retry", i, j, e, flush=True)
                time.sleep(10 * (attempt + 1))
        else:
            raise SystemExit(f"tile {i},{j} failed")
        with open(path + ".part", "w") as fh:
            fh.write(body)
        os.replace(path + ".part", path)

total = 0
with open(os.path.join(OUT, "open_buildings_v3_centroids.csv"), "w") as out:
    out.write("lon,lat,area_in_meters,confidence\n")
    for name in sorted(os.listdir(TILES)):
        rows = open(os.path.join(TILES, name)).read().splitlines()
        assert rows[0].split(",") == ["lon", "lat", "area_in_meters", "confidence"], rows[0]
        for r in rows[1:]:
            out.write(r + "\n")
        total += len(rows) - 1
print(total, "buildings")

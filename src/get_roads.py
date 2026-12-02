"""Download main OpenStreetMap roads (trunk to tertiary, with links) crossing the Quetta box.

Writes data/osm/roads_main.json (Overpass JSON with full way geometry). OSM changes daily, so a
new download will differ slightly from the one behind outputs/ (Overpass snapshot of 2026-11-27).
usage: python get_roads.py
"""
import os
import urllib.parse
import urllib.request

import common

x0, y0, x1, y1 = common.BOX
q = f'[out:json][timeout:120];way["highway"~"^(trunk|primary|secondary|tertiary)(_link)?$"]({y0},{x0},{y1},{x1});out geom;'
out = os.path.join(common.ROOT, "data", "osm")
os.makedirs(out, exist_ok=True)
req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(),
                             headers={"User-Agent": "quetta-insar-subsidence research script"})
with urllib.request.urlopen(req, timeout=180) as r, open(os.path.join(out, "roads_main.json"), "wb") as f:
    f.write(r.read())
print("written", os.path.join(out, "roads_main.json"))

"""Fit the clipping to the RSK illustration. Inputs are manual readings, not subpixel measurements."""
from pathlib import Path
import csv
import math
import sys

with Path(__file__).with_name("landmarks.csv").open() as f:
    points = list(csv.DictReader(f))

def get(p, image):
    return tuple(float(p[image + "_" + c]) for c in "xy")

fit = [p for p in points if p["use"] == "fit"]
(x0,y0), (x1,y1), (x2,y2) = [get(p, "press") for p in fit]
det = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)

def project(x, y):
    u = ((x-x0)*(y2-y0) - (x2-x0)*(y-y0)) / det
    v = ((x1-x0)*(y-y0) - (x-x0)*(y1-y0)) / det
    return tuple((1-u-v)*a + u*b + v*c for a,b,c in zip(*(get(p,"rsk") for p in fit)))

c = project(0,0)
matrix = [x-y for v in (project(1,0), project(0,1)) for x,y in zip(v, c)] + list(c)
print("SVG matrix:", *[round(v,9) for v in matrix], file=sys.stderr)
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["point","projected_x","projected_y","distance_rsk_px"])
for p in points:
    if p["use"] == "check":
        z = project(*get(p,"press"))
        out.writerow([p["point"],*(round(v,1) for v in (*z, math.dist(z,get(p,"rsk"))))])

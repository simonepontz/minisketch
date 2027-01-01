#!/usr/bin/env python3
"""Recolour a photo of an unpainted miniature from traced zones and a paint plan.

  python3 recolour.py grid  photo.jpg grid.png X Y WIDTH HEIGHT   enlarge a part, with coordinates
  python3 recolour.py zones photo.jpg plan.json zones.png         show the traced zones in flat colours
  python3 recolour.py paint photo.jpg plan.json out.png           paint the photo and check the contrast

Needs: pip install numpy scipy opencv-python-headless

plan.json (coordinates are pixels in the original photo; later zones cover earlier ones):
{"zones": [
  {"name": "frame", "kind": "metal", "polygons": [[[10,10],[90,10],[90,200]]],
   "shades": "steel", "shares": [24,28,28,13,7]},
  {"name": "cloak", "kind": "matt", "height": 0.2, "polygons": [[[20,40],[80,40],[70,150]]],
   "shades": ["Khorne Red+Abaddon Black", "Mephiston Red", "Evil Sunz Scarlet", "Wild Rider Red", "Fire Dragon Bright"],
   "shares": [20,23,25,20,12]},
  {"name": "trim", "kind": "metal", "lines": [{"width": 4, "points": [[20,40],[80,40]]}],
   "shades": "brass", "shares": [18,26,32,16,8]},
  {"name": "lens", "kind": "glow", "polygons": [[[40,20],[48,20],[48,28]]],
   "shades": ["Screamer Pink", "Emperor's Children", "White Scar"], "glow": "#FF10A0", "radius": 30}
]}
Shades run from darkest to lightest: paint names from paints.json, '#RRGGBB', or a mix such as
'Kantor Blue*2+Abaddon Black' (two parts to one). Metal presets: steel, brass, gold.
"height" is how much shading follows height instead of the photo's own light: 0.55 (default) for
smooth armour and hulls, about 0.2 for cloth, skin, hide and hair, where the folds must show.
"glow" is the colour of the light and "radius" how far it reaches, in photo pixels.
"""
import difflib
import json
import os
import sys

import cv2
import numpy as np
from scipy.ndimage import label, median_filter
from scipy.stats import rankdata

HERE = os.path.dirname(os.path.abspath(__file__))
PAINTS = json.load(open(os.path.join(HERE, "paints.json"), encoding="utf-8"))  # name: "#RRGGBB"
# Set by eye: swatches of metallic paint don't show what the paint looks like on a model.
METALS = {
    "steel": ["#18181A", "#3A3A3D", "#606265", "#969696", "#DADDDF"],
    "brass": ["#1E150B", "#4A3820", "#8A7040", "#BBA26B", "#E0D0A6"],
    "gold": ["#1E140A", "#57401F", "#9A7238", "#C49A58", "#EAD3A0"],
}
SS = 4  # outlines are drawn at this multiple, for smooth edges


def die(text):
    sys.exit("recolour.py: " + text)


def paint_lab(name):
    name = name.strip()
    if name.startswith("#"):
        code = name
    elif name in PAINTS:
        code = PAINTS[name]
    else:
        near = difflib.get_close_matches(name, PAINTS, 3)
        die(f"unknown paint '{name}'." + (f" Did you mean: {', '.join(near)}?" if near else ""))
    try:
        rgb = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    except ValueError:
        die(f"'{name}' is not a #RRGGBB colour")
    return cv2.cvtColor(np.float32([[rgb]]), cv2.COLOR_RGB2Lab)[0, 0]


def mix(recipe):
    total, parts = 0, 0
    for item in recipe.split("+"):
        name, _, n = item.partition("*")
        n = float(n or 1)
        total, parts = total + paint_lab(name) * n, parts + n
    return total / parts


def load(photo):
    im = cv2.imread(photo)
    if im is None:
        die(f"can't read {photo}")
    k = max(1, int(np.ceil(1500 / max(im.shape[:2]))))  # small photos are enlarged first
    if k > 1:
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    return im.astype(np.float32) / 255, k


def masks(plan, shape, k):
    h, w = shape
    canvas = np.zeros((h * SS, w * SS), np.uint8)
    zones = plan["zones"]
    if len(zones) > 255:
        die("255 zones at most")
    for i, z in enumerate(zones, 1):
        if not z.get("polygons") and not z.get("lines"):
            die(f"zone '{z['name']}' has no polygons and no lines")
        to = lambda p: np.round(np.array(p, float) * k * SS).astype(np.int32)
        for p in z.get("polygons", []):
            cv2.fillPoly(canvas, [to(p)], i)
        for ln in z.get("lines", []):
            cv2.polylines(canvas, [to(ln["points"])], False, i, max(1, round(ln["width"] * k * SS)))
    out = []
    for i in range(1, len(zones) + 1):
        m = cv2.resize((canvas == i).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
        out.append(cv2.GaussianBlur(m, (0, 0), 0.6))
    return out


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), max(s, 0.3))


def rank_matt(w, L, u, hw):
    """0 to 1 inside every separate panel: lighter near the top (weight hw) and where the photo is light."""
    m = w > 0.45
    q = np.full(m.shape, 0.5, np.float32)
    lb, n = label(m)
    soft, r = blur(L, 2 * u), max(1, round(2 * u))
    for c in range(1, n + 1):
        p = lb == c
        if p.sum() < 40:
            continue
        ys = np.nonzero(p)[0]
        height = (ys - np.percentile(ys, 1)) / max(np.ptp(ys), 1)
        top, low = p & ~np.roll(p, r, 0), p & ~np.roll(p, -r, 0)
        score = hw * (1 - height) + (1 - hw) * rankdata(soft[p]) / p.sum() + 0.28 * top[p] - 0.22 * low[p]
        q[p] = rankdata(score) / p.sum()
    edge = cv2.dilate(q * m, np.ones((3, 3)))
    return np.where(m, q, np.where(edge > 0, edge, 0.5)).astype(np.float32)


def rank_metal(w, L, u):
    """0 to 1 over the whole zone, with small reflections weighted up."""
    m = w > 0.3
    local = blur(L * w, 14 * u) / np.maximum(blur(w, 14 * u), 1e-3)
    v = blur(L, 0.7 * u)
    v = 0.55 * v + 0.9 * (v - local)
    q = np.full(m.shape, 0.5, np.float32)
    q[m] = rankdata(v[m]) / max(m.sum(), 1)
    return q


def ramp(z):
    s = z["shades"]
    if isinstance(s, str):
        if s not in METALS:
            die(f"zone '{z['name']}': unknown preset '{s}'")
        s = METALS[s]
    share = z.get("shares") or [100 / len(s)] * len(s)
    if len(share) != len(s):
        die(f"zone '{z['name']}': {len(s)} shades but {len(share)} shares")
    return np.array([mix(r) for r in s]), np.array(share, float) / sum(share)


def shade(R, share, q, hard):
    edge = np.concatenate([[0], np.cumsum(share)])
    mid, i = (edge[1:] + edge[:-1]) / 2, np.arange(len(R))
    if hard:  # metal: flat cores, short joins
        half = share * 0.32
        pos = np.interp(q, np.stack([mid - half, mid + half], 1).ravel(), np.repeat(i, 2))
    else:
        pos = np.interp(q, mid, i)
    return np.stack([np.interp(pos, i, R[:, c]) for c in range(3)], -1)


def do_paint(photo, plan, out):
    im, k = load(photo)
    u = max(im.shape[:2]) / 1620  # blur sizes follow the picture size
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2Lab)
    med = median_filter(lab[..., 0], 9)
    L = np.minimum(lab[..., 0], med + 14)  # removes dust and white specks
    fine = L - blur(L, 3 * u)
    zones, ws = plan["zones"], masks(plan, im.shape[:2], k)
    acc, tot = np.zeros_like(lab), np.zeros(L.shape, np.float32)
    near = np.zeros(L.shape, bool)
    for z, w in zip(zones, ws):
        if z.get("kind") == "glow":
            r = int(z.get("radius", 30) * k)
            near |= cv2.dilate((w > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)) > 0
    for z, w in zip(zones, ws):
        if (w > 0.5).sum() == 0:
            die(f"zone '{z['name']}' is empty: a later zone covers it, or it is outside the photo")
        kind = z.get("kind", "matt")
        if kind not in ("matt", "metal", "glow"):
            die(f"zone '{z['name']}': kind must be matt, metal or glow")
        R, share = ramp(z)
        q = rank_metal(w, L, u) if kind == "metal" else rank_matt(w, L, u, float(z.get("height", 0.55)))
        if kind == "metal" and len(share) > 3:
            q = np.where(near, np.minimum(q, share[:3].sum()), q)  # dark metal beside a glow
        o = shade(R, share, q, kind == "metal")
        o[..., 0] = np.clip(o[..., 0] + fine * 0.45, 1, 99)
        if kind == "matt":
            o *= np.clip(0.72 + L / 90, 0.72, 1)[..., None]  # deep recesses stay dark
        acc += (o * w[..., None]).astype(np.float32)
        tot += w
    t = np.clip(tot, 0, 1)[..., None]
    col = cv2.cvtColor((acc / np.maximum(tot, 1e-3)[..., None]).astype(np.float32), cv2.COLOR_Lab2BGR)
    res = im * (1 - t) + np.clip(col, 0, 1) * t
    for z, w in zip(zones, ws):
        if z.get("kind") == "glow":
            r, c = z.get("radius", 30) * k, z.get("glow", "#FFFFFF")
            bgr = np.array([int(c[i:i + 2], 16) / 255 for i in (5, 3, 1)])
            surf = np.clip(0.3 + (L - 20) / 55, 0.15, 1.15)
            spread = blur(w, r * 0.13) * 0.5 + (blur(w, r * 0.45) * 2 + blur(w, r * 0.9) * 3) * surf * (1 - 0.8 * w)
            res = 1 - (1 - res) * (1 - np.clip((spread * t[..., 0])[..., None] * bgr, 0, 0.92))
    o8 = (np.clip(res, 0, 1) * 255).round().astype(np.uint8)
    if not cv2.imwrite(out, o8):
        die(f"can't write {out}")
    report(zones, ws, cv2.cvtColor(o8.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)[..., 0], u)


def report(zones, ws, L, u):
    area = sum(w.sum() for w in ws)
    med = [float(np.median(L[w > 0.5])) for w in ws]
    print("zone | share of the model | median lightness")
    for z, w, m in zip(zones, ws, med):
        print(f"{z['name']} | {100 * w.sum() / area:.0f}% | {m:.0f}")
    print("touching zones less than 15 apart:")
    kernel, found = np.ones((2 * max(2, round(3 * u)) + 1,) * 2, np.uint8), False
    grown = [cv2.dilate((w > 0.5).astype(np.uint8), kernel) for w in ws]
    for i in range(len(ws)):
        for j in range(i + 1, len(ws)):
            if (grown[i] & grown[j]).sum() > 30 and abs(med[i] - med[j]) < 15:
                found = True
                print(f"  {zones[i]['name']} and {zones[j]['name']}: {abs(med[i] - med[j]):.0f}")
    if not found:
        print("  none")


def do_zones(photo, plan, out):
    im, k = load(photo)
    for i, (z, w) in enumerate(zip(plan["zones"], masks(plan, im.shape[:2], k))):
        c = cv2.cvtColor(np.uint8([[[i * 67 % 180, 230, 255]]]), cv2.COLOR_HSV2BGR)[0, 0] / 255.0
        im = im * (1 - 0.55 * w[..., None]) + c * 0.55 * w[..., None]
        print(f"{z['name']}: #{round(c[2] * 255):02X}{round(c[1] * 255):02X}{round(c[0] * 255):02X}")
    cv2.imwrite(out, (im * 255).round().astype(np.uint8))


def do_grid(photo, out, x, y, w, h):
    im = cv2.imread(photo)
    if im is None:
        die(f"can't read {photo}")
    part = im[y:y + h, x:x + w]
    if part.size == 0:
        die("that part is outside the photo")
    h, w = part.shape[:2]
    s = max(1, round(1400 / max(w, h)))
    o = cv2.convertScaleAbs(cv2.resize(part, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC), alpha=1.3)
    step = next(v for v in (5, 10, 20, 50, 100, 200, 500, 1000) if v * s >= 60)
    for v in range((x // step + 1) * step, x + w, step):
        cv2.line(o, ((v - x) * s, 0), ((v - x) * s, h * s), (0, 255, 255), 1)
        cv2.putText(o, str(v), ((v - x) * s + 2, 12), 0, 0.4, (0, 0, 255), 1)
    for v in range((y // step + 1) * step, y + h, step):
        cv2.line(o, (0, (v - y) * s), (w * s, (v - y) * s), (0, 255, 255), 1)
        cv2.putText(o, str(v), (2, (v - y) * s - 2), 0, 0.4, (0, 0, 255), 1)
    cv2.imwrite(out, o)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 7 and a[0] == "grid":
        do_grid(a[1], a[2], *map(int, a[3:]))
    elif len(a) == 4 and a[0] in ("zones", "paint"):
        with open(a[2], encoding="utf-8") as f:
            (do_zones if a[0] == "zones" else do_paint)(a[1], json.load(f), a[3])
    else:
        print(__doc__)
        sys.exit(0 if a in ([], ["-h"], ["--help"]) else 2)

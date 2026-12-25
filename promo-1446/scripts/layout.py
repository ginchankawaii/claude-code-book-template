"""Shared layout of the fictional port town (pure numpy, no bpy).

Units: metres. +Y is inland (north), -Y is the sea. Z is up, calm sea level = 0.
Used by build_scene.py (geometry), sim_water.py (bed for the shallow-water
solver) and anim.py (per-frame animation).
"""
import math
import random
import numpy as np

FPS = 24
# shot table: name -> (first frame, last frame) inclusive
SHOTS = {
    1: (0, 95),      # 0-4s   quiet port, wide
    2: (96, 239),    # 4-10s  street level, shaking
    3: (240, 335),   # 10-14s dim room, radio
    4: (336, 431),   # 14-18s people climbing to high ground
    5: (432, 527),   # 18-22s sea seen from high ground
    6: (528, 647),   # 22-27s water over the seawall
    7: (648, 719),   # 27-30s black, text only (not rendered)
}
BLACKOUT2 = (166, 177)   # frames of cut 2 replaced by black (time ellipsis)
DISSOLVE5 = 480          # cut 5: frames < this = earlier moment, >= later moment


def shot_of(frame):
    for k, (a, b) in SHOTS.items():
        if a <= frame <= b:
            return k
    return 7


# ---- town constants -------------------------------------------------------
TOWN_X = 140.0        # half width of the low town
TOWN_Y1 = 96.0        # inland end of the low town (foot of the stairs)
BAY_X = 165.0         # half width of the bay at the quay
QUAY_Z = 1.6          # apron / quay top
WALL_Y0, WALL_Y1 = 15.0, 16.2
WALL_TOP = 5.2        # seawall crest
SEABED = -6.0
STAIR_Y0, STAIR_Y1 = 96.0, 154.0
PLAT_Z = 36.5
PLAT_Y0, PLAT_Y1 = 154.0, 166.0
PLAT_X = 10.0
MAIN_HW = 3.5         # main road half width

INTERIOR_ORIGIN = (2000.0, 0.0, 0.0)


def town_ground(y):
    return 1.8 + 0.016 * (np.maximum(y, 16.0) - 16.0)


STAIR_Z0 = float(town_ground(np.float64(STAIR_Y0)))


def stair_z(y):
    t = (np.clip(y, STAIR_Y0, STAIR_Y1) - STAIR_Y0) / (STAIR_Y1 - STAIR_Y0)
    return STAIR_Z0 + t * (PLAT_Z - STAIR_Z0)


def _smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _noise(x, y):
    # cheap deterministic value noise from sines (no dependencies)
    n = (np.sin(x * 0.021 + 1.3) * np.cos(y * 0.017 - 0.4)
         + 0.5 * np.sin(x * 0.047 - y * 0.039 + 2.1)
         + 0.25 * np.sin(x * 0.11 + y * 0.093 + 0.7)
         + 0.12 * np.sin(x * 0.23 - y * 0.19))
    return n / 1.87


def terrain(x, y):
    """Ground height (without seawall, buildings or quay wall)."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    ax = np.abs(x)
    # basin = town rectangle + bay (bay widens offshore)
    d_town = np.hypot(np.maximum(ax - TOWN_X, 0), np.maximum(np.maximum(y - TOWN_Y1, 0), -np.minimum(y, 0)))
    bay_hw = BAY_X + np.maximum(0.0, -y - 150.0) * 1.3
    d_bay = np.where(y <= 15.0, np.maximum(ax - bay_hw, 0),
                     np.hypot(np.maximum(ax - bay_hw, 0), y - 15.0))
    d = np.minimum(d_town, d_bay)
    hill = 75.0 * _smooth(d / 130.0) + 22.0 * _smooth((d - 110.0) / 260.0)
    hill = hill + _noise(x, y) * 7.0 * np.clip(d / 50.0, 0, 1)
    # headlands sink into the sea far offshore
    hill = hill * _smooth((y + 520.0) / 160.0) - 8.0 * (1 - _smooth((y + 520.0) / 160.0))
    inside = d <= 0
    base = np.where(y < 0.0, SEABED, np.where(y < 15.0, QUAY_Z, town_ground(y)))
    edge = np.where(y < 15.0, QUAY_Z, town_ground(y))
    z = np.where(inside, base, edge + hill)
    # carve the stairs and the lookout platform into the slope
    sx = np.abs(x)
    w_st = _smooth(1 - (sx - 3.0) / 9.0) * ((y > STAIR_Y0 - 1) & (y < PLAT_Y0 + 1))
    z = z * (1 - w_st) + (stair_z(y) - 0.25) * w_st
    dpx = np.maximum(sx - PLAT_X, 0)
    dpy = np.maximum(np.maximum(PLAT_Y0 - y, 0), np.maximum(y - PLAT_Y1, 0))
    w_pl = _smooth(1 - np.hypot(dpx, dpy) / 8.0)
    z = z * (1 - w_pl) + (PLAT_Z - 0.2) * w_pl
    return z


# ---- roads ----------------------------------------------------------------
# (x0, x1, y0, y1) rectangles of asphalt in the low town
ROADS = [
    (-MAIN_HW, MAIN_HW, 16.4, STAIR_Y0 + 1.0),   # main road towards the stairs
    (-TOWN_X + 2, TOWN_X - 2, 17.0, 24.0),       # coastal road behind the seawall
    (-TOWN_X + 2, TOWN_X - 2, 56.0, 61.0),       # cross street
    (-50.0, -46.0, 24.0, 92.0),
    (46.0, 50.0, 24.0, 92.0),
    (-98.0, -94.0, 24.0, 92.0),
    (94.0, 98.0, 24.0, 92.0),
]


def _on_road(x0, x1, y0, y1, margin=1.2):
    for rx0, rx1, ry0, ry1 in ROADS:
        if x0 < rx1 + margin and x1 > rx0 - margin and y0 < ry1 + margin and y1 > ry0 - margin:
            return True
    return False


WALL_COLORS = [
    (0.95, 0.93, 0.86), (0.90, 0.88, 0.82), (0.85, 0.83, 0.80), (0.98, 0.97, 0.94),
    (0.82, 0.76, 0.66), (0.70, 0.66, 0.60), (0.90, 0.87, 0.76), (0.78, 0.82, 0.82),
    (0.46, 0.38, 0.30), (0.92, 0.90, 0.90), (0.36, 0.33, 0.30), (0.88, 0.84, 0.74),
]
ROOF_COLORS = [
    (0.30, 0.31, 0.33), (0.22, 0.23, 0.26), (0.38, 0.36, 0.35), (0.25, 0.28, 0.33),
    (0.42, 0.30, 0.26), (0.20, 0.21, 0.22),
]


def houses():
    """Deterministic list of houses: dict(cx, cy, w, d, floors, wall, roof, seed)."""
    rng = random.Random(1446)
    out = []
    lot_x = 10.4
    for y in (25.4, 36.9, 62.0, 73.4, 84.8):
        for side in (-1, 1):
            k = 0
            while 5.6 + (k + 1) * lot_x <= TOWN_X - 3:
                w = rng.uniform(6.4, 8.8)
                d = rng.uniform(6.0, 7.8)
                cx = side * (5.6 + k * lot_x + lot_x / 2 + rng.uniform(-0.5, 0.5))
                cy = y + 5.4 + rng.uniform(-0.5, 0.5)
                floors = 2 if rng.random() < 0.7 else 1
                keep = rng.random() < 0.93 or k == 0
                hx0, hx1, hy0, hy1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
                if keep and not _on_road(hx0, hx1, hy0, hy1, margin=1.6):
                    out.append(dict(cx=cx, cy=cy, w=w, d=d, floors=floors,
                                    wall=rng.choice(WALL_COLORS), roof=rng.choice(ROOF_COLORS),
                                    seed=rng.randrange(10 ** 6)))
                k += 1
    return out


# sheds on the harbour apron (x0, x1, y0, y1, height)
SHEDS = [(-78.0, -40.0, 4.0, 12.5, 5.0), (30.0, 58.0, 5.0, 12.5, 4.2), (88.0, 104.0, 6.0, 12.0, 3.4)]
# breakwater in the bay (x0, x1, y0, y1, top z)
BREAKWATERS = [(-150.0, 55.0, -118.0, -112.0, 2.4), (95.0, 140.0, -70.0, -64.0, 2.4)]
# boats moored along the quay: (x, y, heading deg, length)
BOATS = [(-120, -4.2, 90, 9), (-104, -4.0, 90, 7.5), (-88, -4.3, 90, 10), (-22, -4.1, 90, 8),
         (-6, -4.0, 90, 7), (10, -4.4, 90, 11), (66, -4.2, 90, 8.5), (118, -4.0, 90, 9.5),
         (-60, -30, 60, 8), (40, -42, 110, 9)]

# utility poles along the main road (x, y)
MAIN_POLES = [(4.5, 26.5), (4.5, 50.5), (4.5, 63.5), (4.5, 93.0)]
POLE_H = 9.0


def bed_for_sim(xs, ys):
    """Bed elevation for the shallow-water solver on a grid (ys rows, xs cols)."""
    X, Y = np.meshgrid(xs, ys)
    z = terrain(X, Y)
    z = np.where(Y < 0.0, -3.0, z)                      # shallow harbour basin is enough
    wall = (Y >= WALL_Y0) & (Y <= WALL_Y1)
    z = np.where(wall, WALL_TOP, z)
    solid = np.zeros_like(z, dtype=bool)
    for h in houses():
        m = (np.abs(X - h['cx']) <= h['w'] / 2) & (np.abs(Y - h['cy']) <= h['d'] / 2)
        solid |= m
    for x0, x1, y0, y1, hh in SHEDS:
        solid |= (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    z = np.where(solid, z + 9.0, z)
    return z, solid


def smooth_noise(t, seed):
    """Smooth pseudo-random signal in [-1, 1] for hand-held camera motion."""
    s = seed * 12.9898
    return (math.sin(t * 1.7 + s) * 0.5 + math.sin(t * 3.1 + s * 1.3) * 0.3
            + math.sin(t * 5.3 + s * 2.1) * 0.2)

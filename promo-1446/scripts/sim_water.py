"""Shallow-water computation for cut 6 (water over the seawall into the road).

Only the area seen by the camera is computed: a 144 m x 108 m patch on a
0.45 m grid. Scheme: local-inertial form of the shallow-water equations
(Bates et al. 2010 style) with wet/dry treatment and an outflow limiter.
The harbour side is a boundary whose level rises at the rate read from the
Ayukawa tide record (see reference.md, section 1-2); everything landward is
solved.

  python3 scripts/sim_water.py            # prints the front position over time
  python3 scripts/sim_water.py --t0 16    # writes data/flood.npz for 120 frames from t0
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import layout as L  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--t0', type=float, default=None)
ap.add_argument('--tend', type=float, default=45.0)
ap.add_argument('--rate', type=float, default=0.025, help='rise of the harbour level, m/s (1.5 m/min)')
a = ap.parse_args()

DX = 0.45
xs = np.arange(-72.0, 72.01, DX)
ys = np.arange(-12.0, 96.01, DX)
z, solid = L.bed_for_sim(xs, ys)
NY, NX = z.shape
X, Y = np.meshgrid(xs, ys)
G = 9.81
N_MAN = np.where(Y < 15.0, 0.02, 0.03)          # Manning roughness: concrete apron / streets
SEA = Y <= 3.0                                  # boundary cells held at the harbour level


def level(t):
    return L.WALL_TOP - 0.05 + a.rate * t + 0.07 * np.sin(2 * np.pi * t / 6.0) + 0.04 * np.sin(2 * np.pi * t / 2.3)


T_START = -12.0
h = np.maximum(level(T_START) - z, 0.0) * (Y < L.WALL_Y0)
h[solid] = 0.0
qx = np.zeros((NY, NX - 1))
qy = np.zeros((NY - 1, NX))
VMAX = 7.5

# debris: small unmanned floating items that start on the flooded apron
rng = np.random.default_rng(6)
ND = 40
deb = np.stack([rng.uniform(-45, 45, ND), rng.uniform(4.0, 14.2, ND)], axis=1)
deb_yaw = rng.uniform(0, 6.28, ND)
deb_spin = rng.uniform(-0.6, 0.6, ND)


def step(h, qx, qy, dt, t):
    eta = z + h
    # x faces
    hf = np.maximum(eta[:, :-1], eta[:, 1:]) - np.maximum(z[:, :-1], z[:, 1:])
    hf = np.clip(hf, 0.0, None)
    S = (eta[:, 1:] - eta[:, :-1]) / DX
    n2 = (0.5 * (N_MAN[:, :-1] + N_MAN[:, 1:])) ** 2
    wet = hf > 1e-3
    hfs = np.where(wet, hf, 1.0)
    qx = np.where(wet, (qx - G * hfs * dt * S) / (1 + G * dt * n2 * np.abs(qx) / hfs ** (7 / 3)), 0.0)
    qx = np.clip(qx, -VMAX * hf, VMAX * hf)
    # y faces
    hf = np.maximum(eta[:-1, :], eta[1:, :]) - np.maximum(z[:-1, :], z[1:, :])
    hf = np.clip(hf, 0.0, None)
    S = (eta[1:, :] - eta[:-1, :]) / DX
    n2 = (0.5 * (N_MAN[:-1, :] + N_MAN[1:, :])) ** 2
    wet = hf > 1e-3
    hfs = np.where(wet, hf, 1.0)
    qy = np.where(wet, (qy - G * hfs * dt * S) / (1 + G * dt * n2 * np.abs(qy) / hfs ** (7 / 3)), 0.0)
    qy = np.clip(qy, -VMAX * hf, VMAX * hf)
    # outflow limiter: a cell cannot lose more water than it holds
    out = np.zeros_like(h)
    out[:, :-1] += np.maximum(qx, 0)
    out[:, 1:] += np.maximum(-qx, 0)
    out[:-1, :] += np.maximum(qy, 0)
    out[1:, :] += np.maximum(-qy, 0)
    fac = np.minimum(1.0, h * DX / (out * dt + 1e-12))
    qx = np.where(qx > 0, qx * fac[:, :-1], qx * fac[:, 1:])
    qy = np.where(qy > 0, qy * fac[:-1, :], qy * fac[1:, :])
    dh = np.zeros_like(h)
    dh[:, :-1] -= qx
    dh[:, 1:] += qx
    dh[:-1, :] -= qy
    dh[1:, :] += qy
    h = np.maximum(h + dh * dt / DX, 0.0)
    h[solid] = 0.0
    h[SEA] = np.maximum(level(t) - z[SEA], 0.0)
    return h, qx, qy


def cell_velocity(h, qx, qy):
    u = np.zeros_like(h)
    v = np.zeros_like(h)
    u[:, 1:-1] = 0.5 * (qx[:, 1:] + qx[:, :-1])
    v[1:-1, :] = 0.5 * (qy[1:, :] + qy[:-1, :])
    hs = np.maximum(h, 0.03)
    return u / hs, v / hs


def surface(h, qx, qy):
    """Render surface height + foam for the mesh (dry cells tucked below ground)."""
    eta = z + h
    wetc = h > 0.012
    e = np.where(wetc, eta, -1e9)
    nb = e.copy()
    nb[1:, :] = np.maximum(nb[1:, :], e[:-1, :])
    nb[:-1, :] = np.maximum(nb[:-1, :], e[1:, :])
    nb[:, 1:] = np.maximum(nb[:, 1:], e[:, :-1])
    nb[:, :-1] = np.maximum(nb[:, :-1], e[:, 1:])
    dry_z = np.where(solid, np.where(nb > -1e8, nb, z - 12.0), np.minimum(np.where(nb > -1e8, nb, 1e9), z - 0.03))
    zz = np.where(wetc, eta, dry_z)
    u, v = cell_velocity(h, qx, qy)
    sp = np.hypot(u, v)
    gy, gx = np.gradient(np.where(wetc, eta, z), DX)
    steep = np.hypot(gx, gy)
    foam = np.clip((sp - 1.2) / 3.5, 0, 1) * 0.75 + np.clip((steep - 0.25) / 0.8, 0, 1) * 0.8
    foam += np.clip(1 - h / 0.16, 0, 1) * 0.8 * wetc * (Y > L.WALL_Y1)
    foam = np.where((Y > L.WALL_Y0 - 0.3) & (Y < L.WALL_Y1 + 2.2) & wetc, np.maximum(foam, 0.85), foam)
    foam = np.clip(foam, 0, 1) * wetc
    return zz, foam, sp


def front_y(h):
    road = (np.abs(X) < L.MAIN_HW) & (Y > L.WALL_Y1 + 0.5) & (h > 0.03)
    return float(Y[road].max()) if road.any() else float('nan')


out_frames = None
if a.t0 is not None:
    NF = L.SHOTS[6][1] - L.SHOTS[6][0] + 1
    out_frames = dict(z=np.zeros((NF, NY, NX), np.float16), foam=np.zeros((NF, NY, NX), np.uint8),
                      level=np.zeros(NF, np.float32), debris=np.zeros((NF, ND, 4), np.float32))
t = T_START
next_report = 0.0
fi = 0
while t < (a.tend if a.t0 is None else a.t0 + (out_frames['z'].shape[0]) / L.FPS + 0.01):
    hmax = max(float(h.max()), 0.5)
    dt = min(0.45 * DX / np.sqrt(G * hmax), 0.02)
    if out_frames is not None and fi < out_frames['z'].shape[0]:
        tf = a.t0 + fi / L.FPS
        if t + dt >= tf:
            dt = max(tf - t, 1e-4)
    h, qx, qy = step(h, qx, qy, dt, t + dt)
    t += dt
    # advect debris with the local flow
    u, v = cell_velocity(h, qx, qy)
    ix = np.clip(np.round((deb[:, 0] - xs[0]) / DX).astype(int), 0, NX - 1)
    iy = np.clip(np.round((deb[:, 1] - ys[0]) / DX).astype(int), 0, NY - 1)
    mv = h[iy, ix] > 0.12
    deb[:, 0] += np.where(mv, u[iy, ix], 0) * dt * 0.9
    deb[:, 1] += np.where(mv, v[iy, ix], 0) * dt * 0.9
    deb_yaw += deb_spin * dt * mv
    if out_frames is not None and fi < out_frames['z'].shape[0] and abs(t - (a.t0 + fi / L.FPS)) < 1e-3:
        zz, foam, sp = surface(h, qx, qy)
        out_frames['z'][fi] = zz
        out_frames['foam'][fi] = (foam * 255).astype(np.uint8)
        out_frames['level'][fi] = level(t)
        ix = np.clip(np.round((deb[:, 0] - xs[0]) / DX).astype(int), 0, NX - 1)
        iy = np.clip(np.round((deb[:, 1] - ys[0]) / DX).astype(int), 0, NY - 1)
        dz = np.where(h[iy, ix] > 0.05, (z + h)[iy, ix], z[iy, ix] + 0.1)
        out_frames['debris'][fi] = np.stack([deb[:, 0], deb[:, 1], dz, deb_yaw], axis=1)
        fi += 1
    if t >= next_report:
        u, v = cell_velocity(h, qx, qy)
        land = (Y > L.WALL_Y1 + 0.5) & (h > 0.03)
        spd = float(np.hypot(u, v)[land].max()) if land.any() else 0.0
        print(f't={t:6.2f}s level={level(t):.2f} over_wall={max(level(t) - L.WALL_TOP, 0):.2f}m '
              f'front_y={front_y(h):6.1f} max_speed_on_land={spd:.1f}m/s wet_land_cells={int(land.sum())}', flush=True)
        next_report += 2.0

if out_frames is not None:
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    XY = np.stack([X, Y], axis=-1).astype(np.float32)
    # nudge the rows around the seawall so the falling sheet hugs the land-side face
    j0 = int(round((L.WALL_Y0 - ys[0]) / DX))
    for j, yy in ((j0, L.WALL_Y0 + 0.02), (j0 + 1, L.WALL_Y0 + 0.6), (j0 + 2, L.WALL_Y1 + 0.03), (j0 + 3, L.WALL_Y1 + 0.1)):
        XY[j, :, 1] = yy
    np.savez_compressed(os.path.join(ROOT, 'data', 'flood.npz'), xy=XY.reshape(-1, 2), **out_frames)
    print('saved data/flood.npz', out_frames['z'].shape)

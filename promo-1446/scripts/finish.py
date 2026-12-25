"""Turn the rendered frames into the final 720-frame sequence.

For every frame 0..719: pick the rendered image (or black), apply the
ellipsis blackout of cut 2, the dissolve of cut 5 and the cut to black at
27 s, upscale 1280x720 -> 1920x1080, grade (low saturation, vignette, grain)
and draw the captions with a Japanese font.

  python3 scripts/finish.py [--src frames] [--dst seq] [--hold 1] [--jobs 4]
--hold N lets a sparse preview render (every Nth frame) fill the timeline.
"""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import layout as L  # noqa: E402

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 1920, 1080
ap = argparse.ArgumentParser()
ap.add_argument('--src', default=os.path.join(ROOT, 'frames'))
ap.add_argument('--dst', default=os.path.join(ROOT, 'seq'))
ap.add_argument('--hold', type=int, default=1)
ap.add_argument('--jobs', type=int, default=4)
ap.add_argument('--only', default='')
a = ap.parse_args()

yy, xx = np.mgrid[0:H, 0:W]
VIG = 1.0 - 0.33 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.2
VIG = VIG[..., None].astype(np.float32)
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT, size)
    return _fonts[size]


def src_frame(f):
    f = (f // a.hold) * a.hold
    p = os.path.join(a.src, f'f{f:04d}.png')
    if not os.path.exists(p):
        return None
    return np.asarray(Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0


def picture(f):
    """Graded picture for frame f as float RGB in 0..1 (black where nothing is shown)."""
    shot = L.shot_of(f)
    black = np.zeros((H, W, 3), np.float32)
    if shot == 7:
        return black
    gain = 1.0
    b0, b1 = L.BLACKOUT2
    if b0 <= f <= b1:
        return black
    if b0 - 3 <= f < b0:
        gain = (b0 - f) / 4.0
    if b1 < f <= b1 + 3:
        gain = (f - b1) / 4.0
    end6 = L.SHOTS[6][1]
    if f > end6 - 3:
        gain = (end6 + 1 - f) / 4.0
    d = L.DISSOLVE5
    if d - 5 <= f < d + 5:                       # 10-frame dissolve between the two moments
        w = (f - (d - 5) + 0.5) / 10.0
        A = src_frame(min(f, d - 1))
        B = src_frame(max(f, d))
        img = None if A is None or B is None else A * (1 - w) + B * w
    else:
        img = src_frame(f)
    if img is None:
        return black
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    img = lum[..., None] + (img - lum[..., None]) * 0.78           # low saturation
    img = img * np.array([0.985, 1.0, 1.02], np.float32)            # slightly cold
    img = np.clip((img - 0.5) * 1.06 + 0.495, 0, 1) * VIG
    rng = np.random.default_rng(f)
    img = img + rng.normal(0, 0.007, (H, W, 1)).astype(np.float32)   # grain
    return np.clip(img * gain, 0, 1)


def text(draw, xy, s, size, alpha=1.0, anchor='la', stroke=3):
    if alpha <= 0:
        return
    v = int(255 * alpha)
    draw.text(xy, s, font=font(size), fill=(255, 255, 255, v), anchor=anchor,
              stroke_width=stroke, stroke_fill=(0, 0, 0, int(200 * alpha)))


def ramp(f, f0, f1):
    return float(np.clip((f - f0) / max(f1 - f0, 1), 0, 1))


def captions(f):
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    shot = L.shot_of(f)
    # always on screen: this is computer graphics, not real footage
    text(d, (W - 48, 44), 'CGによる再現映像', 34, 0.9, anchor='ra', stroke=3)
    # content note during the first second (held a little longer, then fades)
    a0 = 1.0 - ramp(f, 30, 42)
    if a0 > 0:
        d.rectangle((0, H - 190, W, H - 96), fill=(0, 0, 0, int(150 * a0)))
        text(d, (W // 2, H - 143), '津波の描写があります', 50, a0, anchor='mm')
    if shot == 1:
        text(d, (150, H - 330), '14:46', 190, ramp(f, 30, 44) * (1 - ramp(f, 90, 96)), stroke=4)
    if shot == 3:
        s0 = L.SHOTS[3][0]
        text(d, (150, H - 230), '14:49　大津波警報', 84, ramp(f, s0 + 8, s0 + 18) * (1 - ramp(f, s0 + 88, s0 + 96)), stroke=4)
    if shot == 4:
        s0 = L.SHOTS[4][0]
        text(d, (150, H - 230), '15:14　予想10m以上', 84, ramp(f, s0 + 8, s0 + 18) * (1 - ramp(f, s0 + 88, s0 + 96)), stroke=4)
    if shot == 7:
        s0 = L.SHOTS[7][0]
        a1 = ramp(f, s0 + 3, s0 + 13) * (1 - ramp(f, s0 + 40, s0 + 46))
        text(d, (W // 2, H // 2), '揺れたら、すぐ高台へ。', 96, a1, anchor='mm', stroke=0)
        a2 = ramp(f, s0 + 47, s0 + 56)
        text(d, (W // 2, H // 2), '14:46', 230, a2, anchor='mm', stroke=0)
    return ov


def work(f):
    out = os.path.join(a.dst, f's{f:04d}.png')
    img = Image.fromarray((picture(f) * 255 + 0.5).astype(np.uint8)).convert('RGBA')
    img = Image.alpha_composite(img, captions(f)).convert('RGB')
    img.save(out, compress_level=3)
    return f


if __name__ == '__main__':
    os.makedirs(a.dst, exist_ok=True)
    frames = [int(x) for x in a.only.split(',')] if a.only else list(range(720))
    with Pool(a.jobs) as p:
        for i, f in enumerate(p.imap_unordered(work, frames, chunksize=4)):
            if i % 120 == 0:
                print('finish', i, flush=True)
    print('finish done', len(frames))

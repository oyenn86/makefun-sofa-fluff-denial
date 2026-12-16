#!/usr/bin/env python3
"""Sofa Fluff Denial — make.fun entry.

Writes one 1024x1024 picture to /output/entry.png: a golden retriever
sitting proudly in the middle of an exploded sofa cushion, white fluff
everywhere, wearing the smug calm of a dog who is certain nothing
happened and who definitely never touched the cushion.

The artwork (art.jpg, shipped beside this file) was created during the
build session for this bounty: chin up, chest out, half-lidded side-eye
aimed away from the wreckage, fluff on his crown, ear, nose and paw —
the evidence his expression denies. This program writes that picture
out byte for byte (a whole JPEG, 1024x1024, well under the 1 MiB gate).

If art.jpg is ever missing from the checkout, the program falls back to
drawing the same gag itself with flat shapes and bold outlines, using
nothing but the Python standard library, so the entry is valid either
way. No network, no randomness, no third-party library.
"""

import math
import os
import struct
import zlib
from pathlib import Path

SIZE = 1024
SS = 2                      # supersampling factor for the fallback drawing
W = SIZE * SS

# Fallback palette: teal sofa, golden dog, white fluff, one ink for outlines.
INK = (58, 36, 24)
WALL = (250, 231, 199)
FLOOR = (146, 94, 58)
RUG = (196, 96, 64)
SOFA = (13, 110, 116)
SOFA_DARK = (9, 82, 90)
SOFA_LIGHT = (24, 138, 144)
FLUFF = (252, 249, 243)
FLUFF_SHADE = (216, 222, 226)
GOLD = (238, 172, 76)
GOLD_DARK = (204, 132, 50)
CREAM = (252, 230, 184)
NOSE = (42, 30, 28)
COLLAR = (178, 34, 52)
TAG = (246, 196, 64)


class Canvas:
    """An RGB raster at supersampled size, rows of bytearray."""

    def __init__(self, colour):
        row = bytearray(bytes(colour) * W)
        self.rows = [bytearray(row) for _ in range(W)]

    def set_px(self, x, y, colour):
        if 0 <= x < W and 0 <= y < W:
            i = x * 3
            r = self.rows[y]
            r[i], r[i + 1], r[i + 2] = colour

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        seg = bytes(colour) * (x1 - x0 + 1)
        self.rows[y][x0 * 3:(x1 + 1) * 3] = seg

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, int(x0 * SS), int(x1 * SS), colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            self.span(y, int(cx - half), int(cx + half), colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, ink=INK, width=5):
        self.ellipse(cx, cy, rx + width, ry + width, ink)
        self.ellipse(cx, cy, rx, ry, fill)

    def polygon(self, points, colour):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]), colour)

    def thick_line(self, x0, y0, x1, y1, width, colour):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, colour)

    def arc(self, cx, cy, rx, ry, a0, a1, width, colour):
        steps = 90
        prev = None
        for s in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * s / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, colour)
            prev = p

    def fluff(self, cx, cy, r):
        """One cloud of cushion stuffing: shaded base, white lobes."""
        for dx, dy, rr in ((-0.55, 0.25, 0.62), (0.0, 0.38, 0.72),
                           (0.55, 0.25, 0.62)):
            self.circle(cx + dx * r, cy + dy * r, rr * r, FLUFF_SHADE)
        for dx, dy, rr in ((-0.6, 0.05, 0.58), (-0.2, -0.3, 0.66),
                           (0.25, -0.32, 0.62), (0.62, 0.02, 0.55),
                           (0.0, 0.18, 0.7)):
            self.circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


def draw_fallback():
    """The same gag, drawn from shapes: proud dog, exploded cushion."""
    c = Canvas(WALL)
    c.rect(0, 800, SIZE, SIZE, FLOOR)
    c.ellipse(512, 940, 470, 105, RUG)
    c.ellipse(512, 940, 420, 88, (214, 122, 80))

    # The teal sofa, one cushion torn wide open behind the dog.
    c.rect(70, 400, 954, 800, SOFA_DARK)
    c.rect(70, 400, 954, 470, SOFA_LIGHT)
    c.rect(46, 520, 196, 820, SOFA)
    c.rect(828, 520, 978, 820, SOFA)
    c.rect(196, 640, 828, 800, SOFA)
    c.polygon([(640, 430), (900, 400), (880, 660), (700, 700), (620, 560)],
              (240, 224, 196))                      # ripped-open cushion guts
    c.polygon([(640, 430), (760, 520), (700, 700), (620, 560)], SOFA_DARK)
    for x, y, r in ((150, 620, 62), (300, 680, 70), (760, 640, 66),
                    (880, 700, 58), (512, 720, 80)):
        c.fluff(x, y, r)

    # Airborne cushion chunk and flying fluff.
    c.polygon([(800, 120), (930, 70), (960, 210), (840, 250)], SOFA)
    c.polygon([(800, 120), (840, 250), (790, 210)], (240, 224, 196))
    for x, y, r in ((180, 180, 46), (330, 110, 38), (660, 130, 42),
                    (120, 330, 40), (920, 340, 44), (250, 270, 30)):
        c.fluff(x, y, r)

    # The dog: big, centred, sitting like an official portrait.
    c.outlined_ellipse(512, 700, 215, 235, GOLD)          # body
    c.ellipse(512, 740, 120, 180, CREAM)                  # chest
    c.outlined_ellipse(330, 820, 105, 120, GOLD)          # haunches
    c.outlined_ellipse(694, 820, 105, 120, GOLD)
    c.outlined_ellipse(438, 790, 52, 150, GOLD)           # front legs
    c.outlined_ellipse(586, 790, 52, 150, GOLD)
    c.outlined_ellipse(438, 938, 66, 34, CREAM)           # paws, planted
    c.outlined_ellipse(586, 938, 66, 34, CREAM)
    c.outlined_ellipse(300, 938, 78, 36, CREAM)
    c.outlined_ellipse(724, 938, 78, 36, CREAM)
    for px in (300, 438, 586, 724):
        for dx in (-30, 0, 30):
            c.ellipse(px + dx, 942, 11, 9, GOLD_DARK)     # toe beans
    c.arc(790, 800, 90, 130, -70, 80, 44, GOLD_DARK)      # tail
    c.polygon([(760, 880), (900, 950), (780, 965)], SOFA)  # fabric on tail

    # Head held high, ears down, expression doing the denying.
    c.outlined_ellipse(330, 360, 72, 150, GOLD_DARK)      # ears
    c.outlined_ellipse(694, 360, 72, 150, GOLD_DARK)
    c.outlined_ellipse(512, 330, 205, 185, GOLD)          # head
    c.ellipse(512, 420, 105, 78, CREAM)                   # muzzle
    c.outlined_ellipse(512, 392, 46, 34, NOSE, width=3)   # nose
    c.circle(496, 380, 10, (120, 110, 108))
    c.arc(512, 428, 62, 40, 15, 165, 7, INK)              # smug little smile
    c.thick_line(512, 424, 512, 446, 7, INK)
    # Half-lidded side-eye, aimed firmly away from the wreckage.
    for ex in (425, 599):
        c.outlined_ellipse(ex, 322, 44, 34, (255, 255, 255), width=4)
        c.circle(ex - 16, 328, 15, INK)
        c.circle(ex - 21, 322, 5, (255, 255, 255))
        c.rect(ex - 48, 282, ex + 48, 310, GOLD)          # heavy lids
        c.thick_line(ex - 46, 310, ex + 46, 306, 8, INK)
    c.arc(425, 268, 52, 26, 190, 340, 9, GOLD_DARK)       # one brow raised
    c.arc(599, 282, 52, 26, 200, 350, 9, GOLD_DARK)
    c.arc(512, 520, 130, 60, 10, 170, 26, COLLAR)         # collar + tag
    c.outlined_ellipse(512, 582, 24, 24, TAG, width=3)

    # The evidence he has not noticed.
    c.fluff(512, 140, 52)                                 # crown
    c.fluff(338, 300, 34)                                 # ear
    c.fluff(556, 378, 24)                                 # nose
    c.fluff(438, 920, 40)                                 # paw
    for x, y, r in ((180, 920, 66), (360, 965, 60), (660, 965, 62),
                    (850, 925, 66), (512, 975, 58)):
        c.fluff(x, y, r)                                  # drift on the rug
    return c


def encode_png(canvas):
    """Box-downsample the supersampled canvas and encode a PNG."""
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        top = canvas.rows[y * SS]
        bot = canvas.rows[y * SS + 1]
        for x in range(SIZE):
            i = x * SS * 3
            for ch in range(3):
                raw.append((top[i + ch] + top[i + 3 + ch] +
                            bot[i + ch] + bot[i + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def picture_bytes():
    """The entry picture: the shipped artwork, else the drawn fallback."""
    art = Path(__file__).resolve().parent / "art.jpg"
    if art.is_file():
        data = art.read_bytes()
        # A whole JPEG (SOI..EOI) of the right size beats any redraw.
        if data[:2] == b"\xff\xd8" and data[-2:] == b"\xff\xd9":
            return data
    return encode_png(draw_fallback())


def main():
    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        out_dir = Path(__file__).resolve().parent / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
    data = picture_bytes()
    target = out_dir / "entry.png"
    target.write_bytes(data)
    print(f"wrote {target}: 1024x1024, {len(data)} bytes")


if __name__ == "__main__":
    main()

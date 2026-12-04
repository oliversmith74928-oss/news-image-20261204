#!/usr/bin/env python3
"""Draw the 4 December 2026 world-news poster.

Pure Python 3.13 standard library. Builds a 1024x1024 newspaper
front-page image in memory (a flat RGB buffer plus a hand-rolled
5x7 bitmap font) and writes it as a PNG to $MAKEFUN_OUTPUT_DIR.
No network, no files read at runtime, deterministic output.
"""

import binascii
import math
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (250, 246, 238)
PANEL = (255, 253, 248)
INK = (26, 26, 30)
FAINT = (112, 106, 96)
RED = (176, 32, 32)
NAVY = (28, 58, 108)
GOLD = (168, 124, 32)
TEAL = (24, 96, 88)

# ---------------------------------------------------------------- font
# Each glyph is 7 rows of 5 pixels, "#" on, "." off. Written by hand
# for this poster; no font file is involved.

_G = {}


def _glyph(ch, rows):
    _G[ch] = tuple(rows)


_glyph("A", (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"))
_glyph("B", ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."))
_glyph("C", (".####", "#....", "#....", "#....", "#....", "#....", ".####"))
_glyph("D", ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."))
_glyph("E", ("#####", "#....", "#....", "####.", "#....", "#....", "#####"))
_glyph("F", ("#####", "#....", "#....", "####.", "#....", "#....", "#...."))
_glyph("G", (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."))
_glyph("H", ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"))
_glyph("I", (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."))
_glyph("J", ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."))
_glyph("K", ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"))
_glyph("L", ("#....", "#....", "#....", "#....", "#....", "#....", "#####"))
_glyph("M", ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"))
_glyph("N", ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"))
_glyph("O", (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."))
_glyph("P", ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."))
_glyph("Q", (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"))
_glyph("R", ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"))
_glyph("S", (".####", "#....", "#....", ".###.", "....#", "....#", "####."))
_glyph("T", ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."))
_glyph("U", ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."))
_glyph("V", ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."))
_glyph("W", ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"))
_glyph("X", ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"))
_glyph("Y", ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."))
_glyph("Z", ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"))
_glyph("0", (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."))
_glyph("1", ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."))
_glyph("2", (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"))
_glyph("3", ("####.", "....#", "....#", ".###.", "....#", "....#", "####."))
_glyph("4", ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."))
_glyph("5", ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."))
_glyph("6", (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."))
_glyph("7", ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."))
_glyph("8", (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."))
_glyph("9", (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."))
_glyph(" ", (".....", ".....", ".....", ".....", ".....", ".....", "....."))
_glyph(".", (".....", ".....", ".....", ".....", ".....", ".....", "..#.."))
_glyph(",", (".....", ".....", ".....", ".....", ".....", "..#..", ".#..."))
_glyph("'", ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."))
_glyph('"', (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."))
_glyph(":", (".....", "..#..", ".....", ".....", ".....", "..#..", "....."))
_glyph(";", (".....", "..#..", ".....", ".....", ".....", "..#..", ".#..."))
_glyph("-", (".....", ".....", ".....", ".###.", ".....", ".....", "....."))
_glyph("!", ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."))
_glyph("?", (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."))
_glyph("(", ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."))
_glyph(")", (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."))
_glyph("/", ("....#", "...#.", "...#.", "..#..", ".#...", "#....", "#...."))
_glyph("&", (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"))
_glyph("%", ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"))
_glyph("+", (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."))
_glyph("=", (".....", ".....", ".###.", ".....", ".###.", ".....", "....."))


def _text_width(text, scale):
    """Pixel width of text at the given integer scale."""
    return len(text) * 6 * scale - scale


def _wrap_words(text, max_px, scale):
    """Greedy word wrap; returns a list of lines fitting max_px."""
    lines = []
    current = ""
    for word in text.split(" "):
        trial = word if not current else current + " " + word
        if _text_width(trial, scale) <= max_px or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ---------------------------------------------------------------- canvas

class Sheet:
    """A flat RGB buffer with small drawing primitives."""

    def __init__(self, w, h, base):
        self.w = w
        self.h = h
        self.buf = bytearray(base) * (w * h)

    def dot(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = colour

    def block(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = colour

    def frame(self, x, y, w, h, colour, thick=1):
        self.block(x, y, w, thick, colour)
        self.block(x, y + h - thick, w, thick, colour)
        self.block(x, y, thick, h, colour)
        self.block(x + w - thick, y, thick, h, colour)

    def segment(self, x0, y0, x1, y1, colour):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.dot(x, y, colour)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            half = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
            self.block(cx - half, yy, half * 2 + 1, 1, colour)

    def ring(self, cx, cy, r, colour, thick=2):
        for t in range(thick):
            rr = r - t
            for deg in range(0, 360):
                a = math.radians(deg)
                self.dot(cx + int(rr * math.cos(a)), cy + int(rr * math.sin(a)), colour)

    def triangle(self, x0, y0, x1, y1, x2, y2, colour):
        """Filled triangle by horizontal scanlines."""
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        for yy in range(ay, cy + 1):
            if yy <= by:
                xa = ax if ay == by else ax + (bx - ax) * (yy - ay) / max(1, by - ay)
            else:
                xa = bx if by == cy else bx + (cx - bx) * (yy - by) / max(1, cy - by)
            xb = ax if ay == cy else ax + (cx - ax) * (yy - ay) / max(1, cy - ay)
            lo, hi = sorted((int(round(xa)), int(round(xb))))
            self.block(lo, yy, hi - lo + 1, 1, colour)

    def glyph(self, x, y, ch, scale, colour):
        rows = _G.get(ch)
        if rows is None:
            return
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "#":
                    self.block(x + rx * scale, y + ry * scale, scale, scale, colour)

    def text(self, x, y, s, scale, colour):
        for n, ch in enumerate(s):
            self.glyph(x + n * 6 * scale, y, ch, scale, colour)

    def centred(self, y, s, scale, colour, x0=0, x1=None):
        if x1 is None:
            x1 = self.w
        w = _text_width(s, scale)
        self.text(x0 + (x1 - x0 - w) // 2, y, s, scale, colour)


# ---------------------------------------------------------------- png

def _chunk(tag, data):
    body = tag + data
    return (
        struct.pack(">I", len(data))
        + body
        + struct.pack(">I", binascii.crc32(body) & 0xFFFFFFFF)
    )


def to_png(sheet):
    raw = bytearray()
    stride = sheet.w * 3
    for y in range(sheet.h):
        raw.append(0)
        raw += sheet.buf[y * stride:(y + 1) * stride]
    blob = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )
    return blob


# ---------------------------------------------------------------- stories

# Each entry: (accent colour, headline, summary, icon kind)
STORIES = [
    (
        NAVY,
        "SENATE PASSES EPSTEIN FILES BILL",
        "THE US SENATE VOTES UNANIMOUSLY TO FORCE THE RELEASE OF MORE "
        "EPSTEIN FILES. THE BILL NOW GOES TO TRUMP.",
        "capitol",
    ),
    (
        RED,
        "TRUMP SLAMS NOBEL PRIZE",
        "TRUMP SAYS THE NOBEL CHAIR'S OUSTER PROVES THE PRIZE IS "
        "POLITICALLY CONTROLLED.",
        "star",
    ),
    (
        TEAL,
        "EISENKOT NEARS NEW ISRAEL GOVERNMENT",
        "BENNETT'S BID TO BLOCK THE COALITION FAILS AS TALKS ADVANCE "
        "TOWARD A NEW GOVERNMENT.",
        "rings",
    ),
    (
        GOLD,
        "UK BANS RANSOM PAYMENTS",
        "SCHOOLS AND HOSPITALS ARE BARRED FROM PAYING HACKERS' RANSOM "
        "DEMANDS.",
        "shield",
    ),
    (
        NAVY,
        "EU ACCUSES META OVER SCAM ADS",
        "BRUSSELS SAYS META FAILED TO CURB SCAM ADS ON ITS PLATFORMS.",
        "bubble",
    ),
    (
        RED,
        "NEPAL DECLARES FLOOD DEAD",
        "THOUSANDS MISSING IN THE AUGUST FLOODS ARE DECLARED DEAD.",
        "waves",
    ),
]


# ---------------------------------------------------------------- icons

def _icon(sheet, kind, x, y, size, colour):
    """A small pictogram in a size x size box starting at (x, y)."""
    if kind == "capitol":
        # Roof triangle, three columns, stepped base.
        sheet.triangle(x + size // 2, y + 2, x + 2, y + size // 3,
                       x + size - 2, y + size // 3, colour)
        for i in range(3):
            cx = x + size // 4 + i * size // 4
            sheet.block(cx - 3, y + size // 3 + 4, 6, size // 3, colour)
        sheet.block(x + 2, y + 2 * size // 3 + 4, size - 4, 4, colour)
        sheet.block(x, y + 2 * size // 3 + 10, size, 5, colour)
    elif kind == "star":
        cx, cy = x + size // 2, y + size // 2
        outer, inner = size // 2 - 2, size // 5
        pts = []
        for i in range(10):
            r = outer if i % 2 == 0 else inner
            a = math.radians(-90 + i * 36)
            pts.append((cx + int(r * math.cos(a)), cy + int(r * math.sin(a))))
        for i in range(10):
            sheet.segment(pts[i][0], pts[i][1], pts[(i + 1) % 10][0],
                          pts[(i + 1) % 10][1], colour)
        sheet.triangle(pts[0][0], pts[0][1], pts[2][0], pts[2][1],
                       cx, cy, colour)
        sheet.triangle(pts[4][0], pts[4][1], pts[6][0], pts[6][1],
                       cx, cy, colour)
        sheet.triangle(pts[8][0], pts[8][1], pts[0][0], pts[0][1],
                       cx, cy, colour)
    elif kind == "rings":
        # Two linked circles: a coalition of two.
        sheet.ring(x + size // 3, y + size // 2, size // 4, colour, 4)
        sheet.ring(x + 2 * size // 3, y + size // 2, size // 4, colour, 4)
    elif kind == "shield":
        # Shield outline with a diagonal bar across it: a ban.
        top = y + 4
        sheet.block(x + 6, top, size - 12, 6, colour)
        sheet.segment(x + 6, top + 5, x + 6, y + size // 2, colour)
        sheet.segment(x + size - 7, top + 5, x + size - 7, y + size // 2, colour)
        sheet.triangle(x + 6, y + size // 2, x + size - 7, y + size // 2,
                       x + size // 2, y + size - 4, colour)
        sheet.segment(x + 8, y + size - 8, x + size - 9, y + 10, colour)
        sheet.segment(x + 9, y + size - 8, x + size - 8, y + 10, colour)
    elif kind == "bubble":
        # Speech bubble with an exclamation mark: an accusation.
        sheet.frame(x + 4, y + 4, size - 8, size // 2 + 6, colour, 3)
        sheet.triangle(x + size // 4, y + size // 2 + 8, x + size // 3 + 6,
                       y + size // 2 + 8, x + size // 4 + 4, y + size - 6, colour)
        sheet.block(x + size // 2 - 2, y + 12, 4, size // 4, colour)
        sheet.block(x + size // 2 - 2, y + 12 + size // 4 + 6, 4, 4, colour)
    elif kind == "waves":
        # Three stacked sine waves: flood water.
        for row in range(3):
            yy = y + 10 + row * (size // 3)
            prev = None
            for xx in range(size):
                wy = yy + int(6 * math.sin(xx * 2 * math.pi / (size // 2)))
                if prev is not None:
                    sheet.segment(prev[0], prev[1], x + xx, wy, colour)
                prev = (x + xx, wy)


# ---------------------------------------------------------------- layout

def _masthead(sheet):
    sheet.frame(24, 24, W - 48, H - 48, INK, 4)
    sheet.frame(32, 32, W - 64, H - 64, INK, 1)
    sheet.centred(56, "THE WORLD IN ONE PICTURE", 4, INK)
    sheet.block(72, 108, W - 144, 3, INK)
    sheet.centred(126, "FRIDAY 4 DECEMBER 2026", 3, RED)
    sheet.block(72, 168, W - 144, 2, INK)
    sheet.centred(184, "SIX STORIES THAT DEFINED THE DAY", 1, FAINT)


def _panel(sheet, px, py, pw, ph, number, accent, headline, summary, icon):
    sheet.block(px, py, pw, ph, PANEL)
    sheet.frame(px, py, pw, ph, INK, 2)
    sheet.block(px + 2, py + 2, pw - 4, 8, accent)
    # Number badge.
    sheet.disc(px + 34, py + 44, 17, accent)
    sheet.text(px + 34 - 3, py + 44 - 7, str(number), 2, PANEL)
    # Icon at the top right.
    _icon(sheet, icon, px + pw - 84, py + 22, 56, accent)
    # Headline, wrapped to two lines at most.
    head_lines = _wrap_words(headline, pw - 104, 2)
    hy = py + 74
    for line in head_lines[:2]:
        sheet.text(px + 24, hy, line, 2, INK)
        hy += 20
    # Summary body.
    body = _wrap_words(summary, pw - 48, 1)
    by = py + 74 + 20 * len(head_lines[:2]) + 8
    for line in body[:5]:
        sheet.text(px + 24, by, line, 1, INK)
        by += 13


def build_poster():
    sheet = Sheet(W, H, PAPER)
    _masthead(sheet)
    grid_x, grid_y = 48, 224
    gap = 16
    pw = (W - 2 * grid_x - gap) // 2
    ph = (H - grid_y - 48 - 2 * gap) // 3
    for i, (accent, headline, summary, icon) in enumerate(STORIES):
        col = i % 2
        row = i // 2
        _panel(sheet, grid_x + col * (pw + gap), grid_y + row * (ph + gap),
               pw, ph, i + 1, accent, headline, summary, icon)
    sheet.centred(H - 40, "ALL SIX STORIES FIRST REPORTED ON 4 DECEMBER 2026", 1, FAINT)
    return sheet


def main():
    out_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    os.makedirs(out_dir, exist_ok=True)
    data = to_png(build_poster())
    with open(os.path.join(out_dir, "entry.png"), "wb") as handle:
        handle.write(data)


if __name__ == "__main__":
    main()

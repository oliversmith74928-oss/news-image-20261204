#!/usr/bin/env python3
"""Sum up 4 December 2026's world news in one image.

Pure Python 3.13 standard library (struct + zlib). Draws a newspaper
front-page poster, 1024x1024, with a masthead naming the day and six
story panels, and writes it to $MAKEFUN_OUTPUT_DIR/entry.png.

Every glyph and shape is drawn in code; no external files, no network.
The output is fully deterministic: same bytes on every run.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 231)
INK = (28, 28, 28)
NAVY = (20, 38, 74)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
GREY = (90, 86, 78)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 bits ("1" = ink). Uppercase, digits and the
# punctuation this poster needs, all drawn by hand.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (6 units per glyph)."""
    return len(text) * 6 * scale


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def fill_triangle(self, p1, p2, p3, color):
        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        for yy in range(min(ys), max(ys) + 1):
            xs_at = []
            for (ax, ay), (bx, by) in ((p1, p2), (p2, p3), (p3, p1)):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    t = (yy - ay) / (by - ay)
                    xs_at.append(ax + t * (bx - ax))
            if len(xs_at) >= 2:
                self.fill_rect(int(min(xs_at)), yy,
                               int(max(xs_at)) - int(min(xs_at)) + 1, 1, color)

    def star(self, cx, cy, r_out, r_in, color):
        pts = []
        for k in range(10):
            r = r_out if k % 2 == 0 else r_in
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((cx + int(r * math.cos(a)), cy + int(r * math.sin(a))))
        for k in range(1, 9):
            self.fill_triangle(pts[0], pts[k], pts[k + 1], color)

    def text(self, x, y, s, scale, color, align="left"):
        if align == "center":
            x -= text_width(s, scale) // 2
        elif align == "right":
            x -= text_width(s, scale)
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += 6 * scale
                continue
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale

# ------------------------------------------------------------------- icons
# Each draws a simple white pictogram inside a 72x72 accent box (x, y).

def c_px_accent(c, x, y):
    # The accent colour under the icon box: sampled from the box itself.
    # The box is filled with the panel accent before the icon is drawn,
    # so the pixel at the box corner is that accent.
    i = (y * c.w + x) * 3
    return (c.px[i], c.px[i + 1], c.px[i + 2])


def icon_bill(c, x, y):
    # A signed bill: a document with a seal and lines of text.
    c.fill_rect(x + 18, y + 8, 36, 56, WHITE)
    c.fill_circle(x + 44, y + 52, 9, c_px_accent(c, x, y))
    c.star(x + 44, y + 52, 5, 2, WHITE)
    c.fill_rect(x + 24, y + 16, 24, 3, c_px_accent(c, x, y))
    c.fill_rect(x + 24, y + 24, 24, 3, c_px_accent(c, x, y))
    c.fill_rect(x + 24, y + 32, 16, 3, c_px_accent(c, x, y))


def icon_medal(c, x, y):
    # A prize medal on a ribbon.
    c.fill_triangle((x + 26, y + 6), (x + 46, y + 6), (x + 36, y + 30), WHITE)
    c.fill_circle(x + 36, y + 48, 18, WHITE)
    c.fill_circle(x + 36, y + 48, 12, c_px_accent(c, x, y))
    c.star(x + 36, y + 48, 8, 3, WHITE)


def icon_parliament(c, x, y):
    # A parliament dome on columns.
    c.fill_circle(x + 36, y + 34, 20, WHITE)
    c.fill_rect(x + 16, y + 34, 40, 6, WHITE)
    for bx in (18, 30, 42, 54):
        c.fill_rect(x + bx, y + 40, 5, 20, WHITE)
    c.fill_rect(x + 12, y + 60, 48, 4, WHITE)


def icon_lock(c, x, y):
    # A padlock: shackle over a locked body.
    c.fill_rect(x + 26, y + 10, 20, 14, WHITE)
    c.fill_rect(x + 30, y + 14, 12, 10, c_px_accent(c, x, y))
    c.fill_rect(x + 16, y + 24, 40, 36, WHITE)
    c.fill_circle(x + 36, y + 38, 6, c_px_accent(c, x, y))
    c.fill_rect(x + 34, y + 38, 4, 12, c_px_accent(c, x, y))


def icon_speech(c, x, y):
    # A speech bubble with an exclamation mark.
    c.fill_rect(x + 10, y + 10, 52, 34, WHITE)
    c.fill_triangle((x + 20, y + 44), (x + 32, y + 44), (x + 20, y + 58), WHITE)
    c.fill_rect(x + 33, y + 18, 6, 16, c_px_accent(c, x, y))
    c.fill_rect(x + 33, y + 38, 6, 6, c_px_accent(c, x, y))


def icon_flood(c, x, y):
    # Mountain peaks above flood waves.
    c.fill_triangle((x + 8, y + 40), (x + 28, y + 10), (x + 48, y + 40), WHITE)
    c.fill_triangle((x + 32, y + 40), (x + 52, y + 16), (x + 66, y + 40), WHITE)
    c.fill_rect(x + 8, y + 48, 56, 5, WHITE)
    c.fill_rect(x + 8, y + 57, 56, 5, WHITE)


# ------------------------------------------------------------------ stories
# Six stories first reported on Friday 4 December 2026 (in some time zone).
# (headline line 1, headline line 2, body line 1, body line 2, tag, accent, icon)
STORIES = [
    ("EPSTEIN FILES BILL", "PASSES SENATE",
     "Senate votes to force release", "of more Epstein files",
     "UNITED STATES", (36, 86, 168), icon_bill),
    ("TRUMP SLAMS NOBEL", "PRIZE AS POLITICAL",
     "Says Nobel chair ouster proves", "prize is 'politically controlled'",
     "NORWAY", (176, 42, 42), icon_medal),
    ("EISENKOT NEARS NEW", "ISRAEL GOVERNMENT",
     "Bennett bid to block coalition", "fails; talks advance in Israel",
     "ISRAEL", (20, 38, 74), icon_parliament),
    ("UK BANS RANSOM", "PAYMENTS",
     "Schools, hospitals barred", "from paying hackers' demands",
     "UNITED KINGDOM", (31, 107, 74), icon_lock),
    ("EU ACCUSES META", "OVER SCAM ADS",
     "Brussels: Meta failed to curb", "scam ads on its platforms",
     "EUROPE", (217, 122, 31), icon_speech),
    ("NEPAL DECLARES", "FLOOD DEAD",
     "Thousands missing in August", "floods declared dead",
     "NEPAL", (14, 122, 107), icon_flood),
]


def draw_panel(c, px, py, story):
    head1, head2, body1, body2, tag, accent, icon = story
    w, h = 480, 256
    c.fill_rect(px, py, w, h, WHITE)
    # Border and top accent strip.
    c.fill_rect(px, py, w, 2, accent)
    c.fill_rect(px, py + h - 2, w, 2, accent)
    c.fill_rect(px, py, 2, h, accent)
    c.fill_rect(px + w - 2, py, 2, h, accent)
    c.fill_rect(px, py + 10, w, 6, accent)
    # Icon box.
    ix, iy = px + 16, py + 28
    c.fill_rect(ix, iy, 72, 72, accent)
    icon(c, ix, iy)
    # Headline, two lines, scale 3.
    c.text(px + 104, py + 32, head1, 3, INK)
    c.text(px + 104, py + 62, head2, 3, INK)
    # Body, two lines, scale 2. The bitmap font is uppercase only,
    # so body copy is uppercased here to render every letter.
    c.text(px + 16, py + 126, body1.upper(), 2, INK)
    c.text(px + 16, py + 150, body2.upper(), 2, INK)
    # Tag row at the bottom.
    c.fill_rect(px + 16, py + 206, w - 32, 2, GOLD)
    c.text(px + 16, py + 220, tag, 2, accent)


def draw_poster():
    c = Canvas(W, H, PAPER)
    # Masthead band.
    c.fill_rect(0, 0, W, 168, NAVY)
    c.text(W // 2, 24, "THE WORLD IN ONE IMAGE", 2, GOLD, align="center")
    c.text(W // 2, 56, "FRIDAY 4 DECEMBER 2026", 6, WHITE, align="center")
    c.text(W // 2, 118, "SIX STORIES FROM AROUND THE WORLD", 2, WHITE,
           align="center")
    c.fill_rect(0, 164, W, 4, GOLD)
    # Six panels, 2 columns x 3 rows. Rows end at 976, leaving room
    # for the footer line below the grid.
    for i, story in enumerate(STORIES):
        px = 24 + (i % 2) * 496
        py = 184 + (i // 2) * 268
        draw_panel(c, px, py, story)
    # Footer.
    c.text(W // 2, 992, "ALL STORIES FIRST REPORTED ON 4 DECEMBER 2026",
           2, GREY, align="center")
    return c


# --------------------------------------------------------------------- png
def write_png(path, canvas):
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        start = y * canvas.w * 3
        raw += canvas.px[start:start + canvas.w * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                      8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = draw_poster()
    write_png(os.path.join(out_dir, "entry.png"), canvas)


if __name__ == "__main__":
    main()

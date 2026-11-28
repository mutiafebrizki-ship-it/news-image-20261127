#!/usr/bin/env python3
'''news-image-20261127 -- a one-page newspaper front page summing up the
world news of Friday 27 November 2026, rendered as a 1024x1024 PNG.

Everything is drawn by this file alone: the raster sheet, a small bitmap
typeface, the six story illustrations and the PNG writer are all written
here with the Python 3 standard library. No network access, no clock, no
randomness, so the same run always writes the same bytes.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   ->   out/entry.png
'''

import math, os, struct
from binascii import crc32
from zlib import compress as _pack

SIDE = 1024

PALETTE = {
    "paper": (248, 244, 235),
    "ink": (16, 16, 16),
    "red": (178, 40, 30),
    "blue": (28, 76, 134),
    "green": (34, 110, 72),
    "grey": (98, 94, 86),
    "panel": (232, 226, 213),
    "rule": (122, 116, 104),
}


class Sheet:
    """A raster page: one bytearray per scanline, three bytes per pixel."""

    def __init__(self, side=SIDE):
        self.side = side
        base = PALETTE["paper"]
        self.rows = [bytearray(base) * side for _ in range(side)]

    def dot(self, x, y, colour):
        if 0 <= x < self.side and 0 <= y < self.side:
            at = x * 3
            self.rows[y][at] = colour[0]
            self.rows[y][at + 1] = colour[1]
            self.rows[y][at + 2] = colour[2]

    def box(self, x, y, w, h, colour):
        x0 = max(0, x)
        x1 = min(self.side, x + w)
        if x1 <= x0:
            return
        fill = bytes(colour) * (x1 - x0)
        for yy in range(max(0, y), min(self.side, y + h)):
            self.rows[yy][x0 * 3:x1 * 3] = fill

    def hbar(self, x, y, w, colour, thick=1):
        for k in range(thick):
            self.box(x, y + k, w, 1, colour)

    def vbar(self, x, y, h, colour, thick=1):
        for k in range(thick):
            self.box(x + k, y, 1, h, colour)

    def seg(self, x0, y0, x1, y1, colour):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.dot(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                return
            twice = 2 * err
            if twice >= dy:
                err += dy
                x0 += sx
            if twice <= dx:
                err += dx
                y0 += sy

    def ring(self, cx, cy, r, colour):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            for ox, oy in ((x, y), (y, x), (-x, y), (-y, x),
                           (x, -y), (y, -x), (-x, -y), (-y, -x)):
                self.dot(cx + ox, cy + oy, colour)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def disc(self, cx, cy, r, colour):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.box(cx - half, cy + dy, half * 2 + 1, 1, colour)

    def outline(self, pts, colour):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            self.seg(a[0], a[1], b[0], b[1], colour)

    def fillpoly(self, pts, colour):
        top = min(p[1] for p in pts)
        bottom = max(p[1] for p in pts)
        n = len(pts)
        for y in range(top, bottom + 1):
            hits = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    hits.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            hits.sort()
            for k in range(0, len(hits) - 1, 2):
                self.box(int(hits[k]), y,
                         max(1, int(hits[k + 1]) - int(hits[k])), 1, colour)


# ------------------------------------------------------------------ typeface
# A 5-wide, 7-tall bitmap face. Each glyph is seven row masks, top row
# first; bit 4 is the leftmost column, bit 0 the rightmost.
GLYPHS = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    "-": (0, 0, 0, 14, 0, 0, 0),
    "'": (4, 4, 8, 0, 0, 0, 0),
    ":": (0, 12, 0, 0, 0, 12, 0),
    ";": (0, 12, 0, 0, 12, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "%": (25, 26, 2, 4, 8, 11, 19),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "&": (12, 18, 20, 8, 21, 18, 13),
    "+": (0, 4, 4, 31, 4, 4, 0),
    "=": (0, 0, 31, 0, 31, 0, 0),
    '"': (10, 10, 0, 0, 0, 0, 0),
    "$": (4, 15, 20, 14, 5, 30, 4),
    "*": (0, 21, 14, 21, 0, 0, 0),
    "<": (2, 4, 8, 16, 8, 4, 2),
    ">": (8, 4, 2, 1, 2, 4, 8),
}
UNKNOWN = GLYPHS["?"]


def measure(text, size):
    return len(text) * 6 * size - size


def put_text(sheet, x, y, text, size, colour):
    cursor = x
    for ch in text.upper():
        rows = GLYPHS.get(ch, UNKNOWN)
        for r in range(7):
            mask = rows[r]
            for c in range(5):
                if mask >> (4 - c) & 1:
                    sheet.box(cursor + c * size, y + r * size,
                              size, size, colour)
        cursor += 6 * size
    return cursor


def put_centred(sheet, y, text, size, colour):
    put_text(sheet, (SIDE - measure(text, size)) // 2, y, text, size, colour)


def split_lines(text, max_width, size):
    out, current = [], ""
    for word in text.split(" "):
        trial = word if not current else current + " " + word
        if measure(trial, size) <= max_width or not current:
            current = trial
            continue
        out.append(current)
        current = word
    if current:
        out.append(current)
    return out


def put_para(sheet, x, y, text, max_width, size, colour, gap=None):
    step = gap if gap is not None else 9 * size
    cursor_y = y
    for ln in split_lines(text, max_width, size):
        put_text(sheet, x, cursor_y, ln, size, colour)
        cursor_y += step
    return cursor_y


# ------------------------------------------------------------------ pictures
def draw_drone(sheet, cx, cy):
    # Quadcopter seen head-on: dark body, red eye, two rotor arms up and
    # two down, with short red motion ticks underneath.
    ink, red, grey = PALETTE["ink"], PALETTE["red"], PALETTE["grey"]
    sheet.box(cx - 34, cy - 8, 68, 16, ink)
    sheet.disc(cx, cy, 6, red)
    for side in (-1, 1):
        sheet.seg(cx + side * 30, cy - 6, cx + side * 58, cy - 34, ink)
        sheet.hbar(cx + side * 58 - 20, cy - 38, 40, ink, 3)
        sheet.disc(cx + side * 58, cy - 36, 3, grey)
        sheet.seg(cx + side * 30, cy + 6, cx + side * 58, cy + 30, ink)
        sheet.hbar(cx + side * 58 - 20, cy + 28, 40, ink, 3)
        sheet.disc(cx + side * 58, cy + 30, 3, grey)
    for dx in (-24, 0, 24):
        sheet.vbar(cx + dx, cy + 22, 12, red, 2)


def draw_bars(sheet, cx, cy):
    # Tariff chart: four rising bars against an axis, red arrow climbing.
    ink, blue, red = PALETTE["ink"], PALETTE["blue"], PALETTE["red"]
    sheet.vbar(cx - 78, cy - 36, 74, ink, 2)
    sheet.hbar(cx - 78, cy + 36, 156, ink, 2)
    heights = (16, 26, 38, 52)
    for k, bh in enumerate(heights):
        bx = cx - 64 + k * 36
        sheet.box(bx, cy + 36 - bh, 24, bh, blue if k < 3 else red)
    sheet.seg(cx - 64, cy + 18, cx + 70, cy - 34, red)
    sheet.fillpoly([(cx + 70, cy - 34), (cx + 52, cy - 36),
                    (cx + 66, cy - 18)], red)


def draw_ruins(sheet, cx, cy):
    # A shelled block: jagged standing wall, lit windows, a fallen slab.
    ink, grey, paper = PALETTE["ink"], PALETTE["grey"], PALETTE["paper"]
    wall = [(cx - 70, cy + 30), (cx - 70, cy - 28), (cx - 48, cy - 36),
            (cx - 30, cy - 22), (cx - 8, cy - 34), (cx + 8, cy - 18),
            (cx + 8, cy + 30)]
    sheet.fillpoly(wall, ink)
    for w in range(3):
        sheet.box(cx - 58, cy - 18 + w * 14, 18, 5, paper)
    slab = [(cx + 14, cy + 30), (cx + 58, cy + 6), (cx + 70, cy + 14),
            (cx + 30, cy + 30)]
    sheet.fillpoly(slab, grey)
    sheet.outline(slab, ink)
    sheet.hbar(cx - 70, cy + 34, 140, ink, 2)
    for dx in (-46, -28, 4, 34):
        sheet.disc(cx + dx, cy + 40, 3, grey)


def draw_rocket(sheet, cx, cy):
    # Ballistic missile climbing, nose up, flame below, ground line.
    ink, blue, red = PALETTE["ink"], PALETTE["blue"], PALETTE["red"]
    sheet.fillpoly([(cx, cy - 38), (cx - 9, cy - 16), (cx + 9, cy - 16)], red)
    sheet.box(cx - 9, cy - 16, 18, 34, blue)
    sheet.box(cx - 9, cy + 2, 18, 4, PALETTE["paper"])
    sheet.fillpoly([(cx - 9, cy + 10), (cx - 22, cy + 26),
                    (cx - 9, cy + 26)], blue)
    sheet.fillpoly([(cx + 9, cy + 10), (cx + 22, cy + 26),
                    (cx + 9, cy + 26)], blue)
    sheet.fillpoly([(cx - 5, cy + 18), (cx, cy + 36), (cx + 5, cy + 18)], red)
    sheet.hbar(cx - 32, cy + 40, 64, ink, 3)


def draw_summit(sheet, cx, cy):
    # Two striped flags on poles above a podium.
    ink, red, blue = PALETTE["ink"], PALETTE["red"], PALETTE["blue"]
    paper = PALETTE["paper"]
    for k, stripes in enumerate(((red, paper, blue), (paper, blue, red))):
        fx = cx - 52 + k * 60
        sheet.vbar(fx, cy - 34, 48, ink, 2)
        for band in range(3):
            sheet.box(fx + 2, cy - 34 + band * 10, 40, 10, stripes[band])
        sheet.disc(fx, cy - 36, 3, ink)
    sheet.box(cx - 56, cy + 14, 112, 5, ink)
    sheet.box(cx - 44, cy + 19, 88, 14, PALETTE["grey"])


def draw_virus(sheet, cx, cy):
    # A spiked virion: ringed body, eight spikes, inner dots.
    green = PALETTE["green"]
    sheet.ring(cx, cy, 24, green)
    sheet.ring(cx, cy, 12, green)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        x1 = cx + int(22 * math.cos(a))
        y1 = cy + int(22 * math.sin(a))
        x2 = cx + int(33 * math.cos(a))
        y2 = cy + int(33 * math.sin(a))
        sheet.seg(x1, y1, x2, y2, green)
        sheet.disc(x2, y2, 3, green)
    sheet.disc(cx - 7, cy - 5, 4, green)
    sheet.disc(cx + 8, cy + 6, 4, green)
    sheet.disc(cx + 5, cy - 9, 3, green)


# ------------------------------------------------------------------ PNG out
def _chunk(kind, payload):
    size = struct.pack(">I", len(payload))
    tail = struct.pack(">I", crc32(kind + payload) & 0xFFFFFFFF)
    return size + kind + payload + tail


def to_png(sheet):
    stream = bytearray()
    for row in sheet.rows:
        stream.append(0)
        stream += row
    head = struct.pack(">IIBBBBB", SIDE, SIDE, 8, 2, 0, 0, 0)
    tail = _chunk(b"IEND", b"")
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", head)
            + _chunk(b"IDAT", _pack(bytes(stream), 9))
            + tail)


# ------------------------------------------------------------------ the page
def masthead(sheet):
    ink, red, grey = PALETTE["ink"], PALETTE["red"], PALETTE["grey"]
    put_centred(sheet, 26, "THE WORLD TODAY", 8, ink)
    sheet.hbar(28, 96, SIDE - 56, ink, 3)
    put_centred(sheet, 108, "FRIDAY, 27 NOVEMBER 2026", 3, red)
    put_text(sheet, 28, 108, "ONE DAY - ONE PICTURE", 2, grey)
    right = "THE WORLD IN ONE PAGE"
    put_text(sheet, SIDE - 28 - measure(right, 2), 108, right, 2, grey)
    sheet.hbar(28, 136, SIDE - 56, ink, 1)
    sheet.hbar(28, 140, SIDE - 56, ink, 3)


def lead_story(sheet):
    ink, red = PALETTE["ink"], PALETTE["red"]
    top = 158
    sheet.box(28, top, SIDE - 56, 236, PALETTE["panel"])
    sheet.hbar(28, top, SIDE - 56, ink, 2)
    sheet.hbar(28, top + 234, SIDE - 56, ink, 2)
    sheet.vbar(28, top, 236, ink, 2)
    sheet.vbar(SIDE - 30, top, 236, ink, 2)
    draw_drone(sheet, 150, top + 118)
    tx = 280
    put_text(sheet, tx, top + 16, "KUWAIT - DRONE ATTACK, 26 NOV", 2, red)
    head_y = top + 36
    for ln in split_lines("DRONE KILLS TWO ITALIANS IN KUWAIT", 716, 6):
        put_text(sheet, tx, head_y, ln, 6, ink)
        head_y += 58
    put_text(sheet, tx, head_y + 2, "ITALY POINTS AT IRAN - TEHRAN DENIES IT",
             3, red)
    put_para(sheet, tx, head_y + 34,
             "Two Italian defence technicians on Rheinmetall duty, tending "
             "Kuwait's air-defence sensors, die in a drone strike. A "
             "Kuwaiti and a Pakistani are hurt.",
             SIDE - 56 - 250 - 24, 2, ink, 16)


def column(sheet, x, y, w, tag, headline, body, icon, head_size):
    ink, red = PALETTE["ink"], PALETTE["red"]
    put_text(sheet, x, y, tag, 2, red)
    head_y = y + 18
    for ln in split_lines(headline, w, head_size):
        put_text(sheet, x, head_y, ln, head_size, ink)
        head_y += 9 * head_size + 2
    pic_y = head_y + 8
    icon(sheet, x + w // 2, pic_y + 26)
    put_para(sheet, x, pic_y + 76, body, w, 2, ink, 15)


def assemble():
    sheet = Sheet()
    ink, red, rule = PALETTE["ink"], PALETTE["red"], PALETTE["rule"]
    masthead(sheet)
    lead_story(sheet)

    # Row of two: tariffs, then Gaza.
    row2 = 412
    half = (SIDE - 56 - 24) // 2
    sheet.vbar(28 + half + 12, row2, 246, rule, 1)
    sheet.hbar(28, row2 + 246, SIDE - 56, rule, 1)
    column(sheet, 28, row2 + 12, half, "TRADE - WASHINGTON",
           "PARTNERS REJECT TRUMP TARIFFS",
           "China, Japan and the EU push back on fresh US tariffs covering "
           "14 economies. Beijing faces 20 percent, maybe 40; the truce "
           "runs to 10 January 2027.",
           draw_bars, 3)
    column(sheet, 28 + half + 24, row2 + 12, half, "GAZA",
           "HAMAS WEIGHS REPLY AS ISRAEL STRIKES",
           "At least 10 are killed in Gaza, among them Hamas figure Khaled "
           "Abu Nada. Israel says about 80 militants died in a month and "
           "holds about two-thirds of Gaza.",
           draw_ruins, 3)

    # Row of three: North Korea, Trump-Putin, Ebola.
    row3 = 674
    third = (SIDE - 56 - 48) // 3
    for k in range(1, 3):
        sheet.vbar(28 + third * k + 24 * k - 12, row3, 256, rule, 1)
    sheet.hbar(28, row3 + 256, SIDE - 56, rule, 1)
    column(sheet, 28, row3 + 12, third, "UKRAINE WAR - KYIV",
           "NORTH KOREA HALTS ARMS FOR RUSSIA",
           "Ukraine's HUR says Pyongyang paused missile and artillery "
           "deliveries, and is stalling a request to raise its troops in "
           "Russia to 50,000.",
           draw_rocket, 2)
    column(sheet, 28 + third + 24, row3 + 12, third, "DIPLOMACY - SHENZHEN",
           "TRUMP TO PUTIN: END THE AGGRESSION",
           "Trump says he pressed Putin at Shenzhen to end the aggression "
           "across Europe, after Russian strikes entered Polish airspace. "
           "Rutte backs the call.",
           draw_summit, 2)
    column(sheet, 28 + 2 * third + 48, row3 + 12, third, "HEALTH - DR CONGO",
           "EBOLA PASSES 12,000 IN CONGO",
           "Congo's outbreak passes 12,021 cases and 5,904 deaths, the "
           "fastest-growing ever recorded. The rare Bundibugyo strain has "
           "no approved vaccine or cure.",
           draw_virus, 2)

    # Footer strip: in brief.
    foot = 946
    sheet.hbar(28, foot, SIDE - 56, ink, 2)
    put_text(sheet, 28, foot + 10, "ALSO TODAY:", 2, red)
    put_para(sheet, 28, foot + 28,
             "De Cos is named the next ECB chief. The EU budget stalls over "
             "a 45-billion-euro loan for Ukraine. Houthis strike the Jizan "
             "refinery, killing one. Britain contacts 100,000 veterans. "
             "UNCTAD sees zero growth in seaborne trade.",
             SIDE - 56, 2, ink, 14)
    return sheet


def run():
    page = assemble()
    dest = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "entry.png"), "wb") as fh:
        fh.write(to_png(page))


if __name__ == "__main__":
    run()

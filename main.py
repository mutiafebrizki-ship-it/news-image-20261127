#!/usr/bin/env python3
"""news-image-20261127 -- draws a one-page newspaper front page that sums up
the world news of Friday 27 November 2026 and writes it to /output/entry.png.

Pure Python 3 standard library: the raster canvas, the 5x7 bitmap font, the
pictograms and the PNG encoder are all written here from scratch. No network,
no clock, no randomness -- the same input always produces the same bytes.
"""

import binascii
import math
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (248, 244, 235)   # warm newsprint
INK = (16, 16, 16)        # headline black
RED = (178, 40, 30)       # accent red
BLUE = (28, 76, 134)      # accent blue
GREEN = (34, 110, 72)     # secondary accent
GREY = (98, 94, 86)       # secondary text
LIGHT = (232, 226, 213)   # panel background
RULE = (122, 116, 104)    # thin rules

# ---------------------------------------------------------------- canvas
CANVAS = bytearray(W * H * 3)
for _i in range(W * H):
    CANVAS[_i * 3] = PAPER[0]
    CANVAS[_i * 3 + 1] = PAPER[1]
    CANVAS[_i * 3 + 2] = PAPER[2]


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        CANVAS[i] = c[0]
        CANVAS[i + 1] = c[1]
        CANVAS[i + 2] = c[2]


def rect(x, y, w, h, c):
    for yy in range(y, y + h):
        if 0 <= yy < H:
            for xx in range(w):
                if 0 <= x + xx < W:
                    i = (yy * W + x + xx) * 3
                    CANVAS[i] = c[0]
                    CANVAS[i + 1] = c[1]
                    CANVAS[i + 2] = c[2]


def hline(x, y, w, c, t=1):
    for k in range(t):
        rect(x, y + k, w, 1, c)


def vline(x, y, h, c, t=1):
    for k in range(t):
        rect(x + k, y, 1, h, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, c, fill=False):
    if fill:
        for yy in range(-r, r + 1):
            half = int(math.sqrt(max(0, r * r - yy * yy)))
            rect(cx - half, cy + yy, half * 2 + 1, 1, c)
        return
    x, y, d = 0, r, 3 - 2 * r
    while x <= y:
        for sx, sy in ((x, y), (y, x), (-x, y), (-y, x),
                       (x, -y), (y, -x), (-x, -y), (-y, -x)):
            px(cx + sx, cy + sy, c)
        if d < 0:
            d += 4 * x + 6
        else:
            d += 4 * (x - y) + 10
            y -= 1
        x += 1


def ellipse(cx, cy, rx, ry, c):
    steps = 160
    for k in range(steps):
        a = 2 * math.pi * k / steps
        px(cx + int(rx * math.cos(a)), cy + int(ry * math.sin(a)), c)


def poly(points, c):
    for a, b in zip(points, points[1:] + points[:1]):
        line(a[0], a[1], b[0], b[1], c)


def fill_poly(points, c):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            rect(int(xs[k]), y, max(1, int(xs[k + 1]) - int(xs[k])), 1, c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, top row first.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ':': ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    ';': ("00000", "01100", "00000", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, c):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT['?'])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def draw_centered(y, s, scale, c):
    draw_text((W - text_w(s, scale)) // 2, y, s, scale, c)


def wrap(s, max_w, scale):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(x, y, s, max_w, scale, c, leading=None):
    lh = leading if leading is not None else 9 * scale
    for ln in wrap(s, max_w, scale):
        draw_text(x, y, ln, scale, c)
        y += lh
    return y


# ---------------------------------------------------------------- pictograms
def draw_drone(cx, cy, w):
    # quadcopter drone seen from the front, dark silhouette with red eye
    rect(cx - 40, cy - 8, 80, 16, INK)
    circle(cx, cy, 7, RED, fill=True)
    for dx in (-66, 66):
        line(cx - 34, cy - 4, cx + dx, cy - 22, INK)
        hline(cx + dx - 24, cy - 26, 48, INK, 3)
        circle(cx + dx, cy - 24, 4, GREY, fill=True)
    for dx in (-66, 66):
        line(cx - 34, cy + 4, cx + dx, cy + 22, INK)
        hline(cx + dx - 24, cy + 22, 48, INK, 3)
    # blast lines below
    for dx in (-40, -14, 14, 40):
        line(cx + dx, cy + 34, cx + dx, cy + 52, RED)


def draw_tariff(cx, cy, w, h):
    # rising tariff bars with a red percent wall
    vline(cx - w // 2, cy - h // 2, h, INK, 2)
    hline(cx - w // 2, cy + h // 2, w, INK, 2)
    bars = [18, 30, 44, 58]
    for k, bh in enumerate(bars):
        bx = cx - w // 2 + 14 + k * 38
        rect(bx, cy + h // 2 - bh, 26, bh, BLUE if k < 3 else RED)
    # rising arrow kept inside the axes
    line(cx - w // 2 + 12, cy + h // 2 - 22, cx + w // 2 - 12, cy - h // 2 + 12, RED)
    line(cx - w // 2 + 12, cy + h // 2 - 21, cx + w // 2 - 12, cy - h // 2 + 13, RED)
    fill_poly([(cx + w // 2 - 12, cy - h // 2 + 12), (cx + w // 2 - 28, cy - h // 2 + 10),
               (cx + w // 2 - 14, cy - h // 2 + 26)], RED)


def draw_rubble(cx, cy, w):
    # a shelled apartment block: standing wall, fallen slab, dust
    wx = cx - w // 2
    fill_poly([(wx, cy), (wx, cy - 40), (wx + 22, cy - 32),
               (wx + 36, cy - 42), (wx + w // 2 - 8, cy - 30),
               (wx + w // 2 - 8, cy)], INK)
    for k in range(3):
        rect(wx + 8, cy - 28 + k * 10, w // 2 - 24, 4, PAPER)
    fill_poly([(cx - 4, cy), (cx + w // 2, cy - 22), (cx + w // 2, cy - 8),
               (cx + 12, cy + 2)], GREY)
    poly([(cx - 4, cy), (cx + w // 2, cy - 22), (cx + w // 2, cy - 8),
          (cx + 12, cy + 2)], INK)
    line(cx - w // 2, cy + 8, cx + w // 2, cy + 8, INK)
    for dx in (-20, -6, 10, 26):
        circle(cx + dx, cy + 14, 3, GREY, fill=True)


def draw_missile(cx, cy, w):
    # ballistic missile, nose up, kept inside a +/-40 px box so it never
    # touches the body text below it
    fill_poly([(cx - 10, cy + 16), (cx - 10, cy - 20), (cx, cy - 36),
               (cx + 10, cy - 20), (cx + 10, cy + 16)], BLUE)
    fill_poly([(cx, cy - 36), (cx + 10, cy - 20), (cx - 10, cy - 20)], RED)
    rect(cx - 12, cy - 4, 24, 4, PAPER)
    fill_poly([(cx - 10, cy + 16), (cx - 24, cy + 28), (cx - 10, cy + 26)], BLUE)
    fill_poly([(cx + 10, cy + 16), (cx + 24, cy + 28), (cx + 10, cy + 26)], BLUE)
    fill_poly([(cx - 5, cy + 16), (cx, cy + 34), (cx + 5, cy + 16)], RED)
    hline(cx - 30, cy + 38, 60, INK, 3)


def draw_flags(cx, cy, w):
    # two flags on poles (US stripes, Russian tricolour) over a podium,
    # kept inside a +/-36 px box so it never touches the body text
    for k, cols in enumerate(((RED, PAPER, BLUE), (PAPER, BLUE, RED))):
        fx = cx - 58 + k * 62
        line(fx, cy - 36, fx, cy + 12, INK)
        for s in range(3):
            rect(fx + 2, cy - 36 + s * 10, 44, 10, cols[s])
        if k == 0:
            rect(fx + 2, cy - 36, 20, 12, BLUE)
    rect(cx - 52, cy + 12, 104, 6, INK)
    rect(cx - 40, cy + 18, 80, 16, GREY)
    line(cx - 20, cy + 18, cx - 26, cy + 6, INK)
    circle(cx - 26, cy + 4, 4, INK, fill=True)


def draw_virus(cx, cy, r):
    # Ebola virion: spiked ball with a medical cross below
    circle(cx, cy, r, GREEN)
    for k in range(10):
        a = 2 * math.pi * k / 10
        x1 = cx + int((r - 2) * math.cos(a))
        y1 = cy + int((r - 2) * math.sin(a))
        x2 = cx + int((r + 9) * math.cos(a))
        y2 = cy + int((r + 9) * math.sin(a))
        line(x1, y1, x2, y2, GREEN)
        circle(x2, y2, 3, GREEN, fill=True)
    circle(cx - 8, cy - 6, 4, GREEN, fill=True)
    circle(cx + 9, cy + 7, 4, GREEN, fill=True)
    circle(cx + 6, cy - 10, 3, GREEN, fill=True)


# ---------------------------------------------------------------- PNG encoder
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png():
    raw = bytearray()
    prev = bytearray(W * 3)
    for y in range(H):
        row = CANVAS[y * W * 3:(y + 1) * W * 3]
        if y == 0:
            raw.append(0)
            raw += row
        else:
            raw.append(2)  # Up filter
            for i in range(W * 3):
                raw.append((row[i] - prev[i]) & 0xFF)
        prev = row
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


# ---------------------------------------------------------------- the page
def kicker(x, y, label, c=RED):
    draw_text(x, y, label, 2, c)
    return y + 16


def story(x, y, w, label, head, body, icon, head_scale=3):
    kicker(x, y, label)
    hy = y + 18
    for ln in wrap(head, w, head_scale):
        draw_text(x, hy, ln, head_scale, INK)
        hy += 9 * head_scale + 2
    iy = hy + 8
    icon(x + w // 2, iy + 30)
    by = iy + 70
    para(x, by, body, w, 2, INK, leading=15)
    return by


def build():
    # masthead
    draw_centered(26, "THE WORLD TODAY", 8, INK)
    hline(28, 96, W - 56, INK, 3)
    draw_centered(108, "FRIDAY, 27 NOVEMBER 2026", 3, RED)
    draw_text(28, 108, "ONE DAY - ONE PICTURE", 2, GREY)
    r = "THE WORLD IN ONE PAGE"
    draw_text(W - 28 - text_w(r, 2), 108, r, 2, GREY)
    hline(28, 136, W - 56, INK, 1)
    hline(28, 140, W - 56, INK, 3)

    # ---- lead story: drone kills two Italians in Kuwait (full width band)
    y = 158
    rect(28, y, W - 56, 236, LIGHT)
    hline(28, y, W - 56, INK, 2)
    hline(28, y + 234, W - 56, INK, 2)
    vline(28, y, 236, INK, 2)
    vline(W - 30, y, 236, INK, 2)
    gx = 28 + 130
    draw_drone(gx, y + 118, 170)
    tx = 28 + 250
    kicker(tx, y + 16, "KUWAIT - DRONE STRIKE, 26 NOV")
    hy = y + 36
    for ln in ("DRONE KILLS TWO", "ITALIANS IN KUWAIT"):
        draw_text(tx, hy, ln, 6, INK)
        hy += 58
    draw_text(tx, hy + 2, "ITALY BLAMES IRAN; TEHRAN DENIES IT", 3, RED)
    para(tx, hy + 34, "Two Italian defence technicians, Rheinmetall staff "
         "tending Kuwait's air-defence gear, are killed in a drone strike. "
         "A Kuwaiti and a Pakistani are wounded.", W - 56 - 250 - 24, 2,
         INK, leading=16)

    # ---- row of two: tariffs + Gaza
    y = 412
    half = (W - 56 - 24) // 2
    vline(28 + half + 12, y, 246, RULE, 1)
    hline(28, y + 246, W - 56, RULE, 1)
    story(28, y + 12, half, "TRADE - WASHINGTON",
          "PARTNERS REJECT TRUMP TARIFFS",
          "China, Japan and the EU reject new US tariffs on 14 economies. "
          "China faces 20%, maybe 40%; the US-China trade truce runs to "
          "10 January 2027.",
          lambda cx, cy: draw_tariff(cx, cy, 170, 64))
    story(28 + half + 24, y + 12, half, "GAZA",
          "HAMAS WEIGHS REPLY AS ISRAEL STRIKES",
          "At least 10 are killed in Gaza, including Hamas political "
          "official Khaled Abu Nada. Netanyahu says about 80 militants "
          "were killed in the past month; Israel holds about two-thirds "
          "of Gaza.",
          lambda cx, cy: draw_rubble(cx, cy, 150))

    # ---- row of three: North Korea, Trump-Putin, Ebola
    y = 674
    third = (W - 56 - 48) // 3
    for k in (1, 2):
        vline(28 + third * k + 24 * k - 12, y, 256, RULE, 1)
    hline(28, y + 256, W - 56, RULE, 1)
    story(28, y + 12, third, "UKRAINE WAR - KYIV",
          "NORTH KOREA HALTS ARMS FOR RUSSIA",
          "Kyiv's HUR says Pyongyang paused missile and artillery "
          "shipments, and is holding back on raising its troops in Russia "
          "from 8,500 to 50,000.",
          lambda cx, cy: draw_missile(cx, cy, 170), head_scale=2)
    story(28 + third + 24, y + 12, third, "DIPLOMACY - SHENZHEN",
          "TRUMP TO PUTIN: END THE AGGRESSION",
          "Trump says he pressed Putin in Shenzhen to end the aggression "
          "across Europe, after Russian strikes into Polish airspace; "
          "NATO chief Rutte joins the call.",
          lambda cx, cy: draw_flags(cx, cy, 170), head_scale=2)
    story(28 + 2 * third + 48, y + 12, third, "HEALTH - DR CONGO",
          "EBOLA PASSES 12,000 IN CONGO",
          "The Ebola outbreak passes 12,021 cases and 5,904 deaths, the "
          "fastest-growing on record. The rare Bundibugyo strain has no "
          "approved vaccine or drug.",
          lambda cx, cy: draw_virus(cx, cy, 28), head_scale=2)

    # ---- footer strip: in brief (3 lines max, so nothing runs off the page)
    y = 946
    hline(28, y, W - 56, INK, 2)
    draw_text(28, y + 10, "ALSO TODAY:", 2, RED)
    para(28, y + 28, "De Cos is picked as the next ECB president. The EU "
         "budget stalls over a EUR 45 BN loan for Ukraine. Houthis hit "
         "the Jizan refinery, killing one. Britain contacts 100,000 "
         "veterans. UNCTAD sees zero growth in seaborne trade.",
         W - 56, 2, INK, leading=14)


def main():
    build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(encode_png())


if __name__ == "__main__":
    main()

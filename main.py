#!/usr/bin/env python3
"""THE WORLD TODAY - a one-image newspaper for Friday 27 November 2026.

Draws a 1024x1024 broadsheet front page with the Python standard library
only: a hand-set 6x8 bitmap typeface, a small RGB canvas and a minimal
PNG encoder. No network, no randomness, no clock - the same bytes come
out of every run. The picture is written to MAKEFUN_OUTPUT_DIR when set,
else to /output when that directory exists, else to the current folder.
"""

import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (247, 243, 232)
INK = (26, 24, 20)
ACCENT = (163, 22, 33)
NAVY = (29, 78, 137)
MUTE = (96, 91, 80)
LINEN = (233, 226, 206)
GOLD = (176, 132, 32)
WHITE = (255, 255, 255)


def _chunk(tag, payload):
    frame = tag + payload
    return struct.pack(">I", len(payload)) + frame + struct.pack(
        ">I", zlib.crc32(frame) & 0xFFFFFFFF
    )


def encode_png(width, height, pixels):
    """pixels: bytearray of RGB triplets, row major. Returns PNG bytes."""
    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


class Canvas:
    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.px = bytearray(colour) * (width * height)

    def put(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, colour, thick=2):
        self.rect(x, y, w, thick, colour)
        self.rect(x, y + h - thick, w, thick, colour)
        self.rect(x, y, thick, h, colour)
        self.rect(x + w - thick, y, thick, h, colour)

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, colour)


# ---------------------------------------------------------------------------
# Typeface: 6 wide x 8 tall bitmap glyphs, drawn for this page.
# '#' marks a filled cell, '.' an empty one.
# ---------------------------------------------------------------------------

GLYPHS = {
    "A": (".####.", "#....#", "#....#", "######", "#....#", "#....#", "#....#", "#....#"),
    "B": ("#####.", "#....#", "#....#", "#####.", "#....#", "#....#", "#....#", "#####."),
    "C": (".####.", "#....#", "#.....", "#.....", "#.....", "#....#", "#....#", ".####."),
    "D": ("####..", "#...#.", "#....#", "#....#", "#....#", "#....#", "#...#.", "####.."),
    "E": ("######", "#.....", "#.....", "#####.", "#.....", "#.....", "#.....", "######"),
    "F": ("######", "#.....", "#.....", "#####.", "#.....", "#.....", "#.....", "#....."),
    "G": (".####.", "#....#", "#.....", "#.###.", "#....#", "#....#", "#....#", ".###.#"),
    "H": ("#....#", "#....#", "#....#", "######", "#....#", "#....#", "#....#", "#....#"),
    "I": (".####.", "..##..", "..##..", "..##..", "..##..", "..##..", "..##..", ".####."),
    "J": ("..####", "....#.", "....#.", "....#.", "....#.", "....#.", "#...#.", ".###.."),
    "K": ("#....#", "#...#.", "#..#..", "###...", "#..#..", "#...#.", "#....#", "#....#"),
    "L": ("#.....", "#.....", "#.....", "#.....", "#.....", "#.....", "#.....", "######"),
    "M": ("#....#", "##..##", "#.#.##", "#.#.##", "#....#", "#....#", "#....#", "#....#"),
    "N": ("#....#", "##...#", "##...#", "#.#..#", "#..#.#", "#...##", "#...##", "#....#"),
    "O": (".####.", "#....#", "#....#", "#....#", "#....#", "#....#", "#....#", ".####."),
    "P": ("#####.", "#....#", "#....#", "#####.", "#.....", "#.....", "#.....", "#....."),
    "Q": (".####.", "#....#", "#....#", "#....#", "#.#..#", "#..#..", ".###..", "....##"),
    "R": ("#####.", "#....#", "#....#", "#####.", "#..#..", "#...#.", "#....#", "#....#"),
    "S": (".####.", "#....#", "#.....", ".####.", ".....#", ".....#", "#....#", ".####."),
    "T": ("######", "..##..", "..##..", "..##..", "..##..", "..##..", "..##..", "..##.."),
    "U": ("#....#", "#....#", "#....#", "#....#", "#....#", "#....#", "#....#", ".####."),
    "V": ("#....#", "#....#", "#....#", "#....#", "#....#", ".#..#.", ".#..#.", "..##.."),
    "W": ("#....#", "#....#", "#....#", "#.#.#.", "#.#.#.", "#.#.#.", "#.#.#.", ".#..#."),
    "X": ("#....#", ".#..#.", "..##..", "..##..", "..##..", ".#..#.", "#....#", "#....#"),
    "Y": ("#....#", "#....#", ".#..#.", "..##..", "..##..", "..##..", "..##..", "..##.."),
    "Z": ("######", ".....#", "....#.", "...#..", "..#...", ".#....", "#.....", "######"),
    "0": (".####.", "#...##", "#..#.#", "#.#..#", "##...#", "#....#", "#....#", ".####."),
    "1": ("..##..", ".###..", "..##..", "..##..", "..##..", "..##..", "..##..", ".####."),
    "2": (".####.", "#....#", ".....#", "....#.", "...#..", "..#...", ".#....", "######"),
    "3": (".####.", "#....#", ".....#", "..###.", ".....#", ".....#", "#....#", ".####."),
    "4": ("...##.", "..#.#.", ".#..#.", "#....#", "######", "....#.", "....#.", "....#."),
    "5": ("######", "#.....", "#.....", "#####.", ".....#", ".....#", "#....#", ".####."),
    "6": (".####.", "#....#", "#.....", "#####.", "#....#", "#....#", "#....#", ".####."),
    "7": ("######", ".....#", "....#.", "....#.", "...#..", "...#..", "..#...", "..#..."),
    "8": (".####.", "#....#", "#....#", ".####.", "#....#", "#....#", "#....#", ".####."),
    "9": (".####.", "#....#", "#....#", ".#####", ".....#", ".....#", "#....#", ".####."),
    " ": ("......", "......", "......", "......", "......", "......", "......", "......"),
    ".": ("......", "......", "......", "......", "......", "......", ".##...", ".##..."),
    ",": ("......", "......", "......", "......", "......", ".##...", ".##...", ".#...."),
    "'": (".##...", ".##...", ".#....", "......", "......", "......", "......", "......"),
    "-": ("......", "......", "......", "######", "......", "......", "......", "......"),
    ":": ("......", ".##...", ".##...", "......", "......", ".##...", ".##...", "......"),
    ";": ("......", ".##...", ".##...", "......", "......", ".##...", ".##...", ".#...."),
    "!": (".##...", ".##...", ".##...", ".##...", ".##...", "......", "......", ".##..."),
    "?": (".####.", "#....#", ".....#", "....#.", "...#..", "...#..", "......", "...#.."),
    "%": ("##...#", "##..#.", "....#.", "...#..", "..#...", ".#....", "#...##", "#...##"),
    "$": ("..##..", ".####.", "##.#..", ".####.", "..#.##", ".####.", "..##..", "......"),
    "/": (".....#", ".....#", "....#.", "...#..", "..#...", ".#....", "#.....", "#....."),
    "(": ("....#.", "...#..", "..#...", "..#...", "..#...", "..#...", "...#..", "....#."),
    ")": (".#....", "..#...", "...#..", "...#..", "...#..", "...#..", "..#...", ".#...."),
    "+": ("......", "..##..", "..##..", "######", "..##..", "..##..", "......", "......"),
    "&": (".##...", "#..#..", "#.#...", ".#....", "#.#.#.", "#..#..", "#...#.", ".##.#."),
    "*": ("......", "#.#.#.", ".###..", "#####.", ".###..", "#.#.#.", "......", "......"),
}


def tidy(text):
    """Normalise a string to the glyphs this page can set."""
    text = text.upper()
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("–", "-").replace("—", "-")
    text = text.replace("“", '"').replace("”", '"')
    return "".join(ch if ch in GLYPHS else " " for ch in text)


def measure(text, scale):
    text = tidy(text)
    if not text:
        return 0
    return len(text) * 7 * scale - scale


def draw_text(cv, x, y, text, scale, colour):
    text = tidy(text)
    pen = x
    for ch in text:
        glyph = GLYPHS[ch]
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == "#":
                    cv.rect(pen + col_i * scale, y + row_i * scale,
                            scale, scale, colour)
        pen += 7 * scale
    return pen


def draw_centred(cv, cx, y, text, scale, colour):
    draw_text(cv, cx - measure(text, scale) // 2, y, text, scale, colour)


def wrap(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    words = tidy(text).split()
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if measure(trial, scale) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_block(cv, x, y, text, scale, colour, max_width, leading):
    for line in wrap(text, scale, max_width):
        draw_text(cv, x, y, line, scale, colour)
        y += leading
    return y


# ---------------------------------------------------------------------------
# The day's news - every item first reported on Friday 27 November 2026.
# ---------------------------------------------------------------------------

LEAD_HEAD = "Shares find footing, dollar reigns after a bruising month"
LEAD_BODY = ("Asian stocks steadied in holiday-thinned trade as the dollar "
             "headed for a third monthly gain and Brent held near $96.")

SECTIONS = [
    ("WORLD & POLITICS", [
        ("NZ coalition falls one seat short",
         "Luxon's bloc takes 65 of 130 seats; he needs centrist "
         "backing."),
        ("Japan eyes $353bn defence plan",
         "Tokyo weighs 56.3 trillion yen over five years from 2027."),
        ("IAEA brokers truce at Zaporizhzhia",
         "UN watchdog seeks a ceasefire to mend power lines at "
         "the plant."),
    ]),
    ("ECONOMY & MARKETS", [
        ("Dollar lingers near 22-month peak",
         "The index held at 103.8 in thin trade, up 1.8% this month."),
        ("Tokyo inflation at 16-month high",
         "Core prices hit a 16-month high, fuelling bets on a BOJ hike."),
        ("China industrial profits up 16%",
         "Industrial profits rose 16% in January-October, quickening."),
    ]),
    ("TECH & ENERGY", [
        ("BOJ warns on digital money, AI",
         "A BOJ director urges defences against stablecoin, AI risks."),
        ("Musk: SpaceX shares for every child",
         "Every US child will get two SpaceX shares, worth some $18bn."),
        ("Brent near high on Hormuz attacks",
         "Brent held at $96.19 as tanker attacks threaten supply."),
    ]),
]

SPORT = [
    ("Eagles' 22-point fourth stuns Cowboys",
     "Elliott's 59-yard kick, 2 seconds left, seals the comeback."),
    ("New Zealand 77-1 at lunch in test",
     "Black Caps 77 for one at lunch on day one in Christchurch."),
]

FIGURES = "$353bn defence * 103.8 dollar index * Brent $96.19 * Profits +16%"

BARS = [("NIKKEI", 0.7), ("KOSPI", 2.0), ("CSI 300", -0.2), ("BRENT WK", 3.9)]


def story(cv, x, y, head, body, width):
    y = draw_block(cv, x, y, head, 2, INK, width, 19)
    y += 3
    y = draw_block(cv, x, y, body, 2, (62, 58, 51), width, 19)
    return y + 13


def section(cv, x, y, title, items, width):
    draw_text(cv, x, y, title, 2, ACCENT)
    cv.rect(x, y + 22, width, 2, INK)
    y += 34
    for head, body in items:
        y = story(cv, x, y, head, body, width)
    return y


def masthead(cv):
    draw_text(cv, 28, 26, "EST. 2026", 2, MUTE)
    draw_text(cv, WIDTH - 28 - measure("WORLD EDITION", 2), 26,
              "WORLD EDITION", 2, MUTE)
    draw_centred(cv, WIDTH // 2, 24, "All the day's news in one picture",
                 2, MUTE)
    draw_centred(cv, WIDTH // 2, 50, "THE WORLD TODAY", 8, INK)
    cv.rect(28, 126, WIDTH - 56, 4, INK)
    cv.rect(28, 136, WIDTH - 56, 1, INK)
    cv.rect(0, 148, WIDTH, 38, ACCENT)
    draw_centred(cv, WIDTH // 2, 155, "FRIDAY 27 NOVEMBER 2026", 3, WHITE)


def lead(cv):
    draw_text(cv, 28, 202, "THE LEAD", 2, ACCENT)
    y = draw_block(cv, 28, 224, LEAD_HEAD, 4, INK, 604, 38)
    draw_block(cv, 28, y + 8, LEAD_BODY, 2, (62, 58, 51), 604, 20)
    # Chart box on the right of the lead.
    bx, by, bw, bh = 664, 196, 332, 204
    cv.rect(bx, by, bw, bh, LINEN)
    cv.frame(bx, by, bw, bh, INK, 2)
    draw_text(cv, bx + 16, by + 12, "WEEK ON THE MARKETS", 2, NAVY)
    axis = bx + 130
    cv.rect(axis, by + 44, 1, bh - 60, MUTE)
    for i, (label, value) in enumerate(BARS):
        ry = by + 52 + i * 38
        draw_text(cv, bx + 16, ry, label, 2, INK)
        bar_w = int(abs(value) * 28)
        if value >= 0:
            cv.rect(axis + 2, ry + 2, bar_w, 12, NAVY)
            tx = axis + 6 + bar_w
            txt = "+%.1f%%" % value
        else:
            cv.rect(axis - 2 - bar_w, ry + 2, bar_w, 12, ACCENT)
            tx = axis + 6
            txt = "%.1f%%" % value
        draw_text(cv, tx, ry, txt, 2, INK)


def page():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    masthead(cv)
    lead(cv)
    cv.rect(28, 412, WIDTH - 56, 2, INK)
    col_w = 312
    xs = [28, 28 + col_w + 16, 28 + 2 * (col_w + 16)]
    for i, (title, items) in enumerate(SECTIONS):
        if i:
            cv.rect(xs[i] - 8, 428, 1, 396, (196, 189, 168))
        section(cv, xs[i], 428, title, items, col_w)
    cv.rect(28, 838, WIDTH - 56, 2, INK)
    draw_text(cv, 28, 850, "SPORT", 2, ACCENT)
    half = (WIDTH - 56 - 16) // 2
    story(cv, 28, 876, SPORT[0][0], SPORT[0][1], half)
    story(cv, 28 + half + 16, 876, SPORT[1][0], SPORT[1][1], half)
    cv.rect(0, 956, WIDTH, 68, INK)
    draw_centred(cv, WIDTH // 2, 964, "THE DAY IN NUMBERS", 2, GOLD)
    draw_centred(cv, WIDTH // 2, 988, FIGURES, 2, WHITE)
    return encode_png(WIDTH, HEIGHT, cv.px)


def target_path():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        os.makedirs(env, exist_ok=True)
        return os.path.join(env, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join(os.getcwd(), "entry.png")


def main():
    data = page()
    path = target_path()
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

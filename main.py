#!/usr/bin/env python3
"""Shiba Inu barista pouring latte art -- procedural PNG, stdlib only."""
import math
import os
import struct
import zlib

W = H = 1024

# palette
INK = (74, 44, 32)
WALL = (250, 226, 190)
WALL2 = (244, 205, 160)
ARCH = (255, 240, 210)
TEAL = (31, 111, 104)
TEAL_D = (22, 82, 79)
WOOD = (146, 90, 52)
WOOD_D = (110, 64, 36)
WOOD_L = (178, 118, 70)
ORANGE = (222, 132, 52)
ORANGE_D = (190, 102, 38)
CREAM = (255, 243, 222)
CREAM_D = (244, 222, 188)
PINK = (244, 154, 144)
BLACK = (46, 32, 28)
WHITE = (255, 253, 248)
STEEL = (196, 205, 212)
STEEL_D = (138, 150, 160)
STEEL_L = (232, 238, 242)
COFFEE = (122, 72, 38)
COFFEE_D = (94, 52, 28)
MILK = (255, 248, 232)
RED = (196, 74, 58)
GREEN = (92, 148, 84)
YELLOW = (250, 196, 84)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(W - 1, int(x1)), min(H - 1, int(y1))
        row = bytes(c) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * W + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y, cx + dx, y, c)

    def ellipse_ring(self, cx, cy, rx, ry, thick, c, a0=0.0, a1=360.0):
        for y in range(int(cy - ry - thick), int(cy + ry + thick) + 1):
            for x in range(int(cx - rx - thick), int(cx + rx + thick) + 1):
                v = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if 1.0 <= v <= (1 + thick / min(rx, ry)) ** 2:
                    ang = math.degrees(math.atan2(-(y - cy) / ry, (x - cx) / rx)) % 360
                    lo, hi = a0 % 360, a1 % 360
                    inside = lo <= ang <= hi if lo <= hi else (ang >= lo or ang <= hi)
                    if inside:
                        self.set(x, y, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def rrect(self, x0, y0, x1, y1, r, c):
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if min(y1, y2) <= y < max(y1, y2):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1], y, c)

    def line(self, x1, y1, x2, y2, thick, c):
        r = thick / 2
        for y in range(int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 2)):
            for x in range(int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 2)):
                dx, dy = x2 - x1, y2 - y1
                L2 = dx * dx + dy * dy or 1
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
                if (x - (x1 + t * dx)) ** 2 + (y - (y1 + t * dy)) ** 2 <= r * r:
                    self.set(x, y, c)

    def curve(self, pts, thick, c):
        # quadratic-ish smooth path through points (Catmull-Rom sampling)
        p = [pts[0]] + list(pts) + [pts[-1]]
        prev = None
        for i in range(len(p) - 3):
            for s in range(25):
                t = s / 25
                x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                           (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t * t +
                           (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t ** 3)
                y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                           (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t * t +
                           (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t ** 3)
                if prev:
                    self.line(prev[0], prev[1], x, y, thick, c)
                prev = (x, y)

    def poly_outline(self, pts, thick, c):
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            self.line(a[0], a[1], b[0], b[1], thick, c)

    def heart(self, cx, cy, s, c):
        self.circle(cx - 0.42 * s, cy - 0.28 * s, 0.46 * s, c)
        self.circle(cx + 0.42 * s, cy - 0.28 * s, 0.46 * s, c)
        self.poly([(cx - 0.84 * s, cy - 0.12 * s), (cx + 0.84 * s, cy - 0.12 * s),
                   (cx, cy + 0.95 * s)], c)


FONT = {
    'S': ["01110", "10001", "10000", "01110", "00001", "10001", "01110"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    ' ': ["00000"] * 7,
}


def text(cv, s, cx, cy, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for col, bit in enumerate(row):
                if bit == '1':
                    cv.rect(x + col * scale, cy + r * scale,
                            x + (col + 1) * scale - 1, cy + (r + 1) * scale - 1, c)
        x += 6 * scale


def bean(cv, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    for dy in range(-16, 17):
        for dx in range(-11, 12):
            if (dx / 11) ** 2 + (dy / 16) ** 2 <= 1:
                cv.set(int(cx + dx * ca - dy * sa), int(cy + dx * sa + dy * ca), COFFEE_D)
    pts = []
    for t in range(-13, 14, 3):
        off = 4 * math.sin(t / 6)
        pts.append((cx + off * ca - t * sa, cy + off * sa + t * ca))
    cv.curve(pts, 4, (70, 38, 20))


def draw(cv):
    # ---- café background ----
    cv.rect(0, 0, W - 1, H - 1, WALL)
    for i in range(9):  # soft wall stripes
        if i % 2 == 0:
            cv.rect(i * 128, 0, i * 128 + 63, 760, WALL2)
    # big arch behind the dog
    cv.rrect(150, 70, 720, 790, 285, ARCH)
    cv.rrect(172, 92, 698, 790, 263, (255, 246, 226))
    # hanging sign
    cv.line(760, 0, 760, 66, 6, INK)
    cv.line(950, 0, 950, 66, 6, INK)
    cv.rrect(742, 62, 972, 196, 22, INK)
    cv.rrect(752, 72, 962, 186, 16, TEAL_D)
    text(cv, "SHIBA", 857, 82, 7, CREAM)
    text(cv, "CAFE", 857, 132, 7, YELLOW)
    # pendant lamp, left only so it never hides the sign
    lx = 110
    cv.line(lx, 0, lx, 120, 6, INK)
    cv.poly([(lx - 58, 196), (lx + 58, 196), (lx + 26, 118), (lx - 26, 118)], RED)
    cv.poly_outline([(lx - 58, 196), (lx + 58, 196), (lx + 26, 118), (lx - 26, 118)], 7, INK)
    cv.circle(lx, 208, 20, YELLOW)
    # shelf with bean jars, left
    cv.rect(28, 356, 196, 374, WOOD_D)
    for jx, jc in ((58, TEAL), (112, RED), (164, YELLOW)):
        cv.rrect(jx - 24, 294, jx + 24, 356, 10, jc)
        cv.rect(jx - 26, 282, jx + 26, 298, WOOD)
        bean(cv, jx, 326, 0.4)
    # menu board right
    cv.rrect(806, 300, 986, 520, 16, INK)
    cv.rrect(818, 312, 974, 508, 12, (66, 52, 48))
    for i, wd in enumerate((110, 84, 124, 70)):
        cv.line(842, 352 + i * 42, 842 + wd, 352 + i * 42, 9, CREAM)
        cv.circle(950, 352 + i * 42, 8, YELLOW)
    cv.heart(896, 478, 22, PINK)
    # string lights along the arch top
    cv.curve([(190, 150), (340, 104), (540, 104), (690, 150)], 4, INK)
    cols = [RED, YELLOW, TEAL, PINK, GREEN]
    for i in range(9):
        t = i / 8
        bx = 205 + t * 470
        by = 142 - 34 * math.sin(t * math.pi)
        cv.circle(bx, by + 12, 11, cols[i % 5])
        cv.circle(bx - 3, by + 8, 4, WHITE)

    # ---- Shiba body (behind counter) ----
    # torso: cream shirt
    cv.poly([(252, 800), (268, 560), (340, 500), (540, 500), (612, 560), (628, 800)], CREAM)
    cv.poly_outline([(252, 800), (268, 560), (340, 500), (540, 500), (612, 560), (628, 800)], 8, INK)
    # apron
    apron = [(318, 800), (330, 596), (396, 540), (484, 540), (550, 596), (562, 800)]
    cv.poly(apron, TEAL)
    cv.poly_outline(apron, 8, INK)
    cv.line(396, 540, 356, 486, 20, TEAL_D)   # neck straps
    cv.line(484, 540, 524, 486, 20, TEAL_D)
    cv.rect(322, 676, 558, 694, TEAL_D)       # waist band
    # chest emblem + name tag, both above the counter line
    cv.circle(378, 648, 29, CREAM)
    bean(cv, 378, 648, 0.5)
    cv.rrect(446, 634, 522, 666, 8, YELLOW)
    cv.line(460, 650, 508, 650, 7, INK)
    cv.circle(460, 650, 5, RED)
    # bow tie below the chin
    cv.poly([(440, 578), (388, 552), (388, 604)], RED)
    cv.poly([(440, 578), (492, 552), (492, 604)], RED)
    cv.poly_outline([(440, 578), (388, 552), (388, 604)], 6, INK)
    cv.poly_outline([(440, 578), (492, 552), (492, 604)], 6, INK)
    cv.circle(440, 578, 15, (168, 54, 42))

    # ---- head ----
    # ears
    for sgn in (-1, 1):
        base = 440 + sgn * 128
        ear = [(base - sgn * 78, 300), (base + sgn * 30, 96), (base + sgn * 104, 268)]
        cv.poly(ear, ORANGE)
        cv.poly_outline(ear, 9, INK)
        inner = [(base - sgn * 34, 278), (base + sgn * 30, 150), (base + sgn * 66, 262)]
        cv.poly(inner, PINK)
    # skull
    cv.ellipse(440, 368, 212, 190, INK)
    cv.ellipse(440, 368, 202, 180, ORANGE)
    # cream cheeks / muzzle mask (classic shiba urajiro)
    cv.ellipse(440, 462, 146, 102, CREAM)
    cv.ellipse(330, 436, 62, 76, CREAM)
    cv.ellipse(550, 436, 62, 76, CREAM)
    cv.ellipse(440, 270, 28, 42, CREAM)  # small forehead blaze
    # brow spots
    cv.ellipse(348, 322, 30, 16, CREAM)
    cv.ellipse(532, 322, 30, 16, CREAM)
    # focused eyebrows, angled down toward nose
    cv.line(306, 336, 384, 362, 15, ORANGE_D)
    cv.line(574, 336, 496, 362, 15, ORANGE_D)
    # eyes, pupils looking down-right at the cup
    for ex in (350, 530):
        cv.ellipse(ex, 392, 34, 30, WHITE)
        cv.ellipse_ring(ex, 392, 34, 30, 6, INK)
        cv.circle(ex + 11, 402, 17, BLACK)
        cv.circle(ex + 17, 395, 6, WHITE)
    # nose + mouth
    cv.ellipse(440, 462, 42, 30, BLACK)
    cv.ellipse(426, 452, 14, 9, (120, 104, 98))
    cv.line(440, 490, 440, 508, 8, INK)
    cv.curve([(440, 508), (416, 528), (392, 516)], 8, INK)
    cv.curve([(440, 508), (464, 528), (488, 516)], 8, INK)
    # tongue tip of concentration, poking out one side
    cv.ellipse(486, 534, 22, 30, PINK)
    cv.ellipse_ring(486, 534, 22, 30, 5, INK, 180, 360)
    cv.line(486, 516, 486, 552, 5, (214, 112, 108))
    # blush + whisker dots
    cv.ellipse(300, 470, 36, 20, (248, 178, 150))
    cv.ellipse(580, 470, 36, 20, (248, 178, 150))
    for dx, dy in ((-70, 486), (-44, 498), (70, 486), (44, 498)):
        cv.circle(440 + dx, dy, 4, ORANGE_D)

    # ---- counter ----
    cv.rect(0, 782, W - 1, H - 1, WOOD)
    for i in range(6):
        cv.rect(0, 830 + i * 36, W - 1, 834 + i * 36, WOOD_D)
    cv.rect(0, 748, W - 1, 790, WOOD_L)
    cv.rect(0, 748, W - 1, 760, (204, 148, 92))
    cv.line(0, 790, W - 1, 790, 7, INK)
    # counter front panel details
    for px in (120, 400, 680):
        cv.rrect(px, 850, px + 220, 972, 16, WOOD_D)
        cv.rrect(px + 12, 862, px + 208, 960, 12, WOOD)

    # croissant plate, left
    cv.ellipse(150, 756, 104, 26, INK)
    cv.ellipse(150, 752, 98, 22, WHITE)
    cv.ellipse(150, 724, 76, 38, (214, 150, 78))
    cv.ellipse_ring(150, 724, 76, 38, 6, (170, 108, 50), 0, 180)
    for off in (-42, 0, 42):
        cv.curve([(150 + off, 694), (150 + off - 8, 722), (150 + off, 748)], 7, (170, 108, 50))
    # small plant right: pointed leaves over a terracotta pot
    for ang in (-1.0, -0.55, -0.15, 0.3, 0.75, 1.1):
        ex = 970 + 70 * math.sin(ang)
        ey = 688 - 84 * math.cos(ang)
        mx = 970 + 34 * math.sin(ang + 0.35)
        my = 688 - 44 * math.cos(ang + 0.35)
        cv.poly([(970, 692), (mx, my), (ex, ey)], GREEN)
        cv.line(970, 690, ex, ey, 5, (64, 112, 58))
    cv.poly([(922, 748), (936, 684), (1004, 684), (1018, 748)], RED)
    cv.rect(930, 678, 1010, 696, (168, 54, 42))

    # ---- cup (foreground, right of centre) ----
    cup_cx, cup_top = 712, 742
    # saucer
    cv.ellipse(cup_cx, 908, 196, 40, INK)
    cv.ellipse(cup_cx, 902, 188, 36, WHITE)
    cv.ellipse(cup_cx, 900, 128, 24, CREAM_D)
    # handle behind body
    cv.ellipse_ring(884, 812, 58, 66, 26, INK, -80, 80)
    cv.ellipse_ring(884, 812, 58, 66, 16, WHITE, -80, 80)
    # body
    body = [(cup_cx - 168, cup_top), (cup_cx + 168, cup_top),
            (cup_cx + 128, 884), (cup_cx - 128, 884)]
    cv.poly(body, WHITE)
    cv.ellipse(cup_cx, 884, 128, 26, WHITE)
    cv.poly_outline([(cup_cx - 168, cup_top), (cup_cx - 128, 884)], 8, INK)
    cv.poly_outline([(cup_cx + 168, cup_top), (cup_cx + 128, 884)], 8, INK)
    cv.ellipse_ring(cup_cx, 884, 128, 26, 6, INK, 180, 360)
    # teal band + paw print on cup
    cv.poly([(cup_cx - 152, 806), (cup_cx + 152, 806),
             (cup_cx + 144, 842), (cup_cx - 144, 842)], TEAL)
    cv.ellipse(cup_cx, 832, 16, 11, CREAM)
    for dx, dy in ((-23, 818), (-8, 813), (8, 813), (23, 818)):
        cv.circle(cup_cx + dx, dy, 6, CREAM)
    # coffee surface
    cv.ellipse(cup_cx, cup_top, 168, 46, INK)
    cv.ellipse(cup_cx, cup_top, 158, 40, COFFEE)
    cv.ellipse(cup_cx, cup_top, 138, 33, COFFEE_D)
    # latte art: one big clear heart ringed with milk dots, squashed
    # vertically to sit in the coffee ellipse.
    for ang in range(0, 360, 30):
        dx = 112 * math.cos(math.radians(ang))
        dy = 25 * math.sin(math.radians(ang))
        if abs(dx) > 40 or dy < 0:
            cv.circle(cup_cx + dx, cup_top + dy, 6, MILK)
    cv.circle(cup_cx - 27, cup_top - 13, 25, MILK)
    cv.circle(cup_cx + 27, cup_top - 13, 25, MILK)
    cv.poly([(cup_cx - 50, cup_top - 4), (cup_cx + 50, cup_top - 4),
             (cup_cx, cup_top + 32)], MILK)

    # ---- pouring arm + pitcher ----
    # arm reaching from the shoulder to the pitcher handle, sleeve first
    cv.line(548, 664, 584, 552, 78, INK)
    cv.line(548, 664, 584, 552, 64, ORANGE)
    cv.line(572, 588, 584, 552, 66, CREAM)  # rolled shirt cuff at wrist
    # pitcher, tilted toward cup; pointed spout at right
    pitcher = [(618, 470), (742, 428), (812, 508), (772, 612), (668, 640), (606, 566)]
    cv.poly(pitcher, STEEL)
    cv.poly_outline(pitcher, 9, INK)
    cv.poly([(742, 428), (812, 508), (758, 518), (712, 452)], STEEL_D)  # spout shade
    cv.poly([(632, 486), (668, 472), (656, 612), (626, 556)], STEEL_L)  # highlight
    # milk surface inside pitcher mouth
    cv.ellipse(688, 449, 55, 17, MILK)
    cv.ellipse_ring(688, 449, 55, 17, 6, INK, 0, 180)
    # handle + gripping paw
    cv.curve([(622, 486), (566, 500), (566, 572), (620, 596)], 22, INK)
    cv.curve([(622, 486), (566, 500), (566, 572), (620, 596)], 12, STEEL_D)
    cv.ellipse(580, 540, 40, 46, INK)
    cv.ellipse(580, 540, 33, 39, CREAM)
    for i in range(3):
        cv.line(558 + i * 20, 512, 558 + i * 20, 538, 6, ORANGE_D)
    # milk stream from spout tip down to the latte heart
    cv.curve([(800, 514), (770, 592), (730, 666), (714, 722)], 13, MILK)
    cv.curve([(800, 514), (770, 592), (730, 666), (714, 722)], 5, WHITE)
    cv.ellipse(712, 728, 20, 8, MILK)
    # one steam curl right of the cup (a second read as another stream)
    cv.curve([(852, 698), (826, 646), (872, 598), (846, 546)], 11, WHITE)
    # other arm: bent, sleeve at shoulder, paw flat on the counter
    cv.line(296, 606, 288, 696, 76, INK)
    cv.line(296, 606, 288, 696, 62, CREAM)
    cv.line(288, 696, 404, 730, 60, INK)
    cv.line(288, 696, 404, 730, 47, ORANGE)
    cv.line(306, 702, 330, 710, 52, CREAM)  # cuff
    cv.ellipse(448, 738, 52, 34, INK)
    cv.ellipse(448, 736, 45, 28, CREAM)
    for i in range(3):
        cv.line(424 + i * 22, 718, 424 + i * 22, 742, 6, ORANGE_D)

    # scattered beans on counter
    for bx, by, ang in ((330, 806, 0.4), (392, 830, -0.7), (958, 838, 0.9),
                        (262, 852, 1.2), (884, 952, -0.3)):
        bean(cv, bx, by, ang)
    # sparkles near the pour
    for sx, sy, s in ((828, 452, 20), (560, 420, 15), (884, 620, 16)):
        cv.poly([(sx, sy - s), (sx + s // 3, sy - s // 3), (sx + s, sy),
                 (sx + s // 3, sy + s // 3), (sx, sy + s),
                 (sx - s // 3, sy + s // 3), (sx - s, sy),
                 (sx - s // 3, sy - s // 3)], YELLOW)


def write_png(path, cv):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas()
    draw(cv)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, cv)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()

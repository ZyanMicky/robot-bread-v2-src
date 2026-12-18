#!/usr/bin/env python3
"""TA-DA! The Droopiest Loaf.

A tiny flour-dusted kitchen robot presents a giant lopsided sourdough
whose right side droops over the board like it is melting with pride.
Pure Python stdlib, deterministic, renders 1024x1024 PNG.
Supersampled 2x internally for smooth comic outlines.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024 * SS

INK = (74, 44, 32)
CREAM = (255, 248, 231)
PAPER = (255, 241, 214)
MINT = (116, 199, 177)
MINT_D = (72, 158, 140)
PEACH = (255, 150, 118)
PEACH_D = (238, 111, 82)
RED = (232, 84, 74)
RED_D = (196, 58, 52)
WOOD = (166, 102, 58)
WOOD_D = (128, 74, 40)
CRUST = (205, 122, 47)
CRUST_D = (162, 82, 32)
CRUST_L = (238, 172, 92)
SCORE = (255, 228, 172)
TEAL_FACE = (38, 74, 78)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(p)
            for i in range(n):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def line(self, a, b, w, color):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln * w / 2, dx / ln * w / 2
        self.polygon([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny),
                      (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], color)
        self.circle(a[0], a[1], w / 2, color)
        self.circle(b[0], b[1], w / 2, color)

    def polyline(self, pts, w, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, w, color)

    def bez(self, p0, p1, p2, p3, n=28):
        out = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                        3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] +
                        3 * u * t * t * p2[1] + t**3 * p3[1]))
        return out

    def curve(self, p0, p1, p2, p3, w, color):
        self.polyline(self.bez(p0, p1, p2, p3), w, color)

    def arc(self, cx, cy, rx, ry, a0, a1, w, color):
        pts = []
        for i in range(33):
            a = math.radians(a0 + (a1 - a0) * i / 32)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, w, color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * math.cos(a) - y * math.sin(a),
                        cy + x * math.sin(a) + y * math.cos(a)))
        self.polygon(pts, color)

    def rot_rect(self, cx, cy, w, h, deg, color):
        a = math.radians(deg)
        pts = []
        for x, y in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
            pts.append((cx + x * math.cos(a) - y * math.sin(a),
                        cy + x * math.sin(a) + y * math.cos(a)))
        self.polygon(pts, color)

    def sparkle(self, cx, cy, r, color):
        self.polygon([(cx, cy - r), (cx + r * .22, cy - r * .22),
                      (cx + r, cy), (cx + r * .22, cy + r * .22),
                      (cx, cy + r), (cx - r * .22, cy + r * .22),
                      (cx - r, cy), (cx - r * .22, cy - r * .22)], color)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# Stroke font for TA-DA! / DING (unit box, y down)
GLYPHS = {
    'T': [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    'A': [[(0, 1), (.5, 0), (1, 1)], [(.22, .62), (.78, .62)]],
    '-': [[(.1, .5), (.9, .5)]],
    '!': [[(.5, 0), (.5, .68)]],
    'D': [[(0, 0), (0, 1)], [(0, 0), (.55, 0), (.95, .3), (.95, .7),
                             (.55, 1), (0, 1)]],
    'I': [[(.5, 0), (.5, 1)], [(.15, 0), (.85, 0)], [(.15, 1), (.85, 1)]],
    'N': [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    'G': [[(.95, .25), (.6, 0), (.2, .08), (0, .45), (.15, .9),
           (.55, 1), (.95, .85), (.95, .55), (.55, .55)]],
}


def draw_text(c, text, x, y, size, w, color):
    cx = x
    for ch in text:
        if ch == '!':
            c.line((cx + size * .3, y), (cx + size * .3, y + size * .66), w, color)
            c.circle(cx + size * .3, y + size * .92, w * .72, color)
            cx += size * .62
            continue
        for stroke in GLYPHS[ch]:
            c.polyline([(cx + px * size * .78, y + py * size)
                        for px, py in stroke], w, color)
        cx += size * .95
    return cx - x


def outlined_ellipse(c, cx, cy, rx, ry, fill, ow=7):
    c.ellipse(cx, cy, rx + ow, ry + ow, INK)
    c.ellipse(cx, cy, rx, ry, fill)


def draw():
    c = Canvas()
    # --- background: mint to peach, big warm sun disc ---
    top, mid, bot = (159, 222, 196), (219, 242, 210), (255, 203, 160)
    for yy in range(1024):
        t = yy / 1023
        col = lerp(top, mid, t * 2) if t < .5 else lerp(mid, bot, (t - .5) * 2)
        c.rect(0, yy, 1024, 1, col)
    c.circle(512, 455, 378, (255, 226, 178))
    c.circle(512, 455, 352, (255, 243, 205))
    # faint wall dots
    for gx in range(70, 1000, 118):
        for gy in range(64, 780, 118):
            if math.hypot(gx - 512, gy - 455) > 395:
                c.circle(gx, gy, 7, (255, 255, 255))
    # bunting across the top corners
    for sx, ex, sag in ((0, 430, 92), (594, 1024, 92)):
        pts = c.bez((sx, -6), (sx + (ex - sx) * .3, sag),
                    (sx + (ex - sx) * .7, sag), (ex, -6))
        c.polyline(pts, 5, INK)
        cols = [PEACH, MINT, RED, (255, 205, 92)]
        for i in range(1, 8):
            px, py = pts[i * 3]
            c.polygon([(px - 24, py), (px + 24, py + 4), (px, py + 52)],
                      cols[i % 4])

    # --- counter ---
    c.rect(0, 838, 1024, 186, (196, 124, 74))
    c.rect(0, 838, 1024, 26, (222, 152, 92))
    c.line((0, 838), (1024, 838), 8, INK)
    for x in (170, 512, 854):
        c.line((x, 890), (x, 1010), 6, WOOD_D)
    # soft stepped shadow under robot
    for rx, ry, col in ((400, 58, (214, 150, 96)), (350, 48, (202, 136, 84)),
                        (295, 38, (190, 122, 74))):
        c.ellipse(512, 918, rx, ry, col)

    # --- recipe card, left, leaning on the counter ---
    c.rot_rect(132, 668, 196, 252, -7, INK)
    c.rot_rect(132, 668, 182, 238, -7, PAPER)
    c.circle(132, 562, 15, RED)
    c.circle(132, 562, 15 - 6, PEACH)
    # card title lines + little loaf doodle + ticks
    for i, (yy, ln) in enumerate(((600, 118), (632, 138), (664, 96))):
        c.line((72, yy + 10), (72 + ln, yy - 6), 9,
               PEACH_D if i == 0 else (176, 150, 122))
    c.ellipse(132, 738, 58, 34, INK)
    c.ellipse(132, 736, 52, 29, CRUST_L)
    c.line((102, 724), (128, 712), 8, SCORE)
    c.line((132, 720), (158, 708), 8, SCORE)
    for yy in (688, 728, 768):
        c.polyline([(196, yy), (208, yy + 12), (228, yy - 14)], 8, MINT_D)

    # --- ringing kitchen timer, right on the counter ---
    for a0, a1 in ((205, 255), (285, 335)):
        c.arc(852, 812, 112, 112, a0, a1, 10, PEACH_D)
    c.line((806, 884), (788, 922), 14, INK)
    c.line((898, 884), (916, 922), 14, INK)
    c.ellipse(852, 742, 52, 30, INK)
    c.ellipse(852, 738, 46, 25, (255, 205, 92))
    c.circle(852, 706, 13, INK)
    c.circle(852, 706, 8, RED)
    outlined_ellipse(c, 852, 822, 82, 82, CREAM, 8)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        c.line((852 + 62 * math.cos(a), 822 + 62 * math.sin(a)),
               (852 + 72 * math.cos(a), 822 + 72 * math.sin(a)), 6, INK)
    c.line((852, 822), (852, 764), 11, RED_D)      # minute hand: done!
    c.line((852, 822), (896, 846), 11, INK)
    c.circle(852, 822, 11, INK)
    draw_text(c, "DING!", 742, 640, 44, 11, INK)
    draw_text(c, "DING!", 742, 640, 44, 6, PEACH_D)

    # --- robot arms (behind board), raised in triumph ---
    for sgn in (-1, 1):
        sh = (512 + sgn * 138, 692)
        el = (512 + sgn * 252, 540)
        wr = (512 + sgn * 318, 428)
        c.polyline([sh, el, wr], 62, INK)
        c.polyline([sh, el, wr], 46, MINT)
        c.circle(el[0], el[1], 30, INK)
        c.circle(el[0], el[1], 23, MINT_D)
        c.circle(el[0], el[1], 9, CREAM)

    # --- robot legs + boots ---
    for sgn in (-1, 1):
        c.line((512 + sgn * 78, 806), (512 + sgn * 96, 876), 52, INK)
        c.line((512 + sgn * 78, 806), (512 + sgn * 96, 876), 38, MINT_D)
        c.rrect(512 + sgn * 96 - 58, 862, 128, 46, 22, INK)
        c.rrect(512 + sgn * 96 - 50, 868, 112, 34, 17, RED)

    # --- robot body: mint enamel + cream apron ---
    c.rrect(352, 644, 320, 204, 70, INK)
    c.rrect(362, 654, 300, 184, 62, MINT)
    c.ellipse(512, 684, 128, 38, (152, 222, 200))     # chest light
    # apron
    c.polygon([(430, 684), (594, 684), (626, 838), (398, 838)], INK)
    c.polygon([(440, 694), (584, 694), (614, 828), (410, 828)], CREAM)
    c.line((452, 684), (480, 648), 16, PEACH_D)       # apron straps
    c.line((572, 684), (544, 648), 16, PEACH_D)
    c.rrect(462, 762, 100, 58, 14, INK)               # pocket
    c.rrect(470, 770, 84, 42, 10, PAPER)
    c.line((470, 784), (554, 784), 7, PEACH)
    # heart badge on the apron chest
    c.circle(498, 722, 15, RED)
    c.circle(526, 722, 15, RED)
    c.polygon([(485, 728), (539, 728), (512, 760)], RED)
    c.circle(496, 716, 5, (255, 170, 150))
    # flour handprint low on the apron, clear of the heart
    c.ellipse(578, 796, 17, 20, WHITE)
    for dx, dy in ((-17, -22), (-6, -29), (6, -29), (17, -20)):
        c.ellipse(578 + dx, 796 + dy, 6, 11, WHITE)

    # --- head: big, earnest, looking up at its loaf ---
    for sgn in (-1, 1):                                # ear dials
        c.circle(512 + sgn * 196, 562, 42, INK)
        c.circle(512 + sgn * 196, 562, 33, PEACH)
        c.circle(512 + sgn * 196, 562, 15, CREAM)
        c.line((512 + sgn * 196, 562), (512 + sgn * 196 + 12, 546), 7, INK)
    c.rrect(330, 442, 364, 238, 92, INK)
    c.rrect(342, 454, 340, 214, 82, CREAM)
    c.rrect(376, 482, 272, 162, 70, TEAL_FACE)         # face screen
    c.ellipse(512, 506, 118, 28, (62, 104, 108))       # screen sheen
    # eyes: huge, pupils up toward the loaf
    for sgn in (-1, 1):
        ex = 512 + sgn * 66
        c.ellipse(ex, 556, 37, 44, WHITE)
        c.ellipse(ex, 536, 21, 26, INK)
        c.circle(ex - 8, 524, 8, WHITE)
        c.circle(ex + 9, 544, 4, WHITE)
        c.arc(ex, 498, 40, 20, 200, 340, 10, (150, 240, 220))  # raised brow
    # open proud smile with tongue
    c.polygon(c.bez((464, 598), (488, 642), (536, 642), (560, 598)) +
              [(546, 590), (478, 590)], INK)
    c.ellipse(512, 624, 29, 15, (255, 120, 130))
    for sgn in (-1, 1):                                # blush
        c.ellipse(512 + sgn * 112, 602, 26, 15, PEACH)
    # flour dust on the head shell
    for cx, cy, rx, ry in ((392, 474, 32, 14), (636, 486, 26, 13),
                           (356, 562, 15, 28), (668, 600, 14, 24)):
        c.ellipse(cx, cy, rx, ry, WHITE)

    # --- board + parchment (thick, clearly a serving board) ---
    c.rrect(122, 374, 780, 60, 26, INK)
    c.rrect(132, 382, 760, 44, 20, WOOD)
    c.line((168, 404), (856, 404), 6, WOOD_D)
    c.circle(176, 404, 7, WOOD_D)
    c.circle(848, 404, 7, WOOD_D)
    parch = [(206, 392), (232, 352), (420, 364), (640, 352), (806, 362),
             (834, 392), (782, 404), (700, 392), (560, 404), (420, 392),
             (300, 404), (238, 400)]
    c.polygon([(x, y + 7) for x, y in parch], INK)
    c.polygon(parch, PAPER)
    c.polygon([(206, 392), (232, 352), (288, 370), (256, 400)], (238, 214, 176))
    c.polygon([(834, 392), (806, 362), (764, 378), (786, 402)], (238, 214, 176))

    # --- THE LOAF: tall proud dome, right side drooping off the board ---
    loaf = []
    loaf += c.bez((252, 366), (238, 252), (300, 140), (438, 104))
    loaf += c.bez((438, 104), (570, 74), (706, 140), (768, 248))
    loaf += c.bez((768, 248), (822, 338), (828, 440), (784, 496))   # droop out
    loaf += c.bez((784, 496), (752, 534), (692, 524), (680, 470))   # drip tip
    loaf += c.bez((680, 470), (668, 418), (702, 384), (658, 362))   # droop in
    loaf += c.bez((658, 362), (540, 388), (360, 390), (252, 366))
    c.polygon([(x, y + 10) for x, y in loaf], INK)
    c.polygon(loaf, CRUST)
    # crust shading: dark base band, light dome, droop sheen
    shade = []
    shade += c.bez((252, 366), (330, 316), (540, 322), (658, 362))
    shade += c.bez((658, 362), (540, 388), (360, 390), (252, 366))
    c.polygon(shade, CRUST_D)
    c.rot_ellipse(446, 172, 164, 58, -14, CRUST_L)
    c.rot_ellipse(756, 392, 34, 88, 10, CRUST_L)
    c.rot_ellipse(742, 452, 20, 44, 8, SCORE)
    # sourdough scoring: pointed leaf-shaped slashes with a dark lip
    for cx, cy, deg in ((348, 232, -42), (466, 176, -34), (588, 188, -18)):
        a = math.radians(deg)
        for dy, col, wid in ((9, CRUST_D, 17), (0, SCORE, 14)):
            leaf = []
            for i in range(17):
                t = i / 16
                along, across = (t - .5) * 108, math.sin(t * math.pi) * wid
                leaf.append((cx + along * math.cos(a) - across * math.sin(a),
                             cy + dy + along * math.sin(a) + across * math.cos(a)))
            for i in range(16, -1, -1):
                t = i / 16
                along, across = (t - .5) * 108, -math.sin(t * math.pi) * wid
                leaf.append((cx + along * math.cos(a) - across * math.sin(a),
                             cy + dy + along * math.sin(a) + across * math.cos(a)))
            c.polygon(leaf, col)
    # flour dusting: tiny pale speckles on the crust
    for cx, cy in ((392, 138), (560, 116), (296, 302), (696, 238),
                   (430, 262), (640, 286)):
        for dx, dy, r in ((0, 0, 7), (15, 4, 5), (-14, 5, 5)):
            c.ellipse(cx + dx, cy + dy, r, r * .6, (255, 240, 214))
    for cx, cy in ((352, 286), (486, 262), (612, 268), (712, 330),
                   (420, 322), (560, 318)):
        c.circle(cx, cy, 8, CRUST_D)
    # a drip about to fall from the droop
    c.polygon([(742, 512), (762, 512), (752, 552)], INK)
    c.polygon([(746, 514), (758, 514), (752, 544)], CRUST_L)
    c.circle(752, 566, 9, CRUST_L)

    # --- oven mitts gripping the board ends (over the droop) ---
    for sgn in (-1, 1):
        mx, my = 512 + sgn * 338, 396
        c.rot_ellipse(mx, my, 58, 72, sgn * -18, INK)
        c.rot_ellipse(mx, my, 49, 63, sgn * -18, RED)
        c.rot_ellipse(mx - sgn * 44, my + 26, 24, 38, sgn * 38, INK)
        c.rot_ellipse(mx - sgn * 44, my + 26, 17, 31, sgn * 38, RED)
        for i in (-1, 0, 1):                           # subtle mitt checks
            c.line((mx + i * 26 - 6, my - 48), (mx + i * 26 + 6, my + 48),
                   5, (244, 128, 112))
            c.line((mx - 40, my + i * 30), (mx + 40, my + i * 30 - 8),
                   5, (244, 128, 112))
        c.rrect(mx - 40, my + 52, 80, 30, 12, INK)      # cuff
        c.rrect(mx - 33, my + 58, 66, 19, 9, CREAM)
        c.ellipse(mx - sgn * 14, my - 34, 20, 13, WHITE)  # flour on mitt

    # --- steam curls + sparkles + flour puffs ---
    for x0, ph in ((372, 0.0), (512, 2.1), (640, 4.0)):
        pts = [(x0 + 17 * math.sin(i / 30 * 5.2 + ph), 86 - i * 2.1)
               for i in range(31)]
        c.polyline(pts, 13, WHITE)
    for cx, cy, r in ((196, 210, 30), (852, 196, 34), (902, 420, 24),
                      (128, 420, 22), (700, 66, 22)):
        c.sparkle(cx, cy, r, (255, 190, 72))
        c.sparkle(cx, cy, r * .45, WHITE)
    for cx, cy, r in ((252, 470, 24), (292, 492, 16), (770, 560, 18)):
        c.ellipse(cx, cy, r, r * .55, WHITE)
    # scattered flour + wheat sprig on the counter
    for cx, cy in ((300, 892), (640, 900), (430, 908), (760, 884)):
        c.ellipse(cx, cy, 26, 8, (255, 246, 226))
    # little flour pile with a scoop, left of the boots
    c.ellipse(306, 902, 52, 20, WHITE)
    c.ellipse(306, 890, 34, 17, WHITE)

    # --- TA-DA! burst, top-left ---
    burst = []
    for i in range(28):
        a = 2 * math.pi * i / 28
        r = 150 if i % 2 == 0 else 112
        burst.append((176 + r * 1.18 * math.cos(a), 128 + r * .72 * math.sin(a)))
    c.polygon([(x, y + 8) for x, y in burst], INK)
    c.polygon(burst, (255, 205, 92))
    draw_text(c, "TA-DA!", 52, 92, 72, 21, INK)
    draw_text(c, "TA-DA!", 52, 92, 72, 12, WHITE)
    return c


def png_bytes(c):
    # box-downscale SS x SS -> 1024x1024
    out = bytearray(1024 * 1024 * 3)
    src, div = c.buf, SS * SS
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            o = (y * 1024 + x) * 3
            out[o], out[o + 1], out[o + 2] = r // div, g // div, b // div
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)
    print("entry.png", len(data), "bytes")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""news-image-20261206 v1: draws a newspaper front page summing up the world
news of Sunday 6 December 2026 (as reported by 10:00 Beijing time) into a
1024x1024 PNG. Standard library only, deterministic, no network, no fonts,
no external assets: own 5x7 bitmap font, own PNG encoder, icons drawn
with code. Every story panel is labelled with its category, source and
date (all stories 6 Dec 2026 unless the README notes otherwise)."""

import math
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 234)
CARD = (255, 253, 247)
INK = (20, 33, 61)
ACCENT = (178, 52, 40)
GOLD = (176, 141, 45)
MUTED = (96, 96, 90)
RULE = (20, 33, 61)
LIGHT = (226, 220, 205)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 bits. Uppercase + digits + punctuation only;
# all text is uppercased before drawing.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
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
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "01010", "11111", "01010"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "·": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
}

OVERFLOWS = []


def text_width(s, scale):
    return len(s) * (5 * scale + scale) - scale if s else 0


def wrap_text(s, max_w, scale):
    """Greedy word wrap. Returns list of lines; records OVERFLOW if a word
    alone is wider than max_w."""
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            if text_width(w, scale) > max_w:
                OVERFLOWS.append("OVERFLOW word %r too wide (%d > %d)" % (w, text_width(w, scale), max_w))
                lines.append(w)
                cur = ""
            else:
                cur = w
    if cur:
        lines.append(cur)
    return lines

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, length, c, t=1):
        self.fill_rect(x, y, length, t, c)

    def vline(self, x, y, length, c, t=1):
        self.fill_rect(x, y, t, length, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c, t=2):
        for a in range(0, 360):
            rad = math.radians(a)
            for k in range(t):
                self.set(int(cx + (r - k) * math.cos(rad)), int(cy + (r - k) * math.sin(rad)), c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        # filled triangle via scanline
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts

        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)

        for y in range(ay, cy + 1):
            if y < by:
                xl = edge(ax, ay, bx, by, y)
                xr = edge(ax, ay, cx, cy, y)
            else:
                xl = edge(bx, by, cx, cy, y)
                xr = edge(ax, ay, cx, cy, y)
            if xl > xr:
                xl, xr = xr, xl
            for x in range(int(xl), int(xr) + 1):
                self.set(x, y, c)

    def draw_text(self, x, y, s, scale, c):
        s = s.upper()
        cx = x
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                OVERFLOWS.append("OVERFLOW missing glyph %r" % ch)
                cx += 5 * scale + scale
                continue
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale, scale, scale, c)
            cx += 5 * scale + scale
        return cx - x - scale if s else 0

    def draw_text_center(self, x, y, w, s, scale, c):
        tw = text_width(s.upper(), scale)
        self.draw_text(x + (w - tw) // 2, y, s, scale, c)


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- icons
# Each icon draws inside a box (x, y, s) with s ~ side length in px.

def icon_globe(cv, x, y, s, c):
    cx, cy, r = x + s // 2, y + s // 2, s // 2 - 2
    cv.ring(cx, cy, r, c, 2)
    cv.hline(cx - r, cy, 2 * r, c, 2)
    cv.vline(cx, cy - r, 2 * r, c, 2)
    cv.line(cx - r + 3, cy - r + 5, cx + r - 3, cy + r - 5, c)
    cv.line(cx - r + 3, cy + r - 5, cx + r - 3, cy - r + 5, c)


def icon_chart(cv, x, y, s, c):
    cv.hline(x + 2, y + s - 4, s - 4, c, 2)
    cv.vline(x + 2, y + 4, s - 8, c, 2)
    cv.line(x + 5, y + s - 10, x + s // 2 - 2, y + s // 2 + 2, c)
    cv.line(x + s // 2 - 2, y + s // 2 + 2, x + s - 8, y + 6, c)
    cv.line(x + s - 8, y + 6, x + s - 8, y + 12, c)
    cv.line(x + s - 8, y + 6, x + s - 14, y + 6, c)


def icon_gavel(cv, x, y, s, c):
    cv.line(x + 6, y + s - 6, x + s - 6, y + 6, c)
    cv.line(x + 6, y + s - 6, x + s - 6, y + 6, c)
    cv.fill_rect(x + s // 2 - 2, y + 4, s // 2, 8, c)
    cv.fill_rect(x + 4, y + s // 2 - 2, s // 2, 8, c)
    cv.hline(x + 4, y + s - 4, s - 8, c, 3)


def icon_trophy(cv, x, y, s, c):
    cv.fill_rect(x + s // 2 - 5, y + 4, 10, 14, c)
    cv.line(x + s // 2 - 5, y + 6, x + 4, y + 12, c)
    cv.line(x + s // 2 + 5, y + 6, x + s - 4, y + 12, c)
    cv.fill_rect(x + s // 2 - 2, y + 18, 4, 6, c)
    cv.fill_rect(x + s // 2 - 8, y + 24, 16, 4, c)


def icon_flask(cv, x, y, s, c):
    cv.vline(x + s // 2 - 3, y + 4, 10, c, 3)
    cv.vline(x + s // 2 + 1, y + 4, 10, c, 3)
    cv.line(x + s // 2 - 3, y + 14, x + 6, y + s - 6, c)
    cv.line(x + s // 2 + 3, y + 14, x + s - 6, y + s - 6, c)
    cv.hline(x + 6, y + s - 6, s - 12, c, 2)
    cv.hline(x + s // 2 - 6, y + s - 12, 12, c, 3)


def icon_cloud(cv, x, y, s, c):
    cv.disc(x + s // 3, y + s // 2, s // 5, c)
    cv.disc(x + s // 2, y + s // 3, s // 4, c)
    cv.disc(x + 2 * s // 3, y + s // 2, s // 5, c)
    cv.fill_rect(x + s // 4, y + s // 2, s // 2, s // 5, c)
    cv.line(x + s // 3, y + 3 * s // 4, x + s // 3 - 2, y + s - 4, c)
    cv.line(x + s // 2, y + 3 * s // 4, x + s // 2, y + s - 4, c)
    cv.line(x + 2 * s // 3, y + 3 * s // 4, x + 2 * s // 3 + 2, y + s - 4, c)


def icon_bolt(cv, x, y, s, c):
    cv.triangle(x + s // 2 + 2, y + 2, x + s // 4, y + s // 2, x + s // 2 - 1, y + s // 2, c)
    cv.triangle(x + s // 2 - 1, y + s // 2, x + 3 * s // 4, y + s - 2, x + s // 2 - 4, y + s // 2 + 2, c)


def icon_ball(cv, x, y, s, c):
    cx, cy, r = x + s // 2, y + s // 2, s // 2 - 2
    cv.ring(cx, cy, r, c, 2)
    cv.line(cx, cy - r, cx, cy + r, c)
    cv.line(cx - r, cy, cx + r, cy, c)
    cv.line(cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4, c)


def icon_chess(cv, x, y, s, c):
    cell = s // 4
    for r in range(4):
        for col in range(4):
            if (r + col) % 2 == 0:
                cv.fill_rect(x + col * cell, y + r * cell, cell, cell, c)


def icon_building(cv, x, y, s, c):
    cv.fill_rect(x + 4, y + 6, s - 8, s - 10, c)
    cv.triangle(x + 2, y + 8, x + s // 2, y + 1, x + s - 2, y + 8, c)
    for col in range(3):
        cv.fill_rect(x + 8 + col * (s // 4), y + 12, s // 8, s // 3, PAPER)
    cv.fill_rect(x + s // 2 - 3, y + s - 10, 6, 6, PAPER)


def icon_heart(cv, x, y, s, c):
    cv.disc(x + s // 3, y + s // 3, s // 5, c)
    cv.disc(x + 2 * s // 3, y + s // 3, s // 5, c)
    cv.triangle(x + s // 6, y + s // 3, x + 5 * s // 6, y + s // 3, x + s // 2, y + s - 3, c)


def icon_burst(cv, x, y, s, c):
    cx, cy = x + s // 2, y + s // 2
    for k in range(8):
        a = math.radians(k * 45)
        x2 = int(cx + (s // 2 - 2) * math.cos(a))
        y2 = int(cy + (s // 2 - 2) * math.sin(a))
        cv.line(cx, cy, x2, y2, c)
    cv.disc(cx, cy, s // 6, c)


def icon_book(cv, x, y, s, c):
    cv.fill_rect(x + 4, y + 6, s - 8, s - 12, c)
    cv.vline(x + s // 2, y + 6, s - 12, PAPER, 2)
    cv.hline(x + 8, y + 12, s // 4, PAPER, 2)
    cv.hline(x + s // 2 + 4, y + 12, s // 4, PAPER, 2)
    cv.hline(x + 8, y + 18, s // 4, PAPER, 2)
    cv.hline(x + s // 2 + 4, y + 18, s // 4, PAPER, 2)


def icon_flag(cv, x, y, s, c):
    cv.vline(x + 6, y + 4, s - 6, c, 3)
    cv.triangle(x + 9, y + 4, x + s - 4, y + 10, x + 9, y + 16, c)


def icon_rocket(cv, x, y, s, c):
    cv.triangle(x + s // 2 - 6, y + s // 2, x + s // 2, y + 2, x + s // 2 + 6, y + s // 2, c)
    cv.fill_rect(x + s // 2 - 6, y + s // 2, 12, s // 3, c)
    cv.triangle(x + s // 2 - 10, y + s // 2 + 4, x + s // 2 - 6, y + s // 2 + 4, x + s // 2 - 6, y + s - 6, c)
    cv.triangle(x + s // 2 + 10, y + s // 2 + 4, x + s // 2 + 6, y + s // 2 + 4, x + s // 2 + 6, y + s - 6, c)
    cv.triangle(x + s // 2 - 3, y + s - 8, x + s // 2 + 3, y + s - 8, x + s // 2, y + s - 2, ACCENT)


ICONS = {
    "globe": icon_globe, "chart": icon_chart, "gavel": icon_gavel,
    "trophy": icon_trophy, "flask": icon_flask, "cloud": icon_cloud,
    "bolt": icon_bolt, "ball": icon_ball, "chess": icon_chess,
    "building": icon_building, "heart": icon_heart, "burst": icon_burst,
    "book": icon_book, "flag": icon_flag, "rocket": icon_rocket,
}

# ---------------------------------------------------------------- stories
# (category, icon, headline, summary, source) — every fact verified from
# news reported on Sunday 6 December 2026, as of 10:00 Beijing time.
# The label drawn on each panel is "CATEGORY · SOURCE · 6 DEC".
LEADS = [
    ("CONFLICT", "bolt",
     "F-16 DOWN OVER HORMUZ",
     "US jet lost near Iran; pilot rescued by drone boat, in good shape.",
     "WSJ"),
    ("CONFLICT", "burst",
     "FIVE TANKERS ABLAZE",
     "Iran says five tankers hit by blasts in Strait of Hormuz.",
     "AL JAZEERA"),
    ("MARKETS", "chart",
     "BITCOIN SINKS TO $43,000",
     "Crypto rout deepens; bitcoin near $43,000, down 25% in five days.",
     "FINNHUB"),
]

STORIES = [
    ("UNITED STATES", "flag", "TRUMP DEFENDS IRAN WAR",
     "At Reagan Library, Trump hails revival and seeks $1.5tn military budget.",
     "AP"),
    ("CONFLICT", "burst", "RIYADH MISSILE DOWNED",
     "Saudi-led coalition downs Houthi missile aimed at Riyadh region.",
     "REUTERS"),
    ("CONFLICT", "gavel", "REKO DIQ: 8 HOSTAGES DEAD",
     "All seven attackers killed; 1,000-plus rescued at Barrick mine.",
     "DAWN"),
    ("UNITED STATES", "gavel", "ICE AGENT SHOOTS MAN",
     "Honduran man critically hurt in San Antonio; accounts conflict.",
     "WSJ"),
    ("MIDEAST", "cloud", "GAZA CAMPS FLOOD",
     "Rains flood tents of 1.4m displaced; meningitis cases quadruple.",
     "AP"),
    ("DISASTER", "bolt", "TUNNEL FIRE KILLS 26",
     "Truck blaze traps bus in Fujian tunnel; driver held.",
     "AFP"),
    ("AFRICA", "flag", "GAMBIA AWAITS RESULT",
     "Barrow leads early counts in bid for third term; results due today.",
     "AFP"),
    ("AMERICAS", "heart", "LULA HAS LESION REMOVED",
     "Brazil president, 81, has cancerous skin lesion cut from arm.",
     "AFP"),
    ("UNITED STATES", "building", "WALTZ IS PRESS SECRETARY",
     "Trump names UN envoy Mike Waltz as next White House press secretary.",
     "AP"),
    ("UNITED STATES", "trophy", "TRUMP PARDONS JOE LOUIS",
     "Boxing legend pardoned over tax issues, 45 years after death.",
     "AP"),
    ("UNITED STATES", "gavel", "TRUMP HAILS HASAN DEATH",
     "President calls Fort Hood firing-squad execution an act of justice.",
     "LOKMAT"),
    ("MIDEAST", "burst", "IRAN: US BASES TARGETS",
     "Tehran warns US bases are legitimate targets as tensions rise.",
     "REUTERS"),
    ("DIPLOMACY", "globe", "IRAN, SAUDI MEET IN DOHA",
     "Foreign ministers talk as Houthi-Saudi fighting intensifies.",
     "GULF NEWS"),
    ("MIDEAST", "flag", "HOUTHIS THREATEN RIYADH",
     "Rebels vow to hit Faisaliah Tower and Aramco HQ if Sanaa struck.",
     "GULF NEWS"),
    ("DIPLOMACY", "globe", "PAKISTAN OFFERS TALKS",
     "Islamabad offers to host Iran-US talks as Gulf war rages.",
     "KHALEEJ TIMES"),
    ("MARKETS", "chart", "JAPAN EYES $18.8BN AID",
     "Tokyo weighs household support of up to $18.8bn a year.",
     "REUTERS"),
    ("TECH", "flask", "CHINA HACKERS USED AI",
     "Beijing-linked hackers used AI to breach US agencies, Reuters reports.",
     "REUTERS"),
    ("TECH", "flask", "FBI WARNS ON AI HACKERS",
     "FBI: hackers use AI to automate cyberattacks on US targets.",
     "LOKMAT"),
    ("TECH", "chart", "NVIDIA ADMITS FAILURES",
     "Chip giant admits control failures as Trump defends chief Huang.",
     "MANILA TIMES"),
    ("EUROPE", "globe", "PUTIN TO SKIP G20",
     "Putin set to skip Trump-hosted G20 summit in Florida.",
     "AFP"),
    ("EUROPE", "globe", "ZELENSKY TALKS TO US",
     "Zelensky speaks to US envoys as Trump lashes out over war.",
     "MANILA TIMES"),
    ("AMERICAS", "building", "MAMDANI REASSURES ASIANS",
     "NYC mayor responds after subway death of chef Jacky Liang.",
     "LOKMAT"),
    ("UNITED STATES", "book", "NOBEL CHIEF OUSTED",
     "Trump says Nobel committee chief's exit proves award political.",
     "MANILA TIMES"),
    ("UNITED STATES", "building", "KENNEDY CENTER CAN CLOSE",
     "Judge lets Trump close centre, but not demolish it yet.",
     "MANILA TIMES"),
    ("UNITED STATES", "book", "NEW SCHOOL LUNCH RULES",
     "US proposes school lunch rules and ultraprocessed food definition.",
     "MANILA TIMES"),
    ("ASIA", "book", "HENNA GETS UNESCO NOD",
     "Henna listed as heritage; India's total rises to 17.",
     "DAILY JAGRAN"),
    ("ASIA", "globe", "MODI TO VISIT CANADA",
     "PM to visit Canada Dec 11-12 to seal major trade pact.",
     "LOKMAT"),
    ("ASIA", "trophy", "KL RAHUL IS ODI NO. 2",
     "Rahul named India ODI vice-captain for Sri Lanka series.",
     "DAILY JAGRAN"),
    ("SPORT", "chess", "GUKESH FACES MUST-WIN",
     "Game 10 today; champion trails Sindarov 3.5-5.5 in Geneva.",
     "THE HINDU"),
    ("SPORT", "ball", "CELTIC RETAKE TOP SPOT",
     "Five-star second half puts Celtic back on top in Scotland.",
     "MANILA TIMES"),
    ("SPORT", "ball", "ENGLAND BOOK WORLD CUP",
     "Lionesses reach Women's World Cup with big win over Ukraine.",
     "MANILA TIMES"),
    ("SPORT", "ball", "GHANA, S. AFRICA CLOSE IN",
     "Both edge nearer 2027 Women's World Cup after playoff wins.",
     "REUTERS"),
    ("WORLD", "globe", "UN CONDEMNS CHURCH ATTACKS",
     "Guterres condemns West Bank church attacks; Ebola vaccine trial starts.",
     "UN NEWS"),
    ("ASIA", "rocket", "VIETNAM RAIL RESCUE",
     "Vietnam rail rescue gets old friends back on track.",
     "MANILA TIMES"),
    ("WORLD", "heart", "CORGIS IN XMAS JUMPERS",
     "Corgis stroll London in jumpers honouring late Queen Elizabeth II.",
     "AP"),
    ("UNITED STATES", "gavel", "NYC TAX FIGHT",
     "Trump administration joins legal battle over NYC pied-a-terre tax.",
     "MANILA TIMES"),
    ("MIDEAST", "flag", "ISRAEL GOVT DEADLINE",
     "Dec 6 deadline looms for Israel's government; Eisenkot nears deal.",
     "AL JAZEERA"),
    ("AMERICAS", "globe", "META EYES BRAZIL VOTE",
     "Meta tells Brazil court it treats Lula, Bolsonaro equally.",
     "MANILA TIMES"),
    ("MIDEAST", "burst", "SAUDI ACCUSES HOUTHIS",
     "Riyadh accuses Houthis of port attack; more Mideast news.",
     "MANILA TIMES"),
    ("TECH", "flask", "UK PICKS QUANTINUUM",
     "UK taps Quantinuum to advance fault-tolerant quantum computing.",
     "MANILA TIMES"),
]

# ---------------------------------------------------------------- layout

def label(cat, source):
    return "%s · %s · 6 DEC" % (cat, source)


def draw_masthead(cv):
    cv.fill_rect(14, 10, W - 28, 4, ACCENT)
    cv.draw_text_center(0, 24, W, "THE WORLD IN ONE DAY", 5, INK)
    cv.draw_text_center(0, 66, W, "SUNDAY 6 DECEMBER 2026", 3, ACCENT)
    cv.draw_text_center(0, 94, W, "AS OF 6 DEC 2026 · 10:00 BEIJING TIME · 43 STORIES", 2, MUTED)
    cv.hline(14, 116, W - 28, RULE, 2)


def draw_lead(cv, x, y, w, h, cat, icon, headline, summary, source):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, LIGHT, 1)
    cv.fill_rect(x, y, w, 3, ACCENT)
    ICONS[icon](cv, x + w - 40, y + 6, 30, INK)
    lab = label(cat, source)
    if text_width(lab, 1) > w - 60:
        OVERFLOWS.append("OVERFLOW lead label %r too wide" % lab)
    cv.draw_text(x + 10, y + 14, lab, 1, ACCENT)
    lines = wrap_text(headline, w - 20, 3)
    if len(lines) > 3:
        OVERFLOWS.append("OVERFLOW lead headline %r -> %d lines" % (headline, len(lines)))
    yy = y + 36
    for ln in lines[:3]:
        cv.draw_text(x + 10, yy, ln, 3, INK)
        yy += 22
    slines = wrap_text(summary, w - 20, 2)
    if len(slines) > 3:
        OVERFLOWS.append("OVERFLOW lead summary %r -> %d lines" % (summary, len(slines)))
    yy = y + 108
    for ln in slines[:3]:
        cv.draw_text(x + 10, yy, ln, 2, MUTED)
        yy += 15


def draw_panel(cv, x, y, w, h, cat, icon, headline, summary, source):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, LIGHT, 1)
    lab = label(cat, source)
    if text_width(lab, 1) > w - 16:
        OVERFLOWS.append("OVERFLOW panel label %r too wide (%d > %d)" % (lab, text_width(lab, 1), w - 16))
    cv.draw_text(x + 8, y + 5, lab, 1, ACCENT)
    ICONS[icon](cv, x + 8, y + 18, 28, INK)
    lines = wrap_text(headline, w - 50, 2)
    if len(lines) > 2:
        OVERFLOWS.append("OVERFLOW headline %r -> %d lines" % (headline, len(lines)))
    yy = y + 16
    for ln in lines[:2]:
        cv.draw_text(x + 42, yy, ln, 2, INK)
        yy += 16
    slines = wrap_text(summary, w - 16, 1)
    if len(slines) > 2:
        OVERFLOWS.append("OVERFLOW summary %r -> %d lines" % (summary, len(slines)))
    yy = y + 48
    for ln in slines[:2]:
        cv.draw_text(x + 8, yy, ln, 1, MUTED)
        yy += 9


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    # section label
    cv.draw_text(14, 124, "TOP STORIES", 2, ACCENT)
    cv.hline(150, 130, W - 164, LIGHT, 2)
    # leads: 3 across
    lw = (W - 28 - 2 * 8) // 3
    ly = 142
    lh = 156
    for i, (cat, icon, head, summ, source) in enumerate(LEADS):
        draw_lead(cv, 14 + i * (lw + 8), ly, lw, lh, cat, icon, head, summ, source)
    # grid: 4 columns x 10 rows
    gw = (W - 28 - 3 * 8) // 4
    gh = 65
    gap = 3
    gy = 306
    for idx, (cat, icon, head, summ, source) in enumerate(STORIES):
        r, c = divmod(idx, 4)
        x = 14 + c * (gw + 8)
        y = gy + r * (gh + gap)
        draw_panel(cv, x, y, gw, gh, cat, icon, head, summ, source)
    # footer
    fy = gy + 10 * (gh + gap) + 6
    cv.draw_text_center(0, fy, W, "43 STORIES FROM SUNDAY 6 DECEMBER 2026", 1, INK)
    cv.draw_text_center(0, fy + 11, W, "SOURCES: WSJ, AL JAZEERA, FINNHUB, AP, REUTERS, AFP, DAWN, GULF NEWS, THE HINDU, UN NEWS", 1, MUTED)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = png_bytes(cv)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %d stories)" % (path, len(data), len(LEADS) + len(STORIES)))
    for msg in OVERFLOWS:
        print(msg)
    print("OVERFLOW count: %d" % len(OVERFLOWS))


if __name__ == "__main__":
    main()

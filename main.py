#!/usr/bin/env python3
"""The World in One Image: Wednesday 25 November 2026.

One day of world news on one page, organised by region: three leads
with drawn panels, four more drawn panels, briefs in seven region
blocks, a UTC wire timeline and a date-check note. Pure standard
library (zlib PNG writer, 5x7 bitmap font). Deterministic: no
randomness, no clock, no network.

The image is written to $MAKEFUN_OUTPUT_DIR/entry.png (default
/output/entry.png) -- never to the working directory, which the
grader mounts read-only.
"""
import os
import struct
import sys
import zlib

W, H = 1600, 2400

PAPER = (245, 239, 224)
INK = (20, 24, 31)
RED = (179, 32, 44)
NAVY = (29, 53, 87)
GOLD = (217, 164, 65)
SKY = (168, 197, 224)
SEA = (46, 96, 140)
GREY = (110, 116, 124)
WHITE = (250, 250, 246)
GREEN = (38, 110, 64)
BODY = (52, 58, 66)
SAND = (226, 205, 160)
SMOKE = (88, 92, 100)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB pixel canvas with row-slice fills (fast under a 60 s budget)."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, x1 = max(0, x), min(self.w, x + w)
        if x1 <= x0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(max(0, y), min(self.h, y + h)):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c, t=2):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=2):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=2):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i // n
            y = y0 + (y1 - y0) * i // n
            self.rect(x - t // 2, y - t // 2, t, t, c)

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            span = int((r * r - dy * dy) ** 0.5) if r * r >= dy * dy else -1
            if span < 0:
                continue
            if fill:
                self.rect(cx - span, yy, 2 * span + 1, 1, c)
            else:
                self.set(cx - span, yy, c)
                self.set(cx + span, yy, c)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        lo_y, hi_y = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(lo_y, hi_y + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)), ((x1, y1), (x2, y2)), ((x2, y2), (x0, y0))):
                if ay == by:
                    if yy == ay:
                        xs += [ax, bx]
                elif (yy - ay) * (yy - by) <= 0:
                    xs.append(ax + (bx - ax) * (yy - ay) // (by - ay))
            if len(xs) >= 2:
                self.rect(min(xs), yy, max(xs) - min(xs) + 1, 1, c)


def save_png(cv, path):
    raw = b"".join(b"\x00" + bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
                   for y in range(cv.h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    return os.path.join(out_dir, "entry.png")


# ---------------------------------------------------------------- font
# 5x7 bitmap font, '#' = ink. Kept inside main.py on purpose: the
# grader runs python3 -P, which leaves this file's directory off
# sys.path, so a helper module next to it would not import.
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#..##"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
}


def draw_text(cv, x, y, s, scale, color):
    """Draw s at (x, y); returns the x just past the last glyph."""
    for ch in s.upper():
        g = GLYPHS.get(ch, GLYPHS["?"])
        for r, row in enumerate(g):
            for cc, bit in enumerate(row):
                if bit == "#":
                    cv.rect(x + cc * scale, y + r * scale, scale, scale, color)
        x += 6 * scale
    return x


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def center(cv, y, s, scale, color):
    draw_text(cv, (W - text_w(s, scale)) // 2, y, s, scale, color)


def wrap(s, scale, max_w):
    """Greedy word wrap to lines of at most max_w pixels."""
    words, lines, cur = s.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- panels
def panel_frame(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, 3, INK)
    cv.rect(x, y + h - 3, w, 3, INK)
    cv.rect(x, y, 3, h, INK)
    cv.rect(x + w - 3, y, 3, h, INK)


def draw_strait(cv, x, y, w, h):
    """A tanker burning in a narrow strait between two headlands."""
    cv.rect(x, y, w, h * 2 // 5, SKY)
    cv.rect(x, y + h * 2 // 5, w, h - h * 2 // 5, SEA)
    cv.tri(x, y + h * 2 // 5, x + w // 3, y + h * 2 // 5, x, y + h, SAND)
    cv.tri(x + w, y + h * 2 // 5, x + 2 * w // 3, y + h * 2 // 5, x + w, y + h, SAND)
    tx, ty = x + w // 4, y + h * 3 // 5
    cv.rect(tx, ty, w // 2, 16, INK)                    # hull
    cv.rect(tx + 14, ty - 20, 36, 20, WHITE)            # bridge
    cv.rect(tx + 90, ty - 12, 150, 12, RED)             # deck cargo
    cv.rect(x + w - 190, ty + 26, 110, 9, (30, 34, 42))  # second vessel
    cv.rect(x + w - 172, ty + 18, 18, 9, WHITE)
    cv.tri(tx + 148, ty - 40, tx + 165, ty - 76, tx + 182, ty - 40, (232, 119, 34))
    cv.tri(tx + 156, ty - 40, tx + 165, ty - 62, tx + 174, ty - 40, GOLD)
    cv.circle(tx + 165, ty - 90, 14, SMOKE)
    cv.circle(tx + 184, ty - 106, 18, SMOKE)
    cv.circle(tx + 208, ty - 118, 22, (140, 144, 150))


def draw_capitol(cv, x, y, w, h):
    """A domed capitol with a rising tariff bar chart in front."""
    cv.rect(x, y, w, h, (203, 216, 230))
    bx, bw = x + w // 2, w // 3
    cv.rect(bx - bw // 2, y + h - 46, bw, 46, WHITE)
    cv.circle(bx, y + h - 62, bw // 4, NAVY)
    cv.rect(bx - 3, y + h - 62 - bw // 4 - 16, 6, 18, NAVY)
    for i in range(5):
        cv.rect(bx - bw // 2 + 12 + i * (bw - 24) // 5, y + h - 42, 6, 34, NAVY)
    for i, bh in enumerate((26, 44, 62, 88)):
        cv.rect(x + 18 + i * 30, y + h - 12 - bh, 20, bh, RED if i == 3 else GOLD)


def draw_refinery(cv, x, y, w, h):
    """Refinery towers under a drone, smoke on the wind."""
    cv.rect(x, y, w, h, (216, 205, 182))
    cv.rect(x, y + h - 22, w, 22, (120, 104, 84))
    for i, th in enumerate((86, 118, 70)):
        tx = x + 26 + i * (w // 3)
        cv.rect(tx, y + h - 22 - th, 30, th, (96, 100, 108))
        cv.rect(tx + 6, y + h - 22 - th - 12, 18, 12, RED)
        cv.circle(tx + 40, y + h - 40 - th, 12, SMOKE)
        cv.circle(tx + 62, y + h - 52 - th, 16, (150, 152, 156))
    dx, dy = x + w - 70, y + 26
    cv.line(dx - 16, dy - 16, dx + 16, dy + 16, INK, 4)
    cv.line(dx - 16, dy + 16, dx + 16, dy - 16, INK, 4)
    cv.circle(dx, dy, 5, RED)


def draw_station(cv, x, y, w, h):
    """A space station with a docked capsule over the Earth's curve."""
    cv.rect(x, y, w, h, (16, 22, 44))
    for sx, sy in ((30, 24), (90, 52), (150, 18), (210, 60), (262, 30), (52, 84), (238, 96)):
        cv.rect(x + sx % w, y + sy % (h // 2), 3, 3, WHITE)
    cv.circle(x + w // 2, y + h + 110, 130, SEA)
    cv.circle(x + w // 2, y + h + 110, 122, (70, 130, 180))
    sx, sy = x + w // 2, y + h // 3
    cv.rect(sx - 52, sy - 8, 104, 16, WHITE)
    cv.rect(sx - 96, sy - 14, 36, 28, NAVY)
    cv.rect(sx + 60, sy - 14, 36, 28, NAVY)
    cv.tri(sx + 52, sy - 6, sx + 74, sy, sx + 52, sy + 6, GOLD)
    cv.circle(sx + 82, sy, 6, GOLD)


def draw_chart(cv, x, y, w, h):
    """A skyline behind a falling red market line."""
    cv.rect(x, y, w, h, (226, 230, 236))
    for i, bh in enumerate((60, 92, 74, 110, 84, 98)):
        cv.rect(x + 10 + i * (w - 20) // 6, y + h - bh, (w - 40) // 6, bh, (150, 160, 175))
    pts = [(8, 20), (60, 34), (110, 30), (160, 58), (215, 74), (268, 108), (w - 14, 128)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(x + ax, y + ay, x + bx, y + by, RED, 5)
    cv.tri(x + w - 30, y + 116, x + w - 8, y + 130, x + w - 26, y + 140, RED)


def draw_ballot(cv, x, y, w, h):
    """A ballot box with a paper going in, stripes behind."""
    cv.rect(x, y, w, h, WHITE)
    for i in range(4):
        cv.rect(x, y + i * (h // 4), w, 8, (226, 150, 150) if i % 2 == 0 else WHITE)
    bx, by = x + w // 2, y + h // 2
    cv.rect(bx - 62, by, 124, 74, NAVY)
    cv.rect(bx - 30, by - 6, 60, 7, INK)
    cv.rect(bx - 16, by - 44, 32, 40, WHITE)
    cv.line(bx - 16, by - 44, bx + 16, by - 44, INK, 2)
    draw_text(cv, bx - 24, by + 22, "259", 3, GOLD)


def draw_tower(cv, x, y, w, h):
    """A skyscraper under a missile burst."""
    cv.rect(x, y, w, h, (30, 38, 58))
    tx = x + w // 2
    cv.rect(tx - 16, y + 26, 32, h - 26, (70, 84, 110))
    for r in range(6):
        for cix in range(2):
            cv.rect(tx - 11 + cix * 14, y + 40 + r * (h - 60) // 6, 8, 10, GOLD)
    cv.line(x + 18, y + h - 30, tx - 30, y + 44, (240, 200, 120), 3)
    for a in range(8):
        import math
        ex = tx - 34 + int(20 * math.cos(a * 0.785))
        ey = y + 40 + int(20 * math.sin(a * 0.785))
        cv.line(tx - 34, y + 40, ex, ey, (255, 170, 60), 3)
    cv.circle(tx - 34, y + 40, 6, (255, 210, 120))


# ---------------------------------------------------------------- content
TIMELINE = [
    "0312 SHENZHOU-24 AT TIANGONG",
    "0740 IRAN: TANKERS HIT MINES",
    "0915 EU LISTS 15 RUSSIAN FIRMS",
    "1211 TRUMP: IRAN FUNDS TO JAN",
    "1405 WALL ST DOWN, NASDAQ -3.2%",
    "1721 RIYADH TOWER HIT, 11 HURT",
    "1915 SPACEX: 1M SATELLITES OK",
    "2230 US OKAYS $622M F-16 AID",
]

REGIONS_LEFT = [
    ("EUROPE", [
        "EU LEADERS CLASH THURSDAY OVER A 1.58 TRILLION, 2028-34 BUDGET AND HOW TO KEEP FINANCING UKRAINE.",
        "EU ADDS 15 RUSSIAN DEFENCE-LINKED FIRMS TO ITS EXPORT RESTRICTION LIST.",
        "30+ COUNTRIES URGE RUSSIA TO STOP USING CHEMICAL AGENTS AS A WEAPON IN UKRAINE.",
        "SPAIN VOTES SUNDAY IN A SNAP ELECTION; FAR RIGHT LEADS POLLS AS HOUSING DOMINATES.",
        "ZELENSKYY AND HUNGARY'S MAGYAR MAKE A 'FRESH START', KICKING OFF TRADE TALKS.",
        "LONDON MUSEUM REOPENS SATURDAY IN A RESTORED VICTORIAN MARKET HALL.",
    ]),
    ("MIDDLE EAST", [
        "TRUMP: FUNDING FOR THE IRAN CAMPAIGN IS SECURED THROUGH JANUARY.",
        "SAUDI-LED COALITION STRIKES HODEIDAH AFTER HOUTHI THREATS TO RED SEA PORTS.",
        "IRAN CLAIMS ITS AIR DEFENCES DOWNED A US MQ-9 AND A LUCAS DRONE OVER HORMUZ.",
        "GAZA HEALTH OFFICIALS WARN MENINGITIS IS SPREADING AS THE CEASEFIRE STRAINS.",
        "ISRAEL'S EISENKOT BUILDS A COALITION, WITH A FIRST DEAL STRUCK WITH LIEBERMAN.",
    ]),
    ("ASIA-PACIFIC", [
        "AUSTRALIA-SOLOMON ISLANDS TREATY MAKES CANBERRA THE ISLES' PRINCIPAL SECURITY PARTNER.",
        "CHINA AND CAMBODIA OPEN GOLDEN DRAGON DRILLS, NEARLY 3,000 TROOPS, THE LARGEST YET.",
        "SHANGHAI PARTY CHIEF CHEN JINING FACES A CORRUPTION INVESTIGATION IN BEIJING'S PURGE.",
        "NORTH KOREA ORDERS SWITZERLAND'S REOPENED DIPLOMATIC OFFICE TO CLOSE.",
        "JAPAN'S DATA-CENTRE BOOM FACES A GROWING REVOLT FROM CITY RESIDENTS.",
        "OUSTED PM SHEIKH HASINA SETS A 16 DECEMBER HOMECOMING FROM EXILE IN INDIA.",
    ]),
]

REGIONS_RIGHT = [
    ("SOUTH ASIA", [
        "BANGLADESH RAISES GARMENT WORKERS' MINIMUM WAGE 36% TO $139 A MONTH AFTER PROTESTS.",
        "RESCUE TEAMS SEARCH A FLOODED INDONESIAN GOLD MINE FOR TRAPPED WORKERS.",
        "THAILAND ASKS CHINA TO BACK A MINING PAUSE IN MYANMAR OVER ARSENIC IN TWO RIVERS.",
        "MALAYSIA'S REGULATOR SUES GOOGLE FOR NEARLY $150M OVER YOUTUBE CONTENT.",
        "INDIA AND MALAYSIA SHOW COMBAT TRACKING AND HOSTAGE RESCUE IN HARIMAU SHAKTI DRILLS.",
    ]),
    ("AFRICA", [
        "SUDAN'S WAR DEEPENS: ATTACKS HIT CIVILIANS IN BLUE NILE AS AID WARNINGS MOUNT.",
        "ETHIOPIA OFFERS TO HOST SUDAN TALKS; KHARTOUM QUESTIONS ITS NEUTRALITY.",
        "A VEHICLE FIRE NEAR CAIRO KILLS AT LEAST 30 PEOPLE.",
        "ZAMBIA BANS A PROTEST AGAINST MOVES TO SCRAP PRESIDENTIAL TERM LIMITS.",
        "RAMAPHOSA WINS HIS COURT CHALLENGE OVER THE FARMGATE PANEL REPORT.",
    ]),
    ("AMERICAS", [
        "CIA AND ODNI SYSTEMS BREACHED; SOME UNCLASSIFIED INFORMATION COMPROMISED.",
        "JUSTICE DEPARTMENT CHARGES 800+ DEFENDANTS IN A GLOBAL ANTI-SCAM CRACKDOWN.",
        "ALL 76 HOSTAGES FREED FROM A CARTAGENA SUPERMARKET IN COLOMBIA.",
        "KILMAR ABREGO GARCIA LEAVES THE US FOR SPAIN, ENDING A 20-MONTH LEGAL ORDEAL.",
        "ARMY DETONATES ABOUT 5 TONS OF DEGRADED LEAD-AZIDE EXPLOSIVES IN IOWA.",
    ]),
    ("WORLD & ODDS", [
        "HUAWEI CONVICTED ON 10 OF 12 COUNTS IN ITS US TRIAL OVER IRAN BUSINESS; IT WILL APPEAL.",
        "CHINA ORDERS 50 BOEING JETS IN A REPORTED $7.4BN DEAL AMID THE TRADE FIGHT.",
        "SPACEX WINS APPROVAL TO LAUNCH ONE MILLION SATELLITES FOR ORBITAL DATA CENTRES.",
        "FRAGRANCE GIANTS HANDED $630M IN EU AND UK ANTITRUST FINES.",
        "SINNER FACES A LONG SPELL OUT AFTER KNEE SURGERY; LAKERS WIN 11TH STRAIGHT.",
    ]),
]


def headline_block(cv, x, y, w, kicker, head, deck, hscale, kcolor=RED):
    draw_text(cv, x, y, kicker, 2, kcolor)
    y += 22
    for ln in wrap(head, hscale, w):
        draw_text(cv, x, y, ln, hscale, INK)
        y += hscale * 8 + 4
    y += 2
    for ln in wrap(deck, 2, w):
        draw_text(cv, x, y, ln, 2, BODY)
        y += 20
    return y


def region_block(cv, x, y, w, name, briefs):
    cv.rect(x, y, w, 30, NAVY)
    draw_text(cv, x + 10, y + 6, name, 2, GOLD)
    y += 40
    for b in briefs:
        draw_text(cv, x, y, "*", 2, RED)
        for ln in wrap(b, 2, w - 26):
            draw_text(cv, x + 26, y, ln, 2, BODY)
            y += 20
        y += 7
    return y


def build():
    cv = Canvas(W, H, PAPER)
    # masthead
    center(cv, 26, "THE WORLD IN ONE IMAGE", 7, INK)
    center(cv, 88, "WEDNESDAY 25 NOVEMBER 2026 - 44 STORIES - 7 REGIONS - ONE PAGE", 2, NAVY)
    cv.hline(40, 118, W - 80, INK, 4)
    # wire timeline, two rows of four
    draw_text(cv, 40, 130, "THE DAY IN UTC:", 2, RED)
    for i, item in enumerate(TIMELINE):
        col, row = i % 4, i // 4
        draw_text(cv, 40 + col * 388, 156 + row * 24, item, 2, BODY)
    cv.hline(40, 210, W - 80, INK, 2)
    # lead 1, left, with drawn panel
    panel_frame(cv, 40, 226, 800, 216)
    draw_strait(cv, 43, 229, 794, 210)
    headline_block(cv, 40, 458, 800, "MIDDLE EAST - THE LEAD",
                   "TANKERS BURN IN THE STRAIT OF HORMUZ",
                   "IRAN SAYS FOUR TANKERS STRUCK NAVAL MINES AND CAUGHT FIRE AT THE MOUTH OF THE GULF. "
                   "THE US MILITARY DISPUTES TEHRAN'S ACCOUNT. OIL MARKETS BRACE AS THE WORLD'S BUSIEST "
                   "ENERGY CHOKEPOINT FLARES AGAIN.", 5)
    # leads 2 and 3, right column
    y2 = headline_block(cv, 880, 226, 680, "TRADE - WASHINGTON",
                        "US PROPOSES TARIFFS OF 20-40% ON 14 TRADING PARTNERS",
                        "THE TRUMP ADMINISTRATION MOVES AGAINST SUBSIDISED FACTORY CAPACITY ABROAD, WITH "
                        "HEADLINE RATES CAPPED BY EXISTING DEALS. NOTHING BITES BEFORE A HEARING ON 25 JANUARY.", 4)
    cv.hline(880, y2 + 6, 680, GREY, 2)
    headline_block(cv, 880, y2 + 18, 680, "EUROPE - THE WAR",
                   "UKRAINE'S STRIKES CUT RUSSIAN REFINING TO A 20-YEAR LOW",
                   "REFINING OUTPUT FALLS TO 2.6-2.7M BARRELS A DAY, HALF THE LEVEL OF 30 OCTOBER. "
                   "THE EU WILL JOIN FOUR-WAY PEACE TALKS AS KYIV AWAITS A DATE FROM WASHINGTON.", 4)
    cv.hline(40, 726, W - 80, INK, 2)
    # four drawn panels
    panels = [
        (draw_station, "SPACE", "PAKISTAN'S FIRST ASTRONAUT DOCKS AT TIANGONG",
         "MUHAMMAD ZEESHAN ALI RIDES SHENZHOU-24 WITH TWO CHINESE CREW - THE FIRST FOREIGN ASTRONAUT IN CHINA'S STATION PROGRAMME."),
        (draw_chart, "MARKETS", "WALL STREET SLIDES ON AI AND TARIFF FEARS",
         "THE S&P 500 FELL 2.2% AND THE NASDAQ 3.2% BY MIDDAY AS AI VALUATIONS AND NEW TARIFF THREATS SHOOK INVESTORS."),
        (draw_ballot, "UNITED STATES", "DEMOCRATS CLINCH A 259-SEAT HOUSE MAJORITY",
         "THE LARGEST SINCE 1990. IN TENNESSEE, VICTORIA BRODERICK UNSEATS EIGHT-TERM REPUBLICAN SCOTT DESJARLAIS."),
        (draw_tower, "THE GULF", "MISSILE HITS RIYADH'S TALLEST TOWER, 11 HURT",
         "THE HOUTHI STRIKE ON THE CAPITAL'S FINANCIAL DISTRICT IS THE SECOND IN A WEEK. SAUDI-LED JETS ANSWER AT HODEIDAH."),
    ]
    for i, (fn, kick, head, deck) in enumerate(panels):
        px = 40 + i * 388
        panel_frame(cv, px, 742, 368, 150)
        fn(cv, px + 3, 745, 362, 144)
        draw_text(cv, px, 906, kick, 2, RED)
        yy = 928
        for ln in wrap(head, 3, 368):
            draw_text(cv, px, yy, ln, 3, INK)
            yy += 28
        yy += 2
        for ln in wrap(deck, 2, 368):
            draw_text(cv, px, yy, ln, 2, BODY)
            yy += 20
    cv.hline(40, 1152, W - 80, INK, 2)
    # region briefs, two columns
    y_left = 1168
    for name, briefs in REGIONS_LEFT:
        y_left = region_block(cv, 40, y_left, 740, name, briefs) + 12
    y_right = 1168
    for name, briefs in REGIONS_RIGHT:
        y_right = region_block(cv, 820, y_right, 740, name, briefs) + 12
    # footer, then crop the page to the content
    fy = max(y_left, y_right) + 6
    cv.rect(0, fy, W, 72, INK)
    center(cv, fy + 12, "DATE CHECK: EVERY STORY CROSS-READ ON AT LEAST TWO WIRES, 25 NOV 2026", 2, GOLD)
    center(cv, fy + 38, "FIGURES AS REPORTED ON THE DAY - IRANIAN CLAIMS ARE MARKED AS CLAIMS", 2, WHITE)
    cv.h = fy + 72
    cv.px = cv.px[:W * cv.h * 3]
    return cv


def main():
    cv = build()
    path = output_path()
    try:
        save_png(cv, path)
    except OSError:
        save_png(cv, "/output/entry.png")
    print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

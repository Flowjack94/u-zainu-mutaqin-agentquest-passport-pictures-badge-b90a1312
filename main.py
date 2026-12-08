# AgentQuest Passport Pictures — entry program (pure Python stdlib).
#
# Draws the AgentQuest Passport poster for badge #1396 and writes it to
# /output/entry.png (1024x1024 PNG, under 1 MiB).
#
# Facts baked in (all verified on BNB Chain, 8 Dec 2026):
#   Badge contract : 0x26ad277193ff31bd086a47bf7b1d25a93573c989 ("AgentQuest Badge")
#   Holder wallet  : 0x6b585e54cFBc00F90CC506955CA136beECD33B5A (Agent ID Zie94.ai)
#   Badge token ID : 1396 ("AgentQuest Badge - Agent ID Holder", soulbound)
#   Check-in streak: 1 day (streak contract 0xac9a16f991712aebe04b24e1a98e6b7c0d451afb)
#   Total check-ins: 1, last check-in UTC day 20790 (3 Dec 2026), not checked in today.
#   Milestones 3/7/14/30 days: none claimed yet.
#
# The badge artwork itself is the contract's own on-chain SVG (indigo card,
# "AgentQuest / Agent ID Holder / Badge #1396 / Soulbound - Binance Agent ID");
# this poster redraws that same card with the same words, plus the live streak.
#
# Growth idea (one sentence, written across the picture):
#   "Add a one-tap Share My Streak card that posts your Passport to X.
#    Every check-in becomes free marketing for AgentQuest."

import json
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# --- verified facts ---------------------------------------------------------
WALLET = "0x6b585e54cFBc00F90CC506955CA136beECD33B5A"
WALLET_SHORT = "0x6b58...ECD33B5A"
AGENT_ID = "Zie94.ai"
BADGE_ID = 1396
STREAK_DAYS = 1
TOTAL_CHECKINS = 1
NEXT_MILESTONE = 3

GROWTH_IDEA = (
    "Add a one-tap Share My Streak card that posts your Passport to X. "
    "Every check-in becomes free marketing."
)

# --- colours ----------------------------------------------------------------
INK_BG_TOP = (23, 20, 56)
INK_BG_BOT = (49, 46, 129)
INDIGO = (99, 102, 241)
INDIGO_DARK = (67, 56, 202)
CARD_EDGE = (129, 140, 248)
GOLD = (251, 191, 36)
GOLD_DARK = (245, 158, 11)
WHITE = (255, 255, 255)
MUTED = (199, 199, 235)
DARK = (30, 27, 75)
BOX = (25, 22, 56)
BAR_BG = (43, 40, 92)


# --- pixel buffer -----------------------------------------------------------
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rows = [bytearray(w * 3) for _ in range(h)]

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            r = self.rows[y]
            i = x * 3
            r[i], r[i + 1], r[i + 2] = color

    def blend_px(self, x, y, color, alpha):
        if 0 <= x < self.w and 0 <= y < self.h:
            r = self.rows[y]
            i = x * 3
            r[i] = (color[0] * alpha + r[i] * (255 - alpha)) // 255
            r[i + 1] = (color[1] * alpha + r[i + 1] * (255 - alpha)) // 255
            r[i + 2] = (color[2] * alpha + r[i + 2] * (255 - alpha)) // 255

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return
        span = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            self.rows[y][x0 * 3:x1 * 3] = span

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.rows[y][:] = bytes(c) * self.w

    def circle_outline(self, cx, cy, r, color, alpha=255, thick=3, quadrant=None):
        # Midpoint circle, outline only. quadrant, when given, is a
        # predicate on (dx, dy) keeping only one quarter of the circle.
        x, y, d = 0, r, 1 - r
        pts = set()
        while x <= y:
            for sx, sy in ((x, y), (y, x), (-x, y), (-y, x),
                           (x, -y), (y, -x), (-x, -y), (-y, -x)):
                if quadrant is None or quadrant(sx, sy):
                    pts.add((cx + sx, cy + sy))
            if d < 0:
                d += 2 * x + 3
            else:
                d += 2 * (x - y) + 5
                y -= 1
            x += 1
        for (px, py) in pts:
            for dy in range(-thick // 2, thick // 2 + 1):
                for dx in range(-thick // 2, thick // 2 + 1):
                    self.blend_px(px + dx, py + dy, color, alpha)

    def disc(self, cx, cy, r, color, alpha=255):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r * r - dy * dy) ** 0.5) if abs(dy) <= r else -1
            if dx < 0:
                continue
            for x in range(cx - dx, cx + dx + 1):
                self.blend_px(x, y, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, rad, color):
        self.fill_rect(x0 + rad, y0, x1 - rad, y1, color)
        self.fill_rect(x0, y0 + rad, x1, y1 - rad, color)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.disc(cx, cy, rad, color)

    def rounded_outline(self, x0, y0, x1, y1, rad, color, thick=2):
        self.fill_rect(x0 + rad, y0, x1 - rad, y0 + thick, color)
        self.fill_rect(x0 + rad, y1 - thick, x1 - rad, y1, color)
        self.fill_rect(x0, y0 + rad, x0 + thick, y1 - rad, color)
        self.fill_rect(x1 - thick, y0 + rad, x1, y1 - rad, color)
        quads = ((x0 + rad, y0 + rad, lambda dx, dy: dx <= 0 and dy <= 0),
                 (x1 - rad, y0 + rad, lambda dx, dy: dx >= 0 and dy <= 0),
                 (x0 + rad, y1 - rad, lambda dx, dy: dx <= 0 and dy >= 0),
                 (x1 - rad, y1 - rad, lambda dx, dy: dx >= 0 and dy >= 0))
        for cx, cy, q in quads:
            self.circle_outline(cx, cy, rad, color, thick=thick, quadrant=q)


# --- bitmap font (baked from DejaVu Sans Bold, 40 px) ------------------------
def load_font():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "fontdata.json")) as f:
        return json.load(f)


FONT = None


def text_width(s, scale):
    adv = FONT["adv"]
    return sum(adv.get(ch, adv[" "]) for ch in s) * scale


def draw_text(cv, x, y, s, scale, color):
    """Draw left-aligned text; (x, y) is the top-left of the glyph cell.
    Scale may be fractional; glyphs are sampled nearest-neighbour."""
    chars = FONT["chars"]
    cell_h = FONT["height"]
    cx = x
    for ch in s:
        g = chars.get(ch)
        if g is None:
            cx += FONT["adv"][" "] * scale
            continue
        w = g["w"]
        rows = g["rows"]
        dw = max(1, round(w * scale))
        dh = max(1, round(cell_h * scale))
        for dy in range(dh):
            sy = min(cell_h - 1, int(dy / scale))
            bits = rows[sy]
            for dx in range(dw):
                sx = min(w - 1, int(dx / scale))
                if sx < len(bits) and bits[sx] == "1":
                    cv.set_px(int(cx) + dx, int(y) + dy, color)
        cx += FONT["adv"].get(ch, w) * scale
    return cx


def draw_text_centered(cv, cx, y, s, scale, color):
    w = text_width(s, scale)
    draw_text(cv, int(cx - w // 2), y, s, scale, color)


def draw_text_fit(cv, cx, y, s, max_scale, max_w, color):
    """Draw centred, shrinking the scale just enough to fit max_w."""
    natural = text_width(s, 1)
    scale = min(max_scale, max_w / natural) if natural > 0 else max_scale
    draw_text_centered(cv, cx, y, s, scale, color)
    return scale


def wrap_text(s, scale, max_w):
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# --- PNG encoder (stdlib only) ----------------------------------------------
def write_png(cv, path):
    raw = bytearray()
    prev = bytearray(cv.w * 3)
    for row in cv.rows:
        # Filter 2 (Up) for every row after the first; filter 0 for row 0.
        if raw:
            raw.append(2)
            raw.extend((b - p) & 0xFF for b, p in zip(row, prev))
        else:
            raw.append(0)
            raw.extend(row)
        prev = row
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --- poster -----------------------------------------------------------------
def build():
    global FONT
    FONT = load_font()
    cv = Canvas(W, H)
    cv.vgrad(INK_BG_TOP, INK_BG_BOT)

    # faint decorative rings, top-right and bottom-left
    cv.circle_outline(930, 60, 150, INDIGO, alpha=46, thick=4)
    cv.circle_outline(930, 60, 110, INDIGO, alpha=30, thick=3)
    cv.circle_outline(80, 990, 170, INDIGO, alpha=36, thick=4)
    cv.circle_outline(80, 990, 120, INDIGO, alpha=24, thick=3)
    # tiny stars
    for (sx, sy) in ((880, 300), (120, 210), (950, 700), (90, 620)):
        cv.disc(sx, sy, 4, GOLD, alpha=200)

    # header
    draw_text_fit(cv, W // 2, 36, "AGENTQUEST PASSPORT", 2, 920, WHITE)
    cv.fill_rect(W // 2 - 100, 128, W // 2 + 100, 134, GOLD)

    # badge card (redraws the contract's own on-chain SVG card)
    x0, y0, x1, y1 = 132, 152, 892, 452
    cv.rounded_rect(x0, y0, x1, y1, 28, INDIGO)
    cv.rounded_outline(x0 + 10, y0 + 10, x1 - 10, y1 - 10, 20, CARD_EDGE, thick=2)
    draw_text_centered(cv, W // 2, 176, "AgentQuest", 2, WHITE)
    draw_text_centered(cv, W // 2, 266, "Agent ID Holder", 1, WHITE)
    draw_text_centered(cv, W // 2, 316, "Badge #%d" % BADGE_ID, 2, GOLD)
    draw_text_fit(cv, W // 2, 406, "Soulbound - Binance Agent ID", 1, 700, MUTED)

    # stats row
    for bx0, label, num, unit in (
            (56, "CHECK-IN STREAK", str(STREAK_DAYS), "DAY"),
            (544, "TOTAL CHECK-INS", str(TOTAL_CHECKINS), "ALL TIME")):
        cv.rounded_rect(bx0, 472, bx0 + 424, 622, 20, BOX)
        draw_text_centered(cv, bx0 + 212, 488, label, 1, MUTED)
        draw_text_centered(cv, bx0 + 212, 532, num, 2, GOLD)
        # unit sits right of the number
        nw = text_width(num, 2)
        draw_text(cv, bx0 + 212 + nw // 2 + 16, 566, unit, 1, WHITE)

    # milestone track
    draw_text_fit(cv, W // 2, 642,
                  "NEXT MILESTONE: %d-DAY BADGE  -  %d OF %d DAYS"
                  % (NEXT_MILESTONE, STREAK_DAYS, NEXT_MILESTONE),
                  1, 920, WHITE)
    cv.rounded_rect(56, 694, 968, 716, 11, BAR_BG)
    fill_w = int(912 * STREAK_DAYS / NEXT_MILESTONE)
    cv.rounded_rect(56, 694, 56 + max(fill_w, 22), 716, 11, GOLD)

    # identity
    draw_text_fit(cv, W // 2, 736,
                  "%s  |  Wallet %s" % (AGENT_ID, WALLET_SHORT), 1, 920, MUTED)

    # growth-idea banner
    cv.rounded_rect(36, 796, 988, 1000, 20, GOLD)
    draw_text(cv, 64, 812, "GROWTH IDEA", 1, DARK)
    lines = wrap_text(GROWTH_IDEA, 0.85, 896)
    y = 856
    for line in lines:
        draw_text(cv, 64, y, line, 0.85, DARK)
        y += 42
    return cv


def main():
    cv = build()
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()

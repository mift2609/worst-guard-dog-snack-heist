#!/usr/bin/env python3
"""Wordless cartoon: a proud guard dog helps a raccoon raid cookies.
Stdlib only. Renders a 1024x1024 PNG with a tiny supersampling rasterizer.
"""
import math, os, struct, zlib

S = 2                 # supersample factor
W = H = 1024
PW = W * S
buf = bytearray(PW * PW * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK   = C("26303b"); WALL = C("274b63"); WALL2 = C("1d3a4f")
FLOOR = C("8a5a34"); FLOOR2 = C("74482a"); CREAM = C("fff3d6")
MINT  = C("4fae94"); MINTD = C("37806c"); WOOD = C("c98a4b")
GOLD  = C("eda94e"); GOLDD = C("d98a33"); BROWN = C("8a5527")
PINK  = C("ff8fa3"); RED = C("d64545"); BLUE = C("2b5ea7")
GREY  = C("98a2b3"); GREYD = C("6e7889"); DARK = C("333c4a")
COOKIE= C("d99a55"); CHOC = C("5d3a1e"); YEL = C("ffd94d")
WHITE = C("ffffff"); GLASS = C("bfe6ef")

def px(x, y, col, a=255):
    if 0 <= x < PW and 0 <= y < PW:
        i = (y * PW + x) * 3
        if a >= 255:
            buf[i:i+3] = bytes(col)
        else:
            ia = 255 - a
            buf[i]   = (col[0]*a + buf[i]*ia) // 255
            buf[i+1] = (col[1]*a + buf[i+1]*ia) // 255
            buf[i+2] = (col[2]*a + buf[i+2]*ia) // 255

def poly(pts, col, a=255):
    P = [(x*S, y*S) for x, y in pts]
    ys = [p[1] for p in P]
    for y in range(max(0, int(min(ys))), min(PW, int(max(ys))+1)):
        nodes = []
        for i in range(len(P)):
            x1, y1 = P[i]; x2, y2 = P[(i+1) % len(P)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            for x in range(max(0, int(nodes[i])), min(PW, int(nodes[i+1])+1)):
                px(x, y, col, a)

def ellipse(cx, cy, rx, ry, col, rot=0.0, a=255):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry) + 2
    for y in range(max(0, int(cy-ext)), min(PW, int(cy+ext)+1)):
        for x in range(max(0, int(cx-ext)), min(PW, int(cx+ext)+1)):
            dx, dy = x-cx, y-cy
            u = (dx*cr + dy*sr) / rx
            v = (-dx*sr + dy*cr) / ry
            if u*u + v*v <= 1.0:
                px(x, y, col, a)

def circ(cx, cy, r, col, a=255):
    ellipse(cx, cy, r, r, col, a=a)

def line(x1, y1, x2, y2, w, col, a=255):
    x1, y1, x2, y2, r = x1*S, y1*S, x2*S, y2*S, w*S/2
    dx, dy = x2-x1, y2-y1
    L2 = dx*dx + dy*dy or 1
    for y in range(max(0, int(min(y1, y2)-r-1)), min(PW, int(max(y1, y2)+r+2))):
        for x in range(max(0, int(min(x1, x2)-r-1)), min(PW, int(max(x1, x2)+r+2))):
            t = max(0.0, min(1.0, ((x-x1)*dx + (y-y1)*dy) / L2))
            if (x-(x1+t*dx))**2 + (y-(y1+t*dy))**2 <= r*r:
                px(x, y, col, a)

def path(pts, w, col, a=255):
    for i in range(len(pts)-1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, col, a)

def arc(cx, cy, r, a0, a1, w, col, ry=None):
    ry = r if ry is None else ry
    n = max(12, int(abs(a1-a0) * r / 4))
    pts = [(cx + r*math.cos(a0+(a1-a0)*i/n),
            cy + ry*math.sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
    path(pts, w, col)

def rrect(x, y, w, h, r, col, a=255):
    poly([(x+r, y), (x+w-r, y), (x+w, y+r), (x+w, y+h-r),
          (x+w-r, y+h), (x+r, y+h), (x, y+h-r), (x, y+r)], col, a)
    for cx, cy in ((x+r, y+r), (x+w-r, y+r), (x+r, y+h-r), (x+w-r, y+h-r)):
        circ(cx, cy, r, col, a)

def ol_ellipse(cx, cy, rx, ry, col, rot=0.0, ow=7):
    ellipse(cx, cy, rx+ow, ry+ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)

def cookie(cx, cy, r, rot=0.0):
    circ(cx, cy, r+4, INK); circ(cx, cy, r, COOKIE)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.1), (-0.45, 0.4), (0.5, 0.35)):
        c, s = math.cos(rot), math.sin(rot)
        circ(cx + (dx*c-dy*s)*r, cy + (dx*s+dy*c)*r, max(3, r*0.16), CHOC)

def sparkle(cx, cy, r, col=YEL):
    poly([(cx, cy-r), (cx+r*0.22, cy-r*0.22), (cx+r, cy), (cx+r*0.22, cy+r*0.22),
          (cx, cy+r), (cx-r*0.22, cy+r*0.22), (cx-r, cy), (cx-r*0.22, cy-r*0.22)], col)

def heart(cx, cy, r, col=PINK):
    circ(cx-r*0.45, cy-r*0.25, r*0.55, col); circ(cx+r*0.45, cy-r*0.25, r*0.55, col)
    poly([(cx-r*0.95, cy-r*0.1), (cx+r*0.95, cy-r*0.1), (cx, cy+r*1.05)], col)

def paw_print(cx, cy, s, col, rot=0.0):
    ellipse(cx, cy, 16*s, 12*s, col, rot)
    for dx, dy in ((-18, -12), (-6, -18), (7, -18), (18, -11)):
        c, sn = math.cos(rot), math.sin(rot)
        ellipse(cx+(dx*c-dy*sn)*s, cy+(dx*sn+dy*c)*s, 6*s, 8*s, col, rot)

# ---------------- scene ----------------
# wall + tiles
poly([(0, 0), (W, 0), (W, 800), (0, 800)], WALL)
for x in range(0, W+1, 128):
    line(x, 0, x, 800, 4, WALL2)
for y in range(0, 801, 128):
    line(0, y, W, y, 4, WALL2)
# floor
poly([(0, 800), (W, 800), (W, W), (0, W)], FLOOR)
for i, y in enumerate(range(800, W, 56)):
    line(0, y, W, y, 5, FLOOR2)
    for x in range((i % 2) * 170, W, 340):
        line(x, y, x, y+56, 5, FLOOR2)
line(0, 800, W, 800, 8, INK)

# open window, moon (top-left) — where the guest came in
rrect(38, 42, 250, 270, 18, INK); rrect(52, 56, 222, 242, 12, C("16283f"))
circ(215, 118, 34, C("ffe9a3")); circ(198, 106, 30, C("16283f"))
for sx, sy, sr in ((95, 95, 5), (140, 160, 4), (85, 220, 4), (240, 210, 5), (165, 70, 4)):
    sparkle(sx, sy, sr*2.2, WHITE)
line(163, 56, 163, 298, 10, INK); line(52, 177, 274, 177, 10, INK)
poly([(52, 56), (118, 56), (96, 298), (52, 298)], RED)          # curtain
poly([(274, 56), (222, 56), (244, 200), (274, 230)], RED)
rrect(28, 300, 270, 22, 8, WOOD)

# counter + cabinets (right)
poly([(548, 452), (1024, 452), (1024, 800), (548, 800)], MINT)
for x in (700, 862):
    line(x, 470, x, 790, 7, MINTD)
for cx in (624, 781, 943):
    rrect(cx-58, 492, 116, 120, 12, MINTD); rrect(cx-48, 502, 96, 100, 10, MINT)
    circ(cx+38, 552, 9, YEL)
    rrect(cx-58, 648, 116, 120, 12, MINTD); rrect(cx-48, 658, 96, 100, 10, MINT)
    circ(cx+38, 708, 9, YEL)
rrect(528, 414, 520, 46, 14, INK); rrect(534, 418, 514, 34, 12, CREAM)  # countertop
# shelf with plain snack jars (no labels)
line(620, 196, 1000, 196, 12, INK); line(620, 192, 1000, 192, 8, WOOD)
for jx, jw, jh, col in ((648, 64, 84, C("e58bb1")), (742, 56, 68, YEL), (828, 70, 92, MINT), (930, 58, 72, RED)):
    rrect(jx, 192-jh, jw, jh, 14, INK); rrect(jx+5, 197-jh, jw-10, jh-8, 10, col)
    rrect(jx+8, 184-jh, jw-16, 16, 6, INK)
    ellipse(jx+jw*0.32, 192-jh*0.55, 7, jh*0.26, WHITE, a=110)

# headlamp beam onto the cookie jar (pale cone, over bg, under actors)
poly([(486, 322), (770, 252), (880, 410), (560, 452)], C("fff2b0"), a=52)
poly([(486, 340), (800, 300), (856, 392), (540, 420)], C("fff8d0"), a=46)

# cookie jar, tipped toward raccoon, lid off
ellipse(872, 392, 92, 26, INK)
rrect(788, 238, 168, 168, 34, INK); rrect(796, 246, 152, 152, 28, GLASS)
cookie(838, 330, 34, 0.4); cookie(902, 316, 38, 1.1); cookie(872, 366, 32, 2.0)
ellipse(872, 252, 80, 24, INK); ellipse(872, 250, 70, 18, C("8fc7d6"))
cookie(812, 246, 30, 0.8)                       # one escaping the top
ellipse(742, 404, 46, 16, INK); ellipse(742, 400, 40, 13, RED)   # lid on counter
circ(742, 388, 11, INK); circ(742, 388, 8, YEL)
# snack loot on counter: donut + cupcake beside the jar
circ(970, 386, 31, INK); circ(970, 386, 26, C("e58bb1")); circ(970, 386, 10, CREAM)
for dx, dy, col in ((-14, -8, WHITE), (12, -12, YEL), (4, 13, BLUE), (-8, 14, RED)):
    line(970+dx, 386+dy, 976+dx, 390+dy, 5, col)
cookie(706, 402, 24, 1.7)

# ladder the dog is helpfully steadying
for x1, x2 in ((452, 640), (540, 716)):
    line(x1, 892, x2, 428, 26, INK); line(x1, 892, x2, 428, 17, WOOD)
for t in (0.14, 0.32, 0.50, 0.68, 0.86):
    ax, ay = 452+(640-452)*t, 892+(428-892)*t
    bx, by = 540+(716-540)*t, 892+(428-892)*t
    line(ax, ay, bx, by, 22, INK); line(ax, ay, bx, by, 13, C("e0aa6a"))

# ---------------- dog ----------------
# wagging tail + motion arcs
arc(150, 726, 104, -2.6, -1.15, 10, WHITE)
arc(150, 726, 134, -2.55, -1.3, 10, WHITE)
path([(204, 776), (118, 748), (72, 664)], 62, INK)
path([(204, 776), (118, 748), (72, 664)], 47, GOLD)
circ(70, 656, 29, INK); circ(70, 656, 22, CREAM)
# legs / feet
for lx in (238, 360):
    ol_ellipse(lx, 862, 52, 66, GOLDD)
    ol_ellipse(lx+8, 922, 66, 30, GOLD)
    for tx in (-26, 2, 30):
        line(lx+8+tx, 906, lx+8+tx, 928, 6, BROWN)
# body
ol_ellipse(300, 706, 150, 178, GOLD, rot=0.08)
ellipse(322, 742, 92, 126, CREAM, rot=0.08)
# left arm: open paw waving the intruder in, toe beans showing
path([(196, 640), (128, 566), (106, 500)], 62, INK)
path([(196, 640), (128, 566), (106, 500)], 46, GOLD)
for tx, ty in ((66, 438), (98, 420), (132, 430), (152, 458)):
    circ(tx, ty, 19, INK); circ(tx, ty, 13, GOLD)
circ(106, 478, 44, INK); circ(106, 478, 37, GOLD)
ellipse(106, 488, 20, 16, PINK)
for tx, ty in ((76, 458), (104, 450), (132, 458)):
    ellipse(tx, ty, 8, 11, PINK)
arc(58, 492, 30, 2.6, 4.4, 8, WHITE)   # wave motion
arc(160, 398, 34, -0.6, 0.9, 8, WHITE)
# right arm reaching to steady the ladder
path([(404, 664), (500, 640), (566, 664)], 62, INK)
path([(404, 664), (500, 640), (566, 664)], 46, GOLD)
circ(574, 666, 36, INK); circ(574, 666, 29, GOLD)
ellipse(574, 672, 15, 12, PINK)
for tx, ty in ((552, 650), (574, 644), (596, 650)):
    ellipse(tx, ty, 6, 8, PINK)
# collar + tag (guard cue)
arc(318, 560, 118, 0.25, 2.75, 30, RED, ry=86)
circ(352, 640, 24, INK); circ(352, 640, 18, YEL); sparkle(352, 640, 11, C("c9930a"))
# head
ol_ellipse(196, 428, 52, 118, BROWN, rot=0.35)     # floppy ears
ol_ellipse(452, 420, 48, 108, BROWN, rot=-0.4)
ol_ellipse(322, 438, 148, 132, GOLD)
ellipse(322, 500, 96, 74, CREAM)                    # muzzle
ellipse(322, 462, 40, 28, INK)                      # nose
ellipse(308, 452, 13, 8, WHITE)
# open delighted grin + tongue
poly([(262, 508), (382, 508), (362, 570), (322, 586), (282, 570)], INK)
poly([(272, 512), (372, 512), (364, 536), (280, 536)], WHITE)   # teeth
ol_ellipse(330, 578, 30, 42, PINK, rot=0.15)                     # tongue
line(330, 548, 334, 606, 6, C("e56b84"))
arc(262, 508, 60, 0.15, 1.35, 9, INK); arc(382, 508, 60, 1.8, 3.0, 9, INK)
# closed blissful eyes, raised brows, blush
arc(252, 414, 34, 3.35, 6.05, 13, INK)
arc(392, 414, 34, 3.35, 6.05, 13, INK)
arc(252, 372, 36, 3.6, 5.8, 10, BROWN)
arc(392, 372, 36, 3.6, 5.8, 10, BROWN)
ellipse(216, 478, 30, 18, PINK, a=170); ellipse(430, 478, 30, 18, PINK, a=170)
for fx, fy in ((282, 392), (300, 384), (356, 386)):
    circ(fx, fy, 5, BROWN)
# guard cap, worn proudly askew + badge (no lettering)
poly([(196, 356), (238, 262), (404, 244), (456, 340), (420, 372), (228, 384)], INK)
poly([(208, 350), (246, 274), (398, 258), (442, 336), (414, 360), (236, 370)], BLUE)
ellipse(452, 356, 78, 22, INK, rot=0.18); ellipse(452, 350, 70, 17, C("1d4478"), rot=0.18)
circ(322, 306, 30, INK); circ(322, 306, 24, YEL); sparkle(322, 306, 15, C("c9930a"))
# headlamp strapped to the cap, helpfully lighting the cookie jar
line(420, 322, 462, 332, 16, INK)
circ(472, 334, 27, INK); circ(472, 334, 20, RED)
circ(478, 334, 13, YEL); circ(482, 328, 5, WHITE)

# ---------------- raccoon on the ladder ----------------
# striped tail curling out behind
path([(612, 560), (540, 600), (512, 668)], 56, INK)
path([(612, 560), (540, 600), (512, 668)], 42, GREY)
for tx, ty in ((566, 584), (532, 622), (516, 660)):
    line(tx-16, ty-14, tx+14, ty+16, 17, DARK)
# body leaning toward jar
ol_ellipse(648, 516, 76, 92, GREY, rot=-0.25)
ellipse(664, 540, 46, 62, C("d7dde6"), rot=-0.25)
# feet on rungs
ol_ellipse(612, 614, 34, 20, DARK, rot=0.3)
ol_ellipse(692, 596, 34, 20, DARK, rot=0.3)
# loot sack bulging with cookies, slung low on the back
cookie(516, 452, 27, 0.5); cookie(556, 460, 23, 1.9)
ol_ellipse(540, 532, 64, 74, C("b07a45"), rot=0.2)
ellipse(548, 472, 34, 20, INK, rot=0.2); ellipse(548, 470, 27, 14, C("c98a4b"), rot=0.2)
line(520, 486, 578, 492, 9, BROWN)                    # rope tie
circ(580, 494, 10, BROWN)
path([(578, 486), (634, 518)], 13, BROWN)             # shoulder strap
rrect(502, 540, 40, 36, 6, C("8a5527"))               # patch
line(502, 540, 542, 576, 4, C("e0aa6a")); line(542, 540, 502, 576, 4, C("e0aa6a"))
ellipse(516, 516, 14, 28, C("c98a4b"), rot=0.2)
# arm stretched into jar / grabbing cookie
path([(690, 478), (758, 430), (806, 386)], 40, INK)
path([(690, 478), (758, 430), (806, 386)], 28, GREY)
circ(812, 380, 22, INK); circ(812, 380, 16, DARK)
cookie(826, 352, 30, 0.9)
# other arm hugging a cookie to chest
path([(618, 520), (664, 566)], 38, INK); path([(618, 520), (664, 566)], 26, GREY)
cookie(676, 578, 30, 2.4); circ(650, 560, 17, DARK)
# head: mask, stuffed cheeks, smug grin
ol_ellipse(618, 392, 30, 34, GREYD, rot=-0.4)       # ears
ol_ellipse(716, 384, 30, 34, GREYD, rot=0.4)
circ(618, 392, 14, PINK); circ(716, 384, 14, PINK)
ol_ellipse(668, 428, 78, 68, GREY)
ellipse(668, 462, 52, 38, C("e8edf2"))
circ(614, 462, 26, C("e8edf2")); circ(722, 462, 26, C("e8edf2"))  # stuffed cheeks
poly([(596, 408), (668, 388), (742, 404), (736, 448), (668, 434), (602, 450)], DARK)  # mask
circ(634, 420, 17, WHITE); circ(704, 418, 17, WHITE)
circ(640, 424, 9, INK); circ(710, 422, 9, INK)      # eyes glancing at loot
circ(643, 420, 3, WHITE); circ(713, 418, 3, WHITE)
arc(634, 398, 20, 3.7, 5.7, 8, DARK); arc(704, 396, 20, 3.7, 5.7, 8, DARK)
ellipse(668, 452, 15, 11, INK)
arc(668, 458, 34, 0.25, 2.9, 9, INK, ry=26)         # smug grin
poly([(648, 478), (688, 478), (682, 496), (654, 496)], WHITE)  # toothy bite
for cx, cy in ((628, 486), (706, 486)):
    circ(cx, cy, 5, CHOC)                            # crumbs on cheeks
ellipse(600, 448, 16, 10, PINK, a=170); ellipse(738, 448, 16, 10, PINK, a=170)

# crumbs + paw-print trail + joy marks
for cx, cy, r in ((640, 840, 7), (920, 850, 8), (560, 860, 6), (760, 880, 7)):
    circ(cx, cy, r, COOKIE); circ(cx-3, cy-2, 3, CHOC)
cookie(884, 884, 34, 1.3); cookie(790, 930, 26, 0.2)
cookie(712, 742, 24, 0.7)                       # one escaping down the ladder
for mx in (688, 712, 736):
    line(mx, 682, mx, 706, 7, WHITE)
for cx, cy, rot in ((430, 946, 0.4), (520, 908, 0.2), (618, 952, 0.5)):
    paw_print(cx, cy, 1.0, FLOOR2, rot)
heart(128, 330, 26); heart(500, 250, 20); heart(958, 250, 18)
sparkle(520, 150, 26); sparkle(966, 540, 22); sparkle(96, 560, 20)
# soft vignette corners
for cx, cy in ((0, 0), (W, 0), (0, W), (W, W)):
    ellipse(cx, cy, 230, 230, C("0c1622"), a=20)

# ---------------- write PNG (downsample 2x) ----------------
raw = bytearray()
for y in range(H):
    raw.append(0)
    r0 = (2*y) * PW * 3
    r1 = (2*y+1) * PW * 3
    for x in range(W):
        i0 = r0 + 6*x; i1 = r1 + 6*x
        raw.append((buf[i0]+buf[i0+3]+buf[i1]+buf[i1+3]) // 4)
        raw.append((buf[i0+1]+buf[i0+4]+buf[i1+1]+buf[i1+4]) // 4)
        raw.append((buf[i0+2]+buf[i0+5]+buf[i1+2]+buf[i1+5]) // 4)

def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, "entry.png")
with open(out, "wb") as f:
    f.write(png)
os.chmod(out, 0o644)
print(out, len(png))

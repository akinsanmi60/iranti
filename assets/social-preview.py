# -*- coding: utf-8 -*-
"""Generator for assets/social-preview.png.

Every dot is a real incident in the library, placed by its actual date and
sized by its actual loss. The amber arcs join incidents that share a root
cause. Wormhole is drawn as a dashed ring: it is the one entry here that was
caught before anyone lost money.

To regenerate:

    python assets/social-preview.py          # writes the intermediate HTML
    chrome --headless=new --disable-gpu --hide-scrollbars \
           --force-device-scale-factor=2 --window-size=1280,640 \
           --virtual-time-budget=6000 \
           --screenshot=assets/social-preview.png <printed html path>

GitHub's social preview is 1280x640; the 2x device scale factor renders it at
2560x1280 so it stays sharp on retina displays.
"""
import io, math, os, tempfile

W, H = 1280, 640
L, R = 92, 1196
BASE = 410
Y0, Y1 = 2017.25, 2026.75

def x(y, m=1):
    t = y + (m - 1) / 12.0
    return L + (t - Y0) / (Y1 - Y0) * (R - L)

# (year, month, label, loss $M, show_label)
EV = [
    (2017,  7, "Parity #1",     34.0,  1),
    (2017, 11, "Parity #2",    150.0,  1),
    (2021,  2, "Furucombo",     14.0,  0),
    (2021,  3, "PAID",          27.4,  0),
    (2022,  2, "Wormhole",       0.0,  1),
    (2022,  3, "Ronin",        620.0,  1),
    (2022,  4, "Beanstalk",    182.0,  0),
    (2022,  6, "Harmony",      100.0,  0),
    (2022,  8, "Nomad",        190.0,  1),
    (2022,  9, "Wintermute",   160.0,  0),
    (2022, 10, "Transit",       21.0,  0),
    (2022, 10, "TempleDAO",      2.3,  0),
    (2023,  5, "Tornado",        2.2,  0),
    (2023,  7, "Multichain",     0.0,  0),
    (2024,  1, "Socket",         3.3,  0),
    (2024,  7, "LI.FI",         10.0,  1),
    (2025,  4, "UPCX",          70.0,  1),
    (2026,  5, "Bankr",          0.17, 1),
]

def rad(v):
    if v <= 0: return 5.2
    return 3.0 + math.sqrt(v) * 0.60

ARCS = [
    (2017,  7, 2022,  8, 168, "Uninitialised implementation"),
    (2022,  3, 2025,  4, 108, "Key or delegation left live"),
    (2022, 10, 2024,  7,  50, "Router holds the approvals"),
]

AMB, BONE, DIM, LINE, FAINT = "#E0A33E", "#F2EFE8", "#8A8499", "#2B2936", "#4C4858"
FS = 15.0            # label font size
LEVELS = [30, 54, 78]
ANNOT, YEARS = 104, 134

p = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
p.append('<defs><radialGradient id="vg" cx="26%" cy="18%" r="98%">'
         '<stop offset="0%" stop-color="#1B1A24"/><stop offset="100%" stop-color="#0A090D"/>'
         '</radialGradient></defs>')
p.append(f'<rect width="{W}" height="{H}" fill="url(#vg)"/>')

# header
p.append(f'<text x="{L}" y="88" fill="{BONE}" font-family="Inter,Segoe UI,sans-serif" '
         f'font-size="44" font-weight="700" letter-spacing="-2">Iranti</text>')
p.append(f'<text x="{L+146}" y="88" fill="{DIM}" font-family="Georgia,serif" font-style="italic" '
         f'font-size="21">irántí — Yoruba: memory</text>')
p.append(f'<text x="{L}" y="134" fill="{BONE}" font-family="Inter,Segoe UI,sans-serif" '
         f'font-size="30" font-weight="500" letter-spacing="-.6">'
         f'The same root causes, for a decade.</text>')

# top-right stat block
STATS = [("142", "precedents"), ("10", "years covered")]
for i, (n, lab) in enumerate(STATS):
    yy = 72 + i * 31
    p.append(f'<text x="{R}" y="{yy}" text-anchor="end" '
             f'font-family="Inter,Segoe UI,sans-serif" font-size="17">'
             f'<tspan fill="{BONE}" font-weight="700" font-size="19">{n}</tspan>'
             f'<tspan fill="{DIM}" font-weight="500">&#160;&#160;{lab}</tspan></text>')
p.append(f'<line x1="{R-232}" y1="134" x2="{R}" y2="134" stroke="{LINE}" stroke-width="1"/>')

# arcs
for (ya, ma, yb, mb, h, lab) in ARCS:
    xa, xb = x(ya, ma), x(yb, mb); xm = (xa + xb) / 2.0
    p.append(f'<path d="M {xa:.1f} {BASE} Q {xm:.1f} {BASE-2*h:.1f} {xb:.1f} {BASE}" '
             f'fill="none" stroke="{AMB}" stroke-width="1.5" stroke-opacity=".5"/>')
    p.append(f'<text x="{xm:.1f}" y="{BASE-h-10:.1f}" fill="{AMB}" text-anchor="middle" '
             f'font-family="Inter,Segoe UI,sans-serif" font-size="15.5" font-weight="600">{lab}</text>')

# baseline + years
p.append(f'<line x1="{L}" y1="{BASE}" x2="{R}" y2="{BASE}" stroke="{LINE}" stroke-width="1.4"/>')
for yr in range(2018, 2027):
    xx = x(yr, 1)
    p.append(f'<line x1="{xx:.1f}" y1="{BASE}" x2="{xx:.1f}" y2="{BASE+6}" stroke="{LINE}" stroke-width="1.3"/>')
    p.append(f'<text x="{xx:.1f}" y="{BASE+YEARS}" fill="{FAINT}" text-anchor="middle" '
             f'font-family="JetBrains Mono,Consolas,monospace" font-size="13.5">{yr}</text>')

# dots: big first so small ones stay visible on top
for (yr, mo, lab, loss, show) in sorted(EV, key=lambda e: -rad(e[3])):
    xx = x(yr, mo); r = rad(loss)
    if loss == 0.0 and lab == "Wormhole":
        p.append(f'<circle cx="{xx:.1f}" cy="{BASE}" r="{r:.1f}" fill="#0A090D"/>')
        p.append(f'<circle cx="{xx:.1f}" cy="{BASE}" r="{r:.1f}" fill="none" stroke="{AMB}" '
                 f'stroke-width="1.8" stroke-dasharray="3 2.3"/>')
    else:
        p.append(f'<circle cx="{xx:.1f}" cy="{BASE}" r="{r:.1f}" fill="{BONE}" fill-opacity=".9"/>')

# collision-aware label levels
ends = [-1e9] * len(LEVELS)
for (yr, mo, lab, loss, show) in sorted([e for e in EV if e[4]], key=lambda e: x(e[0], e[1])):
    xx = x(yr, mo); r = rad(loss)
    half = len(lab) * FS * 0.30 + 9
    lvl = next((i for i in range(len(LEVELS)) if xx - half > ends[i]), len(LEVELS) - 1)
    ends[lvl] = xx + half
    ty = BASE + LEVELS[lvl]
    p.append(f'<line x1="{xx:.1f}" y1="{BASE+r+3:.1f}" x2="{xx:.1f}" y2="{ty-12:.1f}" '
             f'stroke="{LINE}" stroke-width="1"/>')
    caught = (lab == "Wormhole")
    col = AMB if caught else BONE
    txt = "Wormhole — caught first" if caught else lab
    p.append(f'<text x="{xx:.1f}" y="{ty}" fill="{col}" text-anchor="middle" '
             f'font-family="Inter,Segoe UI,sans-serif" font-size="{FS}" font-weight="600">{txt}</text>')

xc = x(2022, 6)
p.append(f'<text x="{xc:.1f}" y="{BASE+ANNOT}" fill="{AMB}" text-anchor="middle" '
         f'font-family="Inter,Segoe UI,sans-serif" font-size="14" font-style="italic" '
         f'opacity=".9">eight of these fell in 2022 alone</text>')

# footer
p.append(f'<line x1="{L}" y1="585" x2="{R}" y2="585" stroke="{LINE}" stroke-width="1"/>')
p.append(f'<text x="{L}" y="613" fill="{DIM}" font-family="Inter,Segoe UI,sans-serif" '
         f'font-size="15">Every precedent cited · proof required · PoCs stay local</text>')
p.append(f'<text x="{R}" y="613" fill="{FAINT}" text-anchor="end" '
         f'font-family="Inter,Segoe UI,sans-serif" font-size="12.5" font-weight="600" '
         f'letter-spacing="2.6">EVM · TRON · SOLANA · TON</text>')
p.append('</svg>')

doc = ('<!DOCTYPE html><html><head><meta charset="utf-8">'
       '<link rel="preconnect" href="https://fonts.googleapis.com">'
       '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
       '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700'
       '&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">'
       '<style>*{margin:0;padding:0}html,body{width:1280px;height:640px;background:#0A090D}</style>'
       '</head><body>' + "\n".join(p) + '</body></html>')
out = os.path.join(tempfile.gettempdir(), 'iranti-social-preview.html')
io.open(out, 'w', encoding='utf-8').write(doc)
print(out)

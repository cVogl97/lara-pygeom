import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *
OUT = sys.argv[1]
sh = Sheet('A3')
A = load('lid_A'); Bv = load('lid_B'); T = load('lid_top')
def title(view, x, y, text, ha='center'):
    sh.ax.text(*view.P(x, y), text, fontsize=TXT, weight='bold', ha=ha, va='bottom')
def pol(r, deg):  # top-view screen coords for a polar position measured CCW from +X on screen
    a = np.radians(deg); return (r*np.cos(a), r*np.sin(a))

# ---- Top view 1:10 ----
t = View(sh, T, 112, 168, 10)
title(t, 0, 840, 'VIEW FROM TOP   1:10')
t.centermark((0, 0), 700)
t.circle((0, 0), 360); t.circle((0, 0), 650)
t.dim((-690, 0), (690, 0), 'h', off=72, prefix='Ø')
t.section_mark((-120, 0), (720, 0), 'A', look=(0, -1))
t.section_mark((0, 120), (0, -720), 'B', look=(1, 0))
t.leader(pol(205, 135), -10, 48, 'ISO400 centre port, Ø400 ID', size=TXT_S)
t.leader(pol(360+52, 8), 18, 34, 'ISO100 port', size=TXT_S)
t.leader(pol(360+36, 172), -6, 30, '3× ISO63 port (90°, 180°, 270°)', size=TXT_S)
t.leader(pol(360+19, 202.5), -8, -14, '12× KF40 port, Ø38.2 × 2\non PCD Ø720, 22.5° grid', size=TXT_S)
t.leader(pol(650, 243), -6, -14, '60× Ø14 thru, PCD Ø1300, 6° pitch', size=TXT_S)
t.leader(pol(480, 300), 30, -18, '20× M6 shield hangers:\n8× PCD Ø480, 12× PCD Ø960', size=TXT_S)
t.leader(pol(470, -33), 22, 6, '4× rib, t = 20', size=TXT_S)

# ---- Section A-A (partial) 1:5 ----
x0, y0, x1, y1 = -120, 1580, 700, 1945
a = View(sh, A, 228 - x0/5, 200 - y0/5, 5, clip=('rect', x0, y0, x1, y1))
title(a, (x0+x1)/2, y1 + 34, 'SECTION A–A (partial)   1:5')
a.centerline((0, 1585), (0, 1940), ext=0)
a.centerline((360, 1585), (360, 1745), ext=0)
a.dim((690, 1590), (690, 1610), 'v', off=5)
a.dim((255, 1590), (255, 1930), 'v', off=-60, side=None)
a.dim((690, 1590), (410, 1736.6), 'v', off=14)
a.hdim((0, 1800), (200, 1800), 400)
a.hdim((0, 1910), (255, 1910), 510, off=-8)
a.dim((0, 1610), (360, 1610), 'h', off=-14)
a.dim((360-51.1, 1700), (360+51.1, 1700), 'h', off=0, prefix='Ø', side='out2')
a.leader((690-10, 1600), -20, -14, 'Ø14 on PCD 1300', size=TXT_S)

# ---- Section B-B (partial) 1:5 ----
x0, y0, x1, y1 = -120, 1580, 700, 1945
b = View(sh, Bv, 228 - x0/5, 82 - y0/5, 5, clip=('rect', x0, y0, x1, y1))
title(b, (x0+x1)/2, y1 + 6, 'SECTION B–B (partial)   1:5')
b.centerline((0, 1585), (0, 1940), ext=0)
b.centerline((360, 1585), (360, 1705), ext=0)
b.dim((690, 1590), (410, 1696.6), 'v', off=6)
b.dim((360-35, 1660), (360+35, 1660), 'h', off=0, prefix='Ø', side='out2')
b.dim((0, 1610), (360, 1610), 'h', off=-14)
b.hdim((0, 1760), (203.5, 1760), 407)

sh.note(26, 283, 'NOTES\n'
        '1. Lid assembly Lid_ASM: Lid_Bot plate Ø1380 × 20 with welded ISO400 centre neck, 4 port tubes and 4 radial ribs;\n'
        '    ISO/KF flanges and M6 hanger nuts shown. Lid bottom face at Y = 1590 (assembly coordinates).\n'
        '2. Port tubes (OD × wall, top above lid bottom): ISO400 Ø407 × 3.5 / flange top 340;  ISO100 Ø102.2 × 3 / 140;\n'
        '    ISO63 Ø70 × 3 / 100;  KF40 Ø38.2 × 2 / 60.\n'
        '3. Ribs: 20 thick, 80 high at the neck, 30 high at the rim with 45° chamfer; along 33°/123°/213°/303° from +X (model).\n'
        '4. Section A–A = X–Y plane (through ISO100 port), B–B = Y–Z plane (through ISO63 port); only right half shown.',
        size=2.2*PT)
sh.title_block('LArA CRYOSTAT – LID', 'Lid_SYS_ASM › Lid_ASM (Lid_Bot + flanges)', 'LARA-CRY-04', '1:10 / 1:5', '4 / 6')
sh.save(OUT)

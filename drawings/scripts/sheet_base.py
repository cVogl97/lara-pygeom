import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *
OUT = sys.argv[1]
sh = Sheet('A3')
A = load('base_A'); Bv = load('base_B'); T = load('base_top')
def title(view, x, y, text, ha='center'):
    sh.ax.text(*view.P(x, y), text, fontsize=TXT, weight='bold', ha=ha, va='bottom')
def pol(r, deg):
    a = np.radians(deg); return (r*np.cos(a), r*np.sin(a))

# ---- Top view 1:10 ----
t = View(sh, T, 112, 196, 10)
title(t, -480, 840, 'VIEW FROM TOP   1:10')
t.centermark((0, 0), 760)
t.circle((0, 0), 546); t.circle((0, 0), 720); t.circle((0, 0), 640)
t.dim((-740, 0), (740, 0), 'h', off=78, tpos=0.3)
t.dim((-670, 0), (670, 0), 'h', off=70, prefix='Ø')
t.section_mark((-800, 0), (800, 0), 'A', look=(0, 1))
t.section_mark((0, 720), (0, -720), 'B', look=(1, 0))
t.leader(pol(546, 30), 30, 22, '6× support post Ø50.8 on PCD Ø1092,\n60° pitch (first at 30°)', size=TXT_S)
t.leader(pol(745, 60), 26, 6, '6× levelling foot M16\non PCD Ø1440, 60° pitch', size=TXT_S)
t.leader(pol(640, -62), 34, -14, '32× Ø14 on PCD Ø1280', size=TXT_S)
t.leader((240, -450), 40, -8, 'rib grid (underside):\n4× t = 16 at ±240', size=TXT_S)

# ---- Section A-A 1:10 ----
a = View(sh, A, 112, 36, 10)
title(a, -520, 760, 'SECTION A–A   1:10')
a.centerline((0, -5), (0, 720))
a.dim((-720, 0), (720, 0), 'h', off=-8)
a.dim((-240, 20), (240, 20), 'h', off=-5)
a.dim((740, 0), (740, 100), 'v', off=6)
a.dim((740, 100), (740, 140), 'v', off=6, side='out2')
a.dim((560, 20), (560, 100), 'v', off=-2 - 18, side='out1') if False else None
a.leader((-232, 60), 18, 8, 'rib 80 × 16', size=TXT_S, dot=True)
a.leader((-720, 30), 6, 20, 'levelling foot + adapter plate 150 × 150 × 10', size=TXT_S)

# ---- Section B-B 1:10 ----
b = View(sh, Bv, 278, 150, 10)
title(b, 0, 850, 'SECTION B–B   1:10')
b.centerline((0, -5), (0, 720))
b.dim((-546, 655), (546, 655), 'h', off=10)
b.dim((-670, 140), (-546, 655), 'v', off=-8)
b.dim((-670, 0), (-670, 140), 'v', off=-8)
b.dim((670, 20), (670, 140), 'v', off=6)
b.detail_circle((546, 420), 300, 'G', lab_off=(1, 0.2)) if False else None
sh.ax.text(*b.P(600, 420), 'G', fontsize=5*PT, weight='bold', va='center')
b.ax.plot(*np.array([b.P(520, 140), b.P(575, 140), b.P(575, 720), b.P(520, 720), b.P(520, 140)]).T, color='k', lw=LW_THIN*1.5, ls=(0, (6, 2)))

# ---- Detail G 1:5 support post ----
x0, y0, x1, y1 = 512, 136, 580, 720
g = View(sh, Bv, 375 - x0/5, 108 - y0/5, 5, clip=('rect', x0, y0, x1, y1))
title(g, (x0+x1)/2, y1 + 48, 'DETAIL G   1:5')
g.centerline((546, 140), (546, 718), ext=0)
g.dim((546-25.4, 175), (546+25.4, 175), 'h', off=-14, prefix='Ø')
g.dim((571.4, 175), (571.4, 655), 'v', off=5)
g.dim((571.4, 655), (571.4, 678), 'v', off=5, side='out2')
g.dim((520.6, 140), (520.6, 175), 'v', off=-4, side='out2')
g.dim((520.6, 678), (552, 715), 'v', off=-4-5)
g.leader((546, 666), 16, -14, 'PTFE\nisolator', size=TXT_S, dot=True)
g.leader((546, 708), 16, 4, 'guide\npin Ø12', size=TXT_S, dot=True)

sh.note(232, 116, 'NOTES\n'
        '1. Base plate Base_Plate-0: top plate 40 thick (Y 100–140), Ø1340 with six\n'
        '    foot lobes (1480 across flats); underside rib grid 4 × 16 at ±240,\n'
        '    80 deep, 45° chamfered ends; O-ring groove Ø1200/Ø1232 ↧7.2 on top.\n'
        '2. Inner-vessel support: 6 posts (stainless tube Ø50.8 × 3, 480 long)\n'
        '    with PTFE isolators (5 below, 23 above) and Ø12 guide pins\n'
        '    engaging the lug slots of the inner vessel (sheet 2).\n'
        '3. Levelling feet DS-0216100N on 150 × 150 × 10 adapter plates.\n'
        '4. Y = 0 is the underside of the adapter plates (floor).',
        size=2.2*PT)
sh.title_block('LArA CRYOSTAT – BASE & SUPPORTS', 'Base_Plate, Inner_Support_Tube, isolators, feet', 'LARA-CRY-05', '1:10 / 1:5', '5 / 6')
sh.save(OUT)

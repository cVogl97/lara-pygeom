import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *
OUT = sys.argv[1]
sh = Sheet('A3')
A = load('outer_A'); T = load('outer_top')
def title(view, x, y, text, ha='center'):
    sh.ax.text(*view.P(x, y), text, fontsize=TXT, weight='bold', ha=ha, va='bottom')

# ---- Section A-A 1:10 ----
v = View(sh, A, 112, 34, 10)
title(v, 0, 1860, 'SECTION A–A   1:10')
v.centerline((0, 130), (0, 1600))
# left: vertical chain
v.dim((-670, 140), (-670, 854), 'v', off=-9)
v.dim((-670, 854), (-690, 1590), 'v', off=-7)
v.dim((-670, 140), (-690, 1590), 'v', off=-18)
# right: port heights + gusset
v.dim((670, 140), (630, 354), 'v', off=8)
v.dim((670, 854), (630, 1090), 'v', off=8)
v.dim((660, 1360), (690, 1560), 'v', off=8)
# diameters
v.dim((-690, 1590), (690, 1590), 'h', off=8, prefix='Ø')
v.dim((-500, 1590), (500, 1590), 'h', off=16, prefix='Ø')
v.dim((-590, 1250), (590, 1250), 'h', off=0, prefix='Ø')
v.dim((-600, 650), (600, 650), 'h', off=0, prefix='Ø')
v.dim((-670, 140), (670, 140), 'h', off=-10, prefix='Ø')
v.dim((-630, 560), (630, 560), 'h', off=0)
v.leader((-605, 1090), 16, 9, 'KF40 side port', size=TXT_S)
v.leader((-605, 354), 16, 9, 'KF40 side port', size=TXT_S)
v.leader((-640, 1450), 22, -8, '12× gusset, 30° pitch', size=TXT_S, dot=True)
v.leader((-760, 1569), 1, 14, 'heating-air tube', size=TXT_S)
v.detail_circle((640, 854), 40, 'E', lab_off=(1, -1.2))
v.detail_circle((590, 1575), 45, 'F', lab_off=(-1.6, 1))

# ---- Top view 1:15 ----
t = View(sh, T, 335, 222, 15)
title(t, 0, 900, 'VIEW FROM TOP   1:15')
t.centermark((0, 0), 700)
t.section_mark((-760, 0), (760, 0), 'A', look=(0, 1))
t.circle((0, 0), 650); t.circle((0, 0), 514)
a = np.radians(63)
t.leader((650*np.cos(a), 650*np.sin(a)), 6, 8, '60× Ø10.8 (tapped)\nPCD Ø1300, 6° pitch', size=TXT_S)
a = np.radians(165)
t.leader((514*np.cos(a), 514*np.sin(a)), -22, 14, '48× Ø13.5 / cbore Ø22 ↧8.6\nPCD Ø1028, 7.5° pitch (inner vessel)', size=TXT_S)
t.leader((660*np.cos(np.radians(210)), 660*np.sin(np.radians(210))), -14, -18, 'flanges at Y 140/854:\n32× Ø14 on PCD Ø1280', size=TXT_S)

# ---- Detail E 1:2 : mid flange joint ----
x0, y0, x1, y1 = 576, 826, 684, 882
e = View(sh, A, 200 - x0/2, 92 - y0/2, 2, clip=('rect', x0, y0, x1, y1))
title(e, (x0+x1)/2, y0 - 34, 'DETAIL E   1:2')
e.dim((590, 838), (600, 838), 'h', off=-8, side='out1')
e.leader((608, 850), -2, -26, 'O-ring groove 16 × ↧7.2', size=TXT_S)
e.dim((670, 838), (670, 854), 'v', off=6)
e.dim((670, 854), (670, 870), 'v', off=6)
e.centerline((640, 830), (640, 878))
e.leader((640, 862), 14, 22, 'Ø14 on PCD Ø1280', size=TXT_S)

# ---- Detail F 1:2 : top flange ----
x0, y0, x1, y1 = 494, 1548, 700, 1600
f = View(sh, A, 268 - x0/2, 92 - y0/2, 2, clip=('rect', x0, y0, x1, y1))
title(f, (x0+x1)/2, y0 - 34, 'DETAIL F   1:2')
f.dim((690, 1560), (690, 1590), 'v', off=6)
f.dim((540, 1560), (560, 1560), 'h', off=-8)
f.dim((600, 1590), (616, 1590), 'h', off=6)
f.dim((500, 1588), (514, 1588), 'h', off=8, side='out1')
f.dim((500, 1560), (500, 1588), 'v', off=-7)
f.leader((550, 1570), 30, -16, 'heating-air channel 20 × 10', size=TXT_S)
f.leader((608, 1586), 12, 14, 'O-ring groove ↧7.2', size=TXT_S)

sh.note(26, 283, 'NOTES\n'
        '1. Outer (vacuum) vessel: Outer_Bot_Shell + Outer_Top_Shell incl. gussets, side ports, heating-air tubes.\n'
        '2. Shell Ø1180 ID × 10 wall in two sections bolted at Y = 854 (flanges Ø1340 × 16, 32× Ø14 on PCD 1280).\n'
        '3. Top flange Ø1380 × 30 (ring to Ø1000 ID) carries the inner vessel (48× on PCD 1028) and the lid (60× on PCD 1300).\n'
        '4. O-ring grooves Ø1200/Ø1232 ↧7.2 on Y = 854 joint, base flange and lid face.\n'
        '5. Section A–A = X–Y plane (z = 0).',
        size=2.2*PT)
sh.title_block('LArA CRYOSTAT – OUTER VESSEL', 'Outer_Bot_Shell + Outer_Shell (Outer_Top_Shell)', 'LARA-CRY-03', '1:10', '3 / 6')
sh.save(OUT)

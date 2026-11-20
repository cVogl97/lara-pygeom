import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *
OUT = sys.argv[1]
sh = Sheet('A3')
B = load('inner_B'); T = load('inner_top')
def title(view, x, y, text, ha='center'):
    sh.ax.text(*view.P(x, y), text, fontsize=TXT, weight='bold', ha=ha, va='bottom')

# ---- Section B-B 1:10 ----
v = View(sh, B, 100, 30, 10)
title(v, 0, 1800, 'SECTION B–B   1:10')
v.centerline((0, 170), (0, 1575))
v.dim((-510, 220), (-510, 480), 'v', off=-12)
v.dim((-510, 480), (-580, 1530), 'v', off=-5)
v.dim((-580, 1530), (-580, 1560), 'v', off=-5, side='out2')
v.dim((0, 220), (-580, 1560), 'v', off=-17)
v.dim((565.2, 680), (580, 1560), 'v', off=10)
v.dim((510, 220), (565.2, 680), 'v', off=11.5)
v.dim((-580, 1560), (580, 1560), 'h', off=10, prefix='Ø')
v.dim((-500, 1150), (500, 1150), 'h', off=0, prefix='Ø')
v.dim((-510, 1320), (510, 1320), 'h', off=0, prefix='Ø')
v.leader((-330, 287), 22, 30, '2:1 semi-ellipsoidal head\n(inside a = 500, b = 250)', size=TXT_S)
v.leader((-505, 900), 14, 6, 'wall t = 10', dot=True, size=TXT_S)
v.leader((-150, 186), -12, -10, 'LAr fill/drain tube Ø12.7 (½")', size=TXT_S)
v.detail_circle((540, 1545), 50, 'C', lab_off=(1, 1.3))
v.detail_circle((540, 690), 40, 'D', lab_off=(1, -1.2))

# ---- Top view 1:10 ----
t = View(sh, T, 300, 205, 10)
title(t, -420, 700, 'VIEW FROM TOP   1:10')
t.centermark((0, 0), 600)
t.circle((0, 0), 514)
for a in np.radians([30, 90, 150, 210, 270, 330]):
    x, z = 546*np.cos(a), 546*np.sin(a)
    t.centerline((0.93*x, -0.93*z), (1.09*x, -1.09*z), ext=0)
t.dim((-580, 0), (580, 0), 'h', off=62, prefix='Ø')
a = np.radians(37.5)
t.leader((514*np.cos(a), 514*np.sin(a)), 20, 26, '48× Ø10.5 ↧22.5\nPCD Ø1028, 7.5° pitch', size=TXT_S)
a = np.radians(210)
t.leader((560*np.cos(a), 560*np.sin(a)), -10, 20, '6× lug, 60° pitch (first at 30°),\nslot centre R546', size=TXT_S)
t.section_mark((0, 640), (0, -640), 'B', look=(1, 0))

# ---- Detail C: flange 1:1 ----
x0, y0, x1, y1 = 496, 1522, 584, 1566
c = View(sh, B, 192 - x0, 88 - y0, 1, clip=('rect', x0, y0, x1, y1))
title(c, (x0+x1)/2, y0 - 14, 'DETAIL C   1:1')
c.dim((526, 1550), (536, 1550), 'h', off=-28-2)
c.dim((540, 1551.4), (552, 1551.4), 'h', off=-29.4-2)
c.dim((556, 1551.4), (568, 1551.4), 'h', off=-29.4-2)
c.dim((500, 1560), (514, 1560), 'h', off=8)
c.dim((580, 1530), (580, 1560), 'v', off=8)
c.dim((568, 1551.4), (568, 1560), 'v', off=-34+10, side='out1') if False else None
c.dim((584, 1551.4), (584, 1560), 'v', off=14, side='out2')
c.leader((514, 1534), -6, -20, 'Ø10.5 ↧22.5', size=TXT_S)
c.leader((531, 1555), 6, 14, 'G10 ring', dot=True, size=TXT_S)
c.leader((563, 1556.4), 4, 9, 'O-rings, cord 10', dot=True, size=TXT_S)

# ---- Detail D: lug 1:2 ----
x0, y0, x1, y1 = 496, 664, 576, 716
d = View(sh, B, 335 - x0/2, 92 - y0/2, 2, clip=('rect', x0, y0, x1, y1))
title(d, (x0+x1)/2, y1 + 22, 'DETAIL D   1:2')
d.dim((510, 700), (565.2, 700), 'h', off=7)
d.dim((538, 680), (554, 680), 'h', off=-6)
d.dim((510, 680), (546, 680), 'h', off=-13)
d.dim((565.2, 680), (565.2, 700), 'v', off=6)
d.centerline((546, 670), (546, 710))

sh.note(26, 283, 'NOTES\n'
        '1. Inner (LAr) vessel: Inner_Shell + Tube_LAr; O-rings and G10 ring shown for reference.\n'
        '2. Shell Ø1000 ID, wall 10; 2:1 semi-ellipsoidal bottom head; top flange Ø1160 × 30.\n'
        '3. Flange top face: G10 isolator groove Ø1052/Ø1072 ↧10;\n'
        '    O-ring grooves Ø1080/Ø1104 and Ø1112/Ø1136 ↧8.6.\n'
        '4. Section B–B = Y–Z plane (x = 0): cuts two of the six lugs and one of the 48 tapped holes.\n'
        '5. Lugs 80 wide × 20 thick, tangential slot 16 × 40 at R546 (rest on support posts, sheet 5).\n'
        '6. Assembly coordinates: vessel bottom at Y = 220, flange top at Y = 1560 (sheet 1).',
        size=2.2*PT)
sh.title_block('LArA CRYOSTAT – INNER VESSEL', 'Inner_Shell_ASM (Inner_Shell, Tube_LAr)', 'LARA-CRY-02', '1:10', '2 / 6')
sh.save(OUT)

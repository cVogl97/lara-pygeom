import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *
OUT = sys.argv[1]
sh = Sheet('A2')
A = load('asm_A'); B = load('asm_B')
def title(view, x, y, text, ha='center'):
    sh.ax.text(*view.P(x, y), text, fontsize=TXT*1.2, weight='bold', ha=ha, va='bottom')

a = View(sh, A, 182, 66, 10)
title(a, 140, 2410, 'SECTION A–A  (X–Y plane, z = 0)   1:10')
a.centerline((0, -20), (0, 2290))
ordinates(a, [(-795, 0, 'floor (adapter plates)'), (-740, 140, 'base plate top'), (-680, 854, 'vessel flange joint'),
              (-690, 1560, 'top flange underside'), (-690, 1590, 'lid underside'), (-255, 1930, 'ISO400 flange top'),
              (-1006, 2100.9, 'gate valve top'), (418, 2259.3, 'top of turbo pump')],
          xcol=-1180, side='left', header='HEIGHT ABOVE FLOOR')
a.dim((-1006.4, 2259.3), (1291.2, 2259.3), 'h', off=8)
a.dim((-600, 700), (600, 700), 'h', off=0, prefix='Ø', tpos=0.25)
a.dim((-500, 1000), (500, 1000), 'h', off=0, prefix='Ø', tpos=0.3)
a.dim((-740, 20), (740, 20), 'h', off=-14)
for n, p, b in [(1, (505, 1050), (288, 175)), (2, (595, 1250), (288, 190)), (3, (595, 550), (288, 120)),
                (4, (650, 120), (288, 85)), (5, (760, 40), (288, 70)), (6, (720, 354), (288, 104)),
                (7, (250, 700), (288, 145)), (8, (460, 1517), (288, 205)), (9, (230, 1300), (288, 160)),
                (10, (650, 1600), (288, 222)), (11, (-700, 1990), (90, 245)), (12, (700, 2150), (288, 280)),
                (14, (-137, 1700), (40, 232)), (15, (-640, 1450), (40, 214))]:
    balloon(a, p, b[0], b[1], n)
a.leader((-250, 1230), -4, 6, 'LAr level', size=TXT_S, dot=True)

b = View(sh, B, 440, 66, 10)
title(b, 0, 2410, 'SECTION B–B  (Y–Z plane, x = 0)   1:10')
b.centerline((0, -20), (0, 2290))
ordinates(b, [(0, 220, 'inner vessel bottom'), (546, 655, 'support post top'), (565, 680, 'inner vessel lug'),
              (500, 1230, 'LAr fill level (model)'), (480, 1478.2, 'lowest radiation shield'), (500, 1560, 'inner vessel flange top'),
              (0, 480, 'start of cylindrical shell')],
          xcol=1000, side='right', header='HEIGHT ABOVE FLOOR')
b.dim((-546, 655), (546, 655), 'h', off=0, tpos=0.3)
b.dim((-690, 1590), (690, 1590), 'h', off=58, prefix='Ø', tpos=0.5)
balloon(b, (-546, 400), 362, 120, 16)

rows = [
 ('1', 'Inner_Shell_ASM', 'Inner (LAr) vessel Ø1000 ID, 2:1 head', '1', '2'),
 ('2', 'Outer_Shell / Outer_Top_Shell', 'Outer vessel, upper section', '1', '3'),
 ('3', 'Outer_Bot_Shell', 'Outer vessel, lower section', '1', '3'),
 ('4', 'Base_Plate', 'Base plate with rib grid', '1', '5'),
 ('5', 'DS-0216100N + Adapter_Plate', 'Levelling foot M16', '6', '5'),
 ('6', 'Feedthrough_LAr', 'LAr fill line through KF40 side port', '1', '–'),
 ('7', 'LAr', 'LAr volume (model), ≈ 720 L', '1', '–'),
 ('8', 'Radiation_Shield_01…04', 'Radiation shields, 4 layers × 4 segments, t = 3', '16', '–'),
 ('9', 'Tube_LN2', 'LN2 cooling coil', '1', '–'),
 ('10', 'Lid_ASM', 'Lid Ø1380 with ports', '1', '4'),
 ('11', '19.2 Large UHV Gate Valve', 'Gate valve on ISO400 centre port', '1', '–'),
 ('12', 'HiPace400 DN100', 'Turbomolecular pump (ISO100)', '1', '–'),
 ('13', 'Level_Meter_sch', 'LAr level meter (behind section planes)', '1', '–'),
 ('14', 'Feedthrough_LN2', 'LN2 feedthrough (KF40)', '2', '–'),
 ('15', 'Outer_Support_Gusset', 'Gusset under top flange', '12', '3'),
 ('16', 'Inner_Support_Tube', 'Support post Ø50.8 + PTFE isolators', '6', '5'),
]
table(sh.ax, 332, 404, ('Item', 'STEP component', 'Description', 'Qty', 'Sheet'), rows, [10, 52, 82, 10, 12], rowh=5.2)
sh.note(26, 404, 'NOTES\n'
        '1. General arrangement of Cryo_Tank_Asm_0914 from lara.step (SolidWorks 2025 export, 2026-10-13).\n'
        '2. Model axes: Y vertical (up), cryostat axis at X = Z = 0; Y = 0 is the floor (underside of adapter plates).\n'
        '3. Heights are ordinates above the floor; the base frame (BaseFrame_ASM_0910) is not part of this drawing.\n'
        '4. Section A–A cuts the ISO100 / ISO63 lid ports and the KF40 side ports; B–B cuts two support posts and lugs.\n'
        '5. Component details: inner vessel – sheet 2, outer vessel – sheet 3, lid – sheet 4, base & supports – sheet 5,\n'
        '    plan view and overall envelope – sheet 6.',
        size=2.5*PT)
sh.title_block('LArA CRYOSTAT – GENERAL ARRANGEMENT', 'Cryo_Tank_Asm_0914 – sections A–A and B–B', 'LARA-CRY-01', '1:10', '1 / 6')
sh.save(OUT)

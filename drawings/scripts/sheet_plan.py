import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *
OUT = sys.argv[1]
sh = Sheet('A3')
T = load('asm_top')
def title(view, x, y, text, ha='center'):
    sh.ax.text(*view.P(x, y), text, fontsize=TXT, weight='bold', ha=ha, va='bottom')
t = View(sh, T, 140, 158, 10)
title(t, 140, 1010, 'PLAN VIEW (from +Y)   1:10')
t.centermark((0, 0), 760)
t.dim((-1006.4, 819.4), (1291.2, 819.4), 'h', off=10)
t.dim((-760, -819.4), (-760, 819.4), 'v', off=-30)
t.dim((-690, -700), (690, -700), 'h', off=-14, prefix='Ø', tpos=0.25)
# axis triad
ox, oy = 40, 40
sh.ax.annotate('', xy=(ox+12, oy), xytext=(ox, oy), arrowprops=dict(arrowstyle='-|>', lw=0.8, color='k'))
sh.ax.annotate('', xy=(ox, oy-12), xytext=(ox, oy), arrowprops=dict(arrowstyle='-|>', lw=0.8, color='k'))
sh.ax.text(ox+14, oy, '+X', fontsize=TXT_S, va='center'); sh.ax.text(ox, oy-15, '+Z', fontsize=TXT_S, ha='center')
sh.ax.text(ox-2, oy+3, 'Y up (towards viewer)', fontsize=1.8*PT, ha='left')
t.leader((640, 0), 18, 52, 'turbo pump HiPace 400 on ISO100 elbow', size=TXT_S)
t.leader((-560, 420), 6, 34, 'UHV gate valve on ISO400 centre port', size=TXT_S)
t.leader((1100, -190), 2, -32, 'KF40 pumping bellows', size=TXT_S)
t.leader((800, 0), 12, -12, 'LAr fill feedthrough (side port, Y 354)', size=TXT_S) if False else None
t.leader((0, -760), 14, -12, '4× heating-air inlet, Y 1569', size=TXT_S)
sh.note(24, 70, 'NOTES\n'
        '1. Overall envelope of Cryo_Tank_Asm_0914 incl. lid instrumentation, gate valve and turbo pump\n'
        '    (base frame excluded):  X −1006.4 … +1291.2 (2297.6),  Z −819.4 … +819.4 (1638.8),  Y 0 … 2259.3.\n'
        '2. Cryostat axis at X = Z = 0. Plan view seen from above: +X right, +Z down the sheet.\n'
        '3. Port positions on the lid: see sheet 4; side ports and vessel flanges: sheet 3.',
        size=2.2*PT)
if os.path.exists(os.path.join(CACHE, 'asm_iso.pkl')):
    I = load('asm_iso')
    P = np.vstack([l for k in I['lines'] for l in I['lines'][k]])
    lo, hi = P.min(0), P.max(0); sc = 15
    cx, cy = 347, 172
    v = View(sh, I, cx - (lo[0]+hi[0])/2/sc, cy - (lo[1]+hi[1])/2/sc, sc)
    sh.ax.text(cx, cy + (hi[1]-lo[1])/2/sc + 4, 'ISOMETRIC VIEW   1:15', fontsize=TXT, weight='bold', ha='center', va='bottom')
sh.title_block('LArA CRYOSTAT – PLAN VIEW & ENVELOPE', 'Cryo_Tank_Asm_0914 – plan and isometric view', 'LARA-CRY-06', '1:10 / 1:15', '6 / 6')
sh.save(OUT)

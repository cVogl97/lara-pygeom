"""PMT detail sheet (section 1:1, layer details 20:1 / 50:1, profile table) generated directly from a GDML file.

Usage: python make_pmt_drawing.py <geometry.gdml> <outdir> [glass physvol, default Pmt_glass_p]

The PMT is the glass genericPolycone with its two daughters (vacuum, photocathode), all sharing the window apex
as local origin, +z from the window towards the base (see pygeom_lara/pmt.py).  Every number on the sheet is
read from the GDML; only the data-sheet attributions in the notes are text."""
import sys, os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdmllib import *                                         # noqa: E402,F401,F403

GDML, OUT = sys.argv[1], sys.argv[2]
PV = sys.argv[3] if len(sys.argv) > 3 else 'Pmt_glass_p'
os.makedirs(OUT, exist_ok=True)
load_gdml(GDML)

# ----------------------------------------------------------------------------------------------------------
# PMT quantities (local coordinates: apex at z = 0, +z towards the base)
# ----------------------------------------------------------------------------------------------------------
P_g = PLACED[PV] | dict(pv=PV)
kids = daughters(PV)
P_v = next(p for p in kids if KIND.get(p['mat']) == 'vac')
P_c = next(p for p in kids if p is not P_v)
g, vac, cat = P_g['s'], P_v['s'], P_c['s']
assert g.tag == vac.tag == cat.tag == 'genericPolycone'
assert all(abs(p['z0'] - P_g['z0']) < 1e-9 for p in kids), 'daughters must share the glass origin'

rz = np.array(g.rz)
length = g.zhi - g.zlo
rmax = rz[:, 0].max()
z_cyl = rz[np.abs(rz[:, 0] - rmax) < 1e-6, 1]                  # z range of the Ø max cylinder
r_neck = max(r for r, z in g.rz if abs(z - g.zhi) < 1e-9)
z_neck = min(z for r, z in g.rz if abs(r - r_neck) < 1e-6)
# window sphere through the apex: R = (r² + z²) / 2z, valid while all points agree
Rs = [(r*r + z*z) / (2*z) for r, z in g.rz[1:] if z > 0]
R_win = Rs[0]
n_win = next((i for i, R in enumerate(Rs) if abs(R - R_win) > 1e-3), len(Rs))
r_win_end, z_win_end = g.rz[n_win]
# layer stack on the axis
d_front = cat.rz[0][1]                   # glass in front of the cathode
d_back = cat.rz[-1][1]                   # cathode back face
d_vac = vac.zlo                          # vacuum starts here
r_rim, z_rim = max(r for r, z in cat.rz), cat.zhi
t_back = g.zhi - vac.zhi                 # glass at the base

# placement
mother_lv = next(lv for lv, d in VOL.items() if PV in [x[0] for x in d['pvs']])
dz_mother = next(dz for pv, _, dz in VOL[mother_lv]['pvs'] if pv == PV)
P_m = next(p for p in PLACED.values() if p['lv'] == mother_lv)
z_apex_w, z_base_w = P_g['z0'] + g.zlo, P_g['z0'] + g.zhi
z_mother_top = P_m['z0'] + P_m['s'].zhi
print(f'{PV}: L {length:g}, Ø{2*rmax:g}, neck Ø{2*r_neck:g} from z {z_neck:g}, window R{R_win:.3f} to z {z_win_end:g}; '
      f'glass {d_front:g}, cathode {d_back - d_front:g}, gap {d_vac - d_back:.3g}; rim r {r_rim:g} z {z_rim:.3f}')


def kind_of(p):
    return 'cathode' if p is P_c else KIND.get(p['mat'], 'steel')


def draw_pmt(v, mirror=True):
    for p in (P_g, P_v, P_c):                      # glass first, daughters on top
        draw_profile(v, p['s'].profile(), kind_of(p), hi=0, mirror=mirror)


# ==========================================================================================================
# SHEET
# ==========================================================================================================
sh = GSheet('A2')                 # 1:1 section of a Ø202 × 220 bulb plus dimensions does not fit next to the A3 title block

# ---- main section 1:1 -------------------------------------------------------------------------------------
OX, OY = 150, 110                 # paper position of the apex
v = View(sh, None, OX, OY, 1)
draw_pmt(v)
title(v, 0, g.zhi + 45, 'SECTION A–A   1:1')
v.centerline((0, g.zlo), (0, g.zhi), ext=8)
v.centermark((0, R_win), size=2.5)
v.radius_dim((0, R_win), R_win, -120, out=10)
# diameters
v.dim((-r_neck, g.zhi), (r_neck, g.zhi), 'h', off=8, prefix='Ø')
v.dim((-rmax, z_cyl.max()), (rmax, z_cyl.max()), 'h', off=g.zhi - z_cyl.max() + 20, prefix='Ø')
v.dim((-r_rim, z_rim), (r_rim, z_rim), 'h', off=-(z_rim + 10), prefix='Ø', tpos=0.3)
# heights from the apex (right of the bulb)
xb = OX + rmax
v.dim((0, 0), (r_rim, z_rim), 'v', off=xb + 12 - (OX + r_rim))
v.dim((0, 0), (r_neck, z_neck), 'v', off=xb + 24 - (OX + r_neck))
v.dim((0, 0), (r_neck, g.zhi), 'v', off=xb + 36 - (OX + r_neck))
# balloons (numbers as on sheet 1)
front = cat.rz[:len(cat.rz)//2]
balloon(v, (r_neck, 0.5*(z_neck + g.zhi)), OX + 62, OY + 208, '6')
balloon(v, (5, 120), OX + 22, OY + 143, '6a')
balloon(v, (30, np.interp(30, [r for r, z in front], [z for r, z in front])), OX + 25, OY + 30, '6b')
# detail marks
v.detail_circle((0, 0.5), 3.5, 'Y', lab_off=(-1, -1))
v.detail_circle((r_rim, z_rim), 3.5, 'X', lab_off=(1, -1))

# ---- detail Y: layer stack on the axis, 50:1 ------------------------------------------------------------
k = 50
top = 1.25
dY = View(sh, None, 375, 300, 1/k, clip=('rect', -0.5, -0.12, 0.5, top))
draw_pmt(dY)
title(dY, -0.5, top + 14/k, f'DETAIL Y   {k}:1   (window apex)', ha='left', size=TXT_S)
dY.dim((0.5, 0), (0.5, d_front), 'v', off=6, fmt='{:g}')
dY.dim((0.5, d_front), (0.5, d_back), 'v', off=6, fmt='{:g}', side='out2')
dY.dim((0.5, 0), (0.5, d_vac), 'v', off=20, fmt='{:g}')
xl = -0.5 - 4/k                                     # labels left of the frame
for z_, dy, txt in [(0.5*(d_vac + top), 6, 'vacuum'), (0.5*(d_back + d_vac), 1, f'glass gap {d_vac - d_back:.2g}'),
                    (0.5*(d_front + d_back), -4, 'photocathode'), (0.5*d_front, 0, 'glass')]:
    x_ = -0.3
    dY.leader((x_, z_), (xl - x_)*k, dy, txt, dot=True, size=TXT_S)

# ---- detail X: cathode rim, 20:1 -----------------------------------------------------------------------
k = 20
h = 1.6
dX = View(sh, None, 505 - r_rim*k, 330 - z_rim*k, 1/k, clip=('rect', r_rim - h, z_rim - h, r_rim + h, z_rim + h))
draw_pmt(dX, mirror=False)
title(dX, r_rim - h, z_rim + h + 14/k, f'DETAIL X   {k}:1   (cathode rim)', ha='left', size=TXT_S)
x_box = 505 - h*k - 4                               # paper x left of the frame
z_lo = z_rim - 1.0
r_glass = 0.5*(vac.iv(z_lo)[0][1] + g.iv(z_lo)[0][1])     # between vacuum surface and outer surface
r_cat = np.mean(cat.iv(z_lo)[0])
r_vac = r_rim - 1.0
for (r_, z_), dy, txt in [((r_vac, z_rim + 0.9), 4, 'vacuum'),
                          ((r_rim - 0.03, z_rim), 0, f'cathode rim  Ø{fmt(2*r_rim)}, z = {fmt(z_rim, 2)}'),
                          ((r_cat, z_lo), -6, 'photocathode')]:
    dX.leader((r_, z_), x_box - dX.P(r_, z_)[0], dy, txt, dot=True, size=TXT_S)
dX.leader((r_glass, z_lo - 0.3), 505 + h*k + 4 - dX.P(r_glass, z_lo - 0.3)[0], -4, 'glass', dot=True, size=TXT_S)

# ---- volumes table ------------------------------------------------------------------------------------------
X0 = 330
rows = []
for n, p in zip(('6', '6a', '6b'), (P_g, P_v, P_c)):
    s = p['s']
    rows.append([n, p['pv'] if p is P_g else '  ' + p['pv'], s.tag, p['mat'], str(len(s.rz)),
                 f'{fmt(s.zlo, 2)} … {fmt(s.zhi, 2)}', small(p['V']/1e3), small(p['m']*1e3)])
yt = 262
table(sh.ax, X0, yt, ['No.', 'Physical volume', 'Solid', 'Material', 'rz pts', 'z range (local)', 'V [cm³]', 'm [g]'],
      rows, [10, 32, 28, 24, 12, 27, 17, 15], rowh=5.0, size=2.3*PT)

# ---- outer profile table -----------------------------------------------------------------------------------
pts = [(i, r, z) for i, (r, z) in enumerate(g.rz)]
nrow = -(-len(pts) // 3)
cols3 = [pts[i*nrow:(i+1)*nrow] for i in range(3)]
prow = []
for j in range(nrow):
    row = []
    for c in cols3:
        row += [str(c[j][0]), f'{c[j][1]:.2f}', f'{c[j][2]:.1f}'] if j < len(c) else ['', '', '']
    prow.append(row)
yp = yt - 4*5.0 - 10
sh.ax.text(X0, yp + 1.5, f'{g.name}: OUTER PROFILE (rzpoints, mm)', fontsize=TXT_S, weight='bold', va='bottom')
table(sh.ax, X0, yp, ['#', 'r', 'z'] * 3, prow, [10, 22, 22] * 3, rowh=4.2, size=2.2*PT)

# ---- notes ------------------------------------------------------------------------------------------------
sh.note(X0, yp - (nrow + 1)*4.2 - 6, 'NOTES\n'
        '1. Local coordinates of the solids: origin at the window apex, +z towards the base.\n'
        f'    Vacuum (6a) and photocathode (6b) are daughters of the glass (6), placed at its origin.\n'
        f'2. {PV} in {mother_lv} at z = {fmt(dz_mother)}, window facing down: apex z = {fmt(z_apex_w)},\n'
        f'    base z = {fmt(z_base_w)} (world), {fmt(z_mother_top - z_base_w)} below the top of {mother_lv} (z = {fmt(z_mother_top)}).\n'
        f'3. Outer profile: R{fmt(R_win)} window sphere up to Ø{fmt(2*r_win_end)} (z = {fmt(z_win_end)}), Ø{fmt(2*rmax)}\n'
        f'    cylindrical for z = {fmt(z_cyl.min())} … {fmt(z_cyl.max())}, neck Ø{fmt(2*r_neck)} from z = {fmt(z_neck)}.\n'
        '    R, Ø max, neck Ø and length from the R15424-41 tentative data sheet; the other\n'
        '    points digitised from its outline drawing (~1–2 mm), see pygeom_lara/pmt.py.\n'
        f'    The polycone is piecewise linear: the window is a polygon of {n_win} segments, so the apex\n'
        f'    is a flat cone ({np.degrees(np.arctan2(g.rz[1][1], g.rz[1][0])):.1f}° to the horizontal, see detail Y).\n'
        f'4. Inner surfaces = outer profile offset along its normals: photocathode {fmt(d_front, 2)} … {fmt(d_back, 2)},\n'
        f'    vacuum from {fmt(d_vac, 2)} (glass {fmt(t_back, 2)} at the base). The glass thickness is an assumption.\n'
        f'5. V(6) = glass only (solid minus 6a, 6b); m = ρ·V with ρ [g/cm³]: {P_g["mat"]} {RHO[P_g["mat"]]:g},\n'
        f'    {P_c["mat"]} {RHO[P_c["mat"]]:g}.',
        size=2.4*PT)

sh.projection_symbol(sh.W - 25, 68)
sh.title_block('LArA – GDML GEOMETRY', 'PMT (R15424-41): glass, vacuum, photocathode', 'LARA-GDML-04',
               '1:1, 20:1, 50:1', '1 / 1')
sh.save(os.path.join(OUT, 'gdml_sheet4_pmt'))
print('written to', OUT)

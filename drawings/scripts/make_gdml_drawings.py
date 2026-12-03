"""Technical drawings (half/full sections in the x-z plane) generated directly from a GDML file.

Usage: python make_gdml_drawings.py <geometry.gdml> <outdir>

GDML parsing, exact axisymmetric sections and the sheet style are in gdmllib.py / sheetlib.py."""
import sys, os, math, textwrap
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdmllib import *                                         # noqa: E402,F401,F403
from matplotlib.backends.backend_pdf import PdfPages          # noqa: E402

GDML, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
load_gdml(GDML)

# ----------------------------------------------------------------------------------------------------------
# geometry quantities used for dimensioning (all read from the GDML)
# ----------------------------------------------------------------------------------------------------------
P_wall, P_bot, P_lid, P_lar, P_gar = (PLACED[k] for k in ('Cryo_inner_wall_p', 'Cryo_inner_bottom_p', 'Cryo_lid_p', 'Lar_p', 'Gar_p'))
W, Bt, L, LA, G = P_wall['s'], P_bot['s'], P_lid['s'], P_lar['s'], P_gar['s']
Bo, Bi = Bt.A, Bt.B                    # outer / inner ellipsoid of the bottom head
Lm, Ld = LA.A, LA.B                    # LAr cylinder / LAr dish (union components)
zw0, zw1 = P_wall['z0'] + W.zlo, P_wall['z0'] + W.zhi
zb = P_bot['z0']
zb_out, zb_in = zb + Bo.zlo, zb + Bi.zlo
zl0, zl1 = P_lid['z0'] + L.zlo, P_lid['z0'] + L.zhi
zlar_top = P_lar['z0'] + Lm.zhi
zseam = P_lar['z0'] + LA.dz
zlar_bot = P_lar['z0'] + LA.dz + Ld.zlo
zg0, zg1 = P_gar['z0'] + G.zlo, P_gar['z0'] + G.zhi
P_pmt = PLACED['Pmt_glass_p']
P_pmt_kids = daughters('Pmt_glass_p')
P_wlsr = [PLACED[k] | dict(pv=k) for k in ('Wlsr_cu_p', 'Wlsr_ttx_p', 'Wlsr_tpb_p')]
VLm, VLd = Lm.volume(), Ld.volume()
print('analytic check  LAr cyl %.3f L (exact %.3f), dish %.3f L (exact %.3f)'
      % (VLm/1e6, math.pi*Lm.rmax**2*Lm.h/1e6, VLd/1e6, 2/3*math.pi*Ld.a**2*Ld.c/1e6))


def draw_assembly(v, which=None, seam=True):
    hi = 0
    for name, p in PLACED.items():
        if which and name not in which: continue
        kind = KIND.get(p['mat'], 'steel')            # every solid material is drawn hatched
        draw_profile(v, p['prof'], kind, hi=hi)
        hi += kind == 'steel'
    if seam and (which is None or 'Lar_p' in which):
        phantom(v, (-Ld.a, zseam), (Ld.a, zseam))


RHO_TXT = rho_txt()


# ==========================================================================================================
# SHEET 1 – general arrangement
# ==========================================================================================================
def sheet1():
    sh = GSheet('A3')
    v = View(sh, None, 150, 180, 10)
    title(v, 0, zl1 + 150, 'SECTION A–A   1:10')
    draw_assembly(v)
    v.centerline((0, zb_out), (0, zl1), ext=6)
    # right: steel heights
    v.dim((W.rmax, zw0), (W.rmax, zw1), 'v', off=9)
    v.dim((L.rmax, zl0), (L.rmax, zl1), 'v', off=6, side='out2')
    v.dim((0, zb_out), (W.rmax, zw0), 'v', off=9)
    v.dim((0, zb_out), (L.rmax, zl1), 'v', off=19)
    # inside: argon heights
    xa = -300
    v.dim((xa, zseam), (xa, zlar_top), 'v', off=0, tpos=0.42)
    v.dim((xa, zg0), (xa, zg1), 'v', off=0)
    v.dim((-120, zlar_bot), (-120, zseam), 'v', off=0, tpos=0.55)
    # diameters
    v.dim((-L.rmax, zl1), (L.rmax, zl1), 'h', off=8, prefix='Ø')
    v.dim((-W.rmax, 430), (W.rmax, 430), 'h', off=0, prefix='Ø', tpos=0.62)
    v.dim((-W.rmin, -300), (W.rmin, -300), 'h', off=0, prefix='Ø', tpos=0.62)
    # ordinates (heights in world z)
    ordinates(v, [(-L.rmax, zl1, 'lid top'), (-W.rmax, zw1, 'wall top = GAr top'), (-Lm.rmax, zlar_top, 'LAr level'),
                  (-W.rmax, 0.0, 'world origin'), (-W.rmax, zw0, 'dish seam'), (-1, zb_in, 'LAr bottom'),
                  (-1, zb_out, 'vessel bottom')], xcol=-830, header='z [mm]')
    # balloons
    for n, p, b in [(1, (-W.rmax, 100), (90, 190)),
                    (2, (-Bo.a*0.6, zb - Bo.c*0.8), (95, 114)),
                    (3, (-L.rmax + 20, (zl0 + zl1)/2), (105, 250)),
                    (4, (330, -480), (175, 140)),
                    (5, (320, 260), (175, 210)),
                    (6, (P_pmt['s'].iv(80)[0][1], P_pmt['z0'] + 80), (192, 192)),
                    (7, (150, P_wlsr[0]['z0']), (192, 160))]:
        balloon(v, p, *b, n)

    # top view 1:20
    t = View(sh, None, 335, 236, 20)
    title(t, 0, L.rmax + 120, 'VIEW FROM TOP   1:20')
    t.ax.add_patch(Circle(t.P(0, 0), L.rmax*t.k, fc=STEEL_FC, ec='k', lw=LW_VIS*0.75, zorder=2))
    for r in (W.rmax, W.rmin):
        t.ax.add_patch(Circle(t.P(0, 0), r*t.k, fill=False, ec='0.45', lw=LW_THIN*0.8, ls=(0, (3, 1.5)), zorder=3))
    t.centermark((0, 0), L.rmax)
    t.section_mark((-L.rmax - 140, 0), (L.rmax + 140, 0), 'A', look=(0, 1))
    t.leader((W.rmax*0.707, -W.rmax*0.707), 14, -8, f'wall Ø{fmt(2*W.rmax)} / Ø{fmt(2*W.rmin)}\n(hidden, under lid)', size=TXT_S)

    # parts list
    rho_lar = RHO[P_lar['mat']] * 1e-6                       # kg/mm^3
    rows = [
        ['1', 'Cryo_inner_wall_p', 'tube', P_wall['mat'], f'Ø{fmt(2*W.rmax)}/Ø{fmt(2*W.rmin)} × {fmt(W.h)}', fmt(P_wall['z0']), litre(P_wall['V']), kg(P_wall)],
        ['2', 'Cryo_inner_bottom_p', 'ellipsoid − ellipsoid', P_bot['mat'], f'a {fmt(Bo.a)}/{fmt(Bi.a)}, c {fmt(Bo.c)}/{fmt(Bi.c)}', fmt(zb), litre(P_bot['V']), kg(P_bot)],
        ['3', 'Cryo_lid_p', 'tube', P_lid['mat'], f'Ø{fmt(2*L.rmax)} × {fmt(L.h)}', fmt(P_lid['z0']), litre(P_lid['V']), kg(P_lid)],
        ['4', 'Lar_p', 'union (4a ∪ 4b)', P_lar['mat'], f'see 4a, 4b', fmt(P_lar['z0']), litre(P_lar['V']), kg(P_lar)],
        ['4a', '  lar_main_s', 'tube', P_lar['mat'], f'Ø{fmt(2*Lm.rmax)} × {fmt(Lm.h)}', fmt(P_lar['z0']), litre(VLm), small(VLm*rho_lar)],
        ['4b', '  Lar_bottom_s', 'ellipsoid (half)', P_lar['mat'], f'a {fmt(Ld.a)}, c {fmt(Ld.c)}', fmt(zseam), litre(VLd), small(VLd*rho_lar)],
        ['5', 'Gar_p', 'tube', P_gar['mat'], f'Ø{fmt(2*G.rmax)} × {fmt(G.h)}', fmt(P_gar['z0']), litre(P_gar['V']), kg(P_gar)],
        ['6', 'Pmt_glass_p', P_pmt['s'].tag, P_pmt['mat'], dims(P_pmt), fmt(P_pmt['z0']), litre(P_pmt['V']), kg(P_pmt)],
    ] + [[f'6{c}', f'  {p["pv"]}', p['s'].tag, p['mat'], dims(p), fmt(p['z0']), litre(p['V']), kg(p)]
         for c, p in zip('ab', P_pmt_kids)] \
      + [[f'7{c}', p['pv'], p['s'].tag, p['mat'], dims(p), fmt(p['z0'], 3), litre(p['V']), kg(p)]
         for c, p in zip(('', 'a', 'b'), P_wlsr)]
    table(sh.ax, 228, 190, ['No.', 'Physical volume', 'Solid', 'Material', 'Dimensions', 'z', 'V [L]', 'm [kg]'], rows,
          [7, 29, 27, 31, 34, 12, 15, 15], rowh=4.6, size=2.1*PT)
    ytab = 190 - (len(rows) + 1)*4.6
    sh.note(228, ytab - 3, 'NOTES\n'
            '1. Section A–A in the x–z plane (y = 0); all solids are rotationally symmetric about z.\n'
            '2. z = placement position in world coordinates (centre of the tube / union or polycone\n'
            '    origin / dish seam).\n'
            '3. V = solid volume minus its daughters (what Geant4 fills with the material); m = ρ·V,\n'
            '    ρ [g/cm³] from the GDML (NIST for G4_*):\n'
            + textwrap.fill(RHO_TXT + '.', 92, initial_indent='    ', subsequent_indent='    ') + '\n'
            '4. LAr (4) is one volume, the union of cylinder 4a and dish 4b; joint shown dash-dotted.\n'
            '    4a, 4b: full solid volumes (PMT and WLSR space included).\n'
            '5. Steel parts (1–3), LAr (4) and GAr (5) are placed in World_l; the PMT glass (6) and\n'
            '    the WLSR foils (7: Cu, 7a: Tetratex, 7b: TPB, stacked upwards) in Lar_l; vacuum (6a)\n'
            '    and photocathode (6b) in Pmt_glass_l. Neighbouring volumes touch (checked: no overlaps).',
            size=2.1*PT)
    sh.projection_symbol(395, 68)
    sh.title_block('LArA – GDML GEOMETRY', 'General arrangement: cryostat, argon volumes, PMT and WLSR', 'LARA-GDML-01', '1:10, 1:20', '1 / 3')
    sh.save(os.path.join(OUT, 'gdml_sheet1_ga'))


# ==========================================================================================================
# SHEET 2 – steel parts
# ==========================================================================================================
def sheet2():
    sh = GSheet('A3')
    # (3) lid 1:5
    vl = View(sh, None, 205, 262, 5)
    title(vl, -L.rmax, 22, '3   Cryo_lid_s  (tube)   1:5', ha='left')
    draw_profile(vl, L.profile(), 'steel', hi=2)
    vl.centerline((0, -30), (0, 30))
    vl.dim((-L.rmax, L.zlo), (L.rmax, L.zlo), 'h', off=-8, prefix='Ø')
    vl.dim((L.rmax, L.zlo), (L.rmax, L.zhi), 'v', off=6, side='out2')

    # (1) wall 1:10
    vw = View(sh, None, 85, 152, 10)
    title(vw, -W.rmax, W.zhi + 190, '1   Cryo_inner_wall_s  (tube)   1:10', ha='left')
    draw_profile(vw, W.profile(), 'steel', hi=0)
    vw.centerline((0, W.zlo), (0, W.zhi), ext=6)
    vw.dim((-W.rmax, W.zhi), (W.rmax, W.zhi), 'h', off=8, prefix='Ø')
    vw.dim((-W.rmin, W.zlo), (W.rmin, W.zlo), 'h', off=-8, prefix='Ø')
    vw.dim((W.rmax, W.zlo), (W.rmax, W.zhi), 'v', off=8)
    vw.leader((-W.rmin, 250), 10, 8, f't = {fmt(W.rmax - W.rmin)}', size=TXT_S)
    vw.centermark((0, 0), size=2.5)
    vw.leader((0, 0), 8, 5, 'local origin', dot=True, size=TXT_S)

    # (2) bottom 1:5
    vb = View(sh, None, 290, 200, 5)
    title(vb, -Bo.a, 80, '2   Cryo_inner_bottom_s  (subtraction)   1:5', ha='left')
    draw_profile(vb, Bt.profile(), 'steel', hi=1)
    vb.centerline((0, Bo.zlo), (0, 15), ext=4)
    vb.dim((-Bo.a, 0), (Bo.a, 0), 'h', off=7, prefix='Ø')
    vb.dim((-Bi.a, -40), (Bi.a, -40), 'h', off=0, prefix='Ø')
    vb.dim((-Bo.a, 0), (0, Bo.zlo), 'v', off=-18)
    vb.dim((0, Bi.zlo), (-Bi.a, 0), 'v', off=-8)
    vb.leader((Bo.a*0.55, -Bo.c*math.sqrt(1-0.55**2)), -5, -34, f'outer ellipsoid  a = b = {fmt(Bo.a)}, c = {fmt(Bo.c)}\n'
                                              f'zcut {fmt(Bo.z1)} … {fmt(Bo.z2)}', dot=True, size=TXT_S)
    vb.leader((-Bi.a*0.3, -Bi.c*math.sqrt(1-0.3**2)), -5, -22, f'minus inner ellipsoid  a = b = {fmt(Bi.a)}, c = {fmt(Bi.c)}\n'
                                                           f'zcut {fmt(Bi.z1)} … {fmt(Bi.z2)} (+1 only to avoid coplanar faces)', dot=True, size=TXT_S)
    vb.centermark((0, 0), size=2.5)

    # details from the assembly (world coordinates)
    x0, y0, x1, y1 = 455, zw1 - 35, 600, zl1 + 20
    dY = View(sh, None, 40 - x0/2, 80 - y1/2, 2, clip=('rect', x0, y0, x1, y1))
    title(dY, x0, y1 + 8, 'DETAIL Y   1:2   (assembly: wall top / lid)', ha='left', size=TXT_S)
    draw_assembly(dY, which=('Cryo_inner_wall_p', 'Cryo_lid_p', 'Gar_p'))
    dY.dim((W.rmin, zw1 - 20), (W.rmax, zw1 - 20), 'h', off=-8)
    dY.dim((W.rmax, zl1), (L.rmax, zl1), 'h', off=6)
    dY.dim((L.rmax, zl0), (L.rmax, zl1), 'v', off=6, side='out2')
    dY.leader((480, zw1 - 15), -6, -6, 'GAr', dot=True, size=TXT_S)

    x0, y0, x1, y1 = 440, zw0 - 70, 540, zw0 + 30
    dZ = View(sh, None, 150 - x0/2, 85 - y1/2, 2, clip=('rect', x0, y0, x1, y1))
    title(dZ, x0, y1 + 8, 'DETAIL Z   1:2   (wall / bottom joint)', ha='left', size=TXT_S)
    draw_assembly(dZ, which=('Cryo_inner_wall_p', 'Cryo_inner_bottom_p', 'Lar_p'))
    dZ.dim((W.rmin, zw0 + 18), (W.rmax, zw0 + 18), 'h', off=0)
    dZ.leader((W.rmax, zw0), 10, -8, f'joint z = {fmt(zw0)}', dot=True, size=TXT_S)
    dZ.leader((470, zw0 - 30), -10, -12, 'LAr', dot=True, size=TXT_S)

    sh.note(232, 112, 'NOTES\n'
            '1. Parts shown in their local (solid) coordinates; local origin marked.\n'
            f'2. Placement in World_l: wall z = {fmt(P_wall["z0"])}, bottom z = {fmt(zb)} (= wall bottom),\n'
            f'    lid z = {fmt(P_lid["z0"])} (lid bottom face on wall top, z = {fmt(zw1)}).\n'
            '3. Material G4_STAINLESS-STEEL for all three parts.\n'
            f'4. Bottom head wall: {fmt(Bo.a - Bi.a)} radially, {fmt(Bo.c - Bi.c)} at the pole.',
            size=2.2*PT)
    sh.title_block('LArA – GDML GEOMETRY', 'Steel parts: wall (1), bottom head (2), lid (3)', 'LARA-GDML-02', '1:10, 1:5, 1:2', '2 / 3')
    sh.save(os.path.join(OUT, 'gdml_sheet2_steel'))


# ==========================================================================================================
# SHEET 3 – argon volumes
# ==========================================================================================================
def sheet3():
    sh = GSheet('A3')
    v = View(sh, None, 125, 182, 10)
    title(v, 0, zg1 + 160, 'SECTION A–A   1:10   (argon volumes as placed)')
    draw_assembly(v, which=('Lar_p', 'Gar_p', 'Pmt_glass_p') + tuple(p['pv'] for p in P_pmt_kids + P_wlsr))
    v.centerline((0, zlar_bot), (0, zg1), ext=6)
    v.dim((Lm.rmax, zseam), (Lm.rmax, zlar_top), 'v', off=8)
    v.dim((Lm.rmax, zg0), (Lm.rmax, zg1), 'v', off=8)
    v.dim((0, zlar_bot), (Ld.a, zseam), 'v', off=8 + Ld.a/10 - Ld.a/10)
    v.dim((0, zlar_bot), (Lm.rmax, zlar_top), 'v', off=20)
    v.dim((-G.rmax, zg1), (G.rmax, zg1), 'h', off=7, prefix='Ø')
    v.dim((-Lm.rmax, -350), (Lm.rmax, -350), 'h', off=0, prefix='Ø', tpos=0.62)
    ordinates(v, [(-G.rmax, zg1, 'GAr top'), (-G.rmax, zg0, 'LAr level'), (-Lm.rmax, zseam, 'seam 4a/4b'),
                  (-1, zlar_bot, 'LAr bottom')], xcol=-700, header='z [mm]')
    for n, p in [('5', (-280, (zg0 + zg1)/2)), ('4a', (-280, (zseam + zlar_top)/2)), ('4b', (0, zseam - 120))]:
        x, y = v.P(*p)
        v.ax.text(x, y, n, fontsize=5*PT, weight='bold', ha='center', va='center', zorder=9,
                  path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
    v.leader((-Ld.a*0.6, zseam), 4, -9, 'joint of the union\n(not a volume boundary)', dot=True, size=TXT_S)
    v.leader((0, P_lar['z0']), 10, -6, f'Lar_p origin z = {fmt(P_lar["z0"])}', dot=True, size=TXT_S)
    v.leader((0, P_gar['z0']), 10, 6, f'Gar_p origin z = {fmt(P_gar["z0"])}', dot=True, size=TXT_S)

    # components in local coordinates, 1:20
    y_comp = 255
    items = [('5', 'Gar_s', G, 'gar', 245), ('4a', 'lar_main_s', Lm, 'lar', 310), ('4b', 'Lar_bottom_s', Ld, 'lar', 372)]
    for n, nm, s, kind, xc in items:
        c = View(sh, None, xc, y_comp - (s.zhi)/20, 20)
        draw_profile(c, s.profile(), kind)
        c.centerline((0, s.zlo), (0, s.zhi), ext=4)
        c.centermark((0, 0), size=2)
        c.dim((-s.rmax if s.tag == 'tube' else -s.a, s.zlo), (s.rmax if s.tag == 'tube' else s.a, s.zlo), 'h', off=-7, prefix='Ø')
        c.dim((s.rmax if s.tag == 'tube' else s.a, s.zlo), (s.rmax if s.tag == 'tube' else s.a, s.zhi), 'v', off=5)
        sh.ax.text(xc - 26, y_comp + 6, f'{n}   {nm}', fontsize=TXT_S, weight='bold', ha='left', va='bottom')
        sub = f'tube, z = {fmt(s.h)}' if s.tag == 'tube' else f'ellipsoid a=b={fmt(s.a)}, c={fmt(s.c)}\nzcut {fmt(s.z1)} … {fmt(s.z2)}'
        if s.tag == 'tube':
            sh.ax.text(xc - 26, y_comp + 1.5, sub, fontsize=1.9*PT, ha='left', va='bottom')
        else:
            sh.ax.text(xc - 26, y_comp - 24, sub, fontsize=1.9*PT, ha='left', va='top')
    sh.ax.text(305, y_comp + 18, 'SOLIDS IN LOCAL COORDINATES   1:20   (+ = local origin)', fontsize=TXT_S, weight='bold', ha='center')
    sh.note(240, 196, f'Lar_s = lar_main_s ∪ Lar_bottom_s,  Lar_bottom_s translated by z = {fmt(LA.dz)}\n'
                      f'(= −lar_main_s height / 2, so the dish hangs from the cylinder bottom).', size=2.1*PT)

    rho_lar = RHO[P_lar['mat']] * 1e-6                       # kg/mm^3
    V_dau = P_lar['Vsolid'] - P_lar['V']
    rows = []
    for n, nm, mat, V, m, z0_, z1_ in [
            ('4a', 'LAr, cylinder part', P_lar['mat'], VLm, VLm*rho_lar, zseam, zlar_top),
            ('4b', 'LAr, dish part', P_lar['mat'], VLd, VLd*rho_lar, zlar_bot, zseam),
            ('4', 'Lar_p total', P_lar['mat'], P_lar['V'], P_lar['m'], zlar_bot, zlar_top),
            ('5', 'Gar_p', P_gar['mat'], P_gar['V'], P_gar['m'], zg0, zg1)]:
        rows.append([n, nm, mat, f'{fmt(z0_)} … {fmt(z1_)}', fmt(z1_ - z0_), litre(V),
                     '{:.1f}'.format(m) if m > 1 else '{:.3f}'.format(m)])
    table(sh.ax, 240, 182, ['No.', 'Volume', 'Material', 'z range', 'height', 'V [L]', 'm [kg]'], rows,
          [9, 36, 24, 30, 15, 16, 16], rowh=5.0, size=2.1*PT)
    sh.note(240, 152, 'NOTES\n'
            f'1. LAr fill: {fmt(zlar_top - zseam)} above the dish seam, {fmt(zlar_top - zlar_bot)} above the lowest point.\n'
            f'2. GAr fills the rest of the vessel up to the lid (z = {fmt(zg1)}).\n'
            f'3. Both argon volumes touch the steel inner surfaces (Ø{fmt(2*W.rmin)}, dish a = {fmt(Bi.a)}, c = {fmt(Bi.c)}).\n'
            f'4. Densities (from the GDML): {P_lar["mat"]} {RHO[P_lar["mat"]]:g} g/cm³, '
            f'{P_gar["mat"]} {RHO[P_gar["mat"]]*1e3:g} mg/cm³.\n'
            f'5. 4 total: without the daughters of Lar_l (PMT glass 6, WLSR foils 7–7b; {litre(V_dau)} L),\n'
            '    cut out of the LAr in the section. 4a, 4b: full solid volumes.',
            size=2.1*PT)
    sh.title_block('LArA – GDML GEOMETRY', 'Argon volumes: LAr (4 = 4a ∪ 4b) and GAr (5)', 'LARA-GDML-03', '1:10, 1:20', '3 / 3')
    sh.save(os.path.join(OUT, 'gdml_sheet3_argon'))


with PdfPages(os.path.join(OUT, 'LArA_gdml_drawings.pdf')) as pdf:
    GSheet.pdf = pdf
    sheet1(); sheet2(); sheet3()
print('written to', OUT)

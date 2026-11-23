"""Technical drawings (half/full sections in the x-z plane) generated directly from a GDML file.

Usage: python make_drawings.py <geometry.gdml> <outdir>

All solids in the file must be rotationally symmetric about z (tube with full phi, ellipsoid with ax == by,
booleans of those) and translated along z only -- the script asserts this.  Sections are then exact:
for every z the solid is a set of radial intervals, booleans are interval operations.
Drawing style reuses drawings/scripts/sheetlib.py of the project."""
import sys, os, math, datetime
import xml.etree.ElementTree as ET
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import *                                        # noqa: E402,F401
from matplotlib.backends.backend_pdf import PdfPages          # noqa: E402

GDML, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
TODAY = datetime.date.today().isoformat()

# ----------------------------------------------------------------------------------------------------------
# GDML parsing
# ----------------------------------------------------------------------------------------------------------
root = ET.parse(GDML).getroot()
SOL = {e.get('name'): e for e in root.find('solids')}
DEF = {e.get('name'): e for e in (root.find('define') if root.find('define') is not None else [])}
LUNIT = {'mm': 1.0, 'cm': 10.0, 'm': 1000.0}
AUNIT = {'deg': 1.0, 'degree': 1.0, 'rad': 180/math.pi, 'radian': 180/math.pi}


def num(e, k, d=0.0):
    return float(e.get(k, d))


def length(e, k, d=0.0, unit_attr='lunit'):
    return num(e, k, d) * LUNIT[e.get(unit_attr, 'mm')]


def position_of(e):
    """(x, y, z) in mm of an inline <position> / <positionref> child of e, plus check that rotation is zero."""
    p = e.find('position')
    if p is None and e.find('positionref') is not None:
        p = DEF[e.find('positionref').get('ref')]
    xyz = (0.0, 0.0, 0.0) if p is None else tuple(num(p, c) * LUNIT[p.get('unit', 'mm')] for c in 'xyz')
    r = e.find('rotation')
    if r is None and e.find('rotationref') is not None:
        r = DEF[e.find('rotationref').get('ref')]
    if r is not None:
        assert all(abs(num(r, c)) < 1e-12 for c in 'xyz'), 'rotations are not supported'
    assert abs(xyz[0]) < 1e-9 and abs(xyz[1]) < 1e-9, 'only translations along z are supported'
    return xyz


def iv_union(A, B):
    out = []
    for a, b in sorted(A + B):
        if out and a <= out[-1][1] + 1e-9:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def iv_sub(A, B):
    out = []
    for a, b in A:
        segs = [(a, b)]
        for c, d in B:
            new = []
            for x, y in segs:
                if d <= x or c >= y:
                    new.append((x, y)); continue
                if c > x: new.append((x, c))
                if d < y: new.append((d, y))
            segs = new
        out += segs
    return [(x, y) for x, y in out if y - x > 1e-7]


def iv_int(A, B):
    out = []
    for a, b in A:
        for c, d in B:
            lo, hi = max(a, c), min(b, d)
            if hi - lo > 1e-7: out.append((lo, hi))
    return out


class Solid:
    """Axisymmetric solid: iv(z) -> list of radial intervals in local coordinates."""

    def __init__(self, name):
        e = SOL[name]
        self.name, self.tag, self.e = name, e.tag, e
        self.ells = []          # (z offset, c) of ellipsoids inside (for dense sampling near their poles)
        if e.tag == 'tube':
            self.rmin, self.rmax, self.h = length(e, 'rmin'), length(e, 'rmax'), length(e, 'z')
            dphi = num(e, 'deltaphi') * AUNIT[e.get('aunit', 'rad')]
            assert abs(dphi - 360) < 1e-6, f'{name}: only full tubes supported'
            self.zlo, self.zhi = -self.h/2, self.h/2
        elif e.tag == 'ellipsoid':
            self.a, b, self.c = length(e, 'ax'), length(e, 'by'), length(e, 'cz')
            assert abs(self.a - b) < 1e-9, f'{name}: ax != by'
            z1, z2 = length(e, 'zcut1'), length(e, 'zcut2')
            if z1 == 0 and z2 == 0:     # Geant4: both zero -> no cut
                z1, z2 = -self.c, self.c
            self.z1, self.z2 = z1, z2
            self.zlo, self.zhi = max(-self.c, z1), min(self.c, z2)
            self.ells = [(0.0, self.c)]
        elif e.tag in ('union', 'subtraction', 'intersection'):
            self.A = Solid(e.find('first').get('ref'))
            self.B = Solid(e.find('second').get('ref'))
            self.dz = position_of(e)[2]
            self.ells = self.A.ells + [(o + self.dz, c) for o, c in self.B.ells]
            if e.tag == 'union':
                self.zlo, self.zhi = min(self.A.zlo, self.B.zlo + self.dz), max(self.A.zhi, self.B.zhi + self.dz)
            elif e.tag == 'subtraction':
                self.zlo, self.zhi = self.A.zlo, self.A.zhi
            else:
                self.zlo, self.zhi = max(self.A.zlo, self.B.zlo + self.dz), min(self.A.zhi, self.B.zhi + self.dz)
        else:
            raise NotImplementedError(f'{name}: solid type {e.tag}')

    @property
    def bps(self):
        if self.tag in ('tube', 'ellipsoid'):
            return [self.zlo, self.zhi]
        return self.A.bps + [b + self.dz for b in self.B.bps]

    def iv(self, z):
        if self.tag in ('tube', 'ellipsoid'):
            if not (self.zlo - 1e-9 <= z <= self.zhi + 1e-9): return []
            if self.tag == 'tube': return [(self.rmin, self.rmax)]
            return [(0.0, self.a * math.sqrt(max(0.0, 1 - (z/self.c)**2)))]
        A, B = self.A.iv(z), self.B.iv(z - self.dz)
        return {'union': iv_union, 'subtraction': iv_sub, 'intersection': iv_int}[self.tag](A, B)

    def profile(self, z0=0.0):
        """Right-hand (x >= 0) section polygons in the x-z plane, shifted by z0."""
        zs = set()
        for b in self.bps: zs.update([b, b - 1e-6, b + 1e-6])
        for o, c in self.ells: zs.update(o + c*np.cos(np.linspace(0, np.pi, 1441)))
        zs.update(np.linspace(self.zlo, self.zhi, 400))
        zs = sorted(z for z in zs if self.zlo - 1e-9 <= z <= self.zhi + 1e-9)
        runs, cur = [], []
        for z in zs:
            I = self.iv(z)
            assert len(I) <= 1, f'{self.name}: more than one radial interval at z={z}: {I}'
            if I: cur.append((z, *I[0]))
            elif cur: runs.append(cur); cur = []
        if cur: runs.append(cur)
        polys = []
        for r in runs:
            P = np.array([(b, z) for z, a, b in r] + [(a, z) for z, a, b in reversed(r)])
            P[:, 1] += z0
            polys.append(simplify(P))
        return polys

    def volume(self):
        zs = set(np.linspace(self.zlo, self.zhi, 20001))
        for o, c in self.ells: zs.update(o + c*np.cos(np.linspace(0, np.pi, 20001)))
        for b in self.bps: zs.update([b - 1e-7, b + 1e-7])
        zs = np.array(sorted(z for z in zs if self.zlo <= z <= self.zhi))
        A = np.array([sum(math.pi*(b*b - a*a) for a, b in self.iv(z)) for z in zs])
        return float(np.trapezoid(A, zs))      # mm^3


def simplify(P, tol=1e-6):
    keep = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = keep[-1], P[i], P[i+1]
        if np.hypot(*(b - a)) < 1e-7: continue
        cr = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
        if abs(cr) > tol * max(1.0, np.hypot(*(c - a))): keep.append(b)
    keep.append(P[-1])
    return np.array(keep)


# structure / placements
VOL = {}
for v in root.find('structure'):
    aux = {a.get('auxtype'): a.get('auxvalue') for a in v.findall('auxiliary')}
    VOL[v.get('name')] = dict(mat=v.find('materialref').get('ref'), solid=v.find('solidref').get('ref'),
                              color=aux.get('rmg_color'), pvs=[(p.get('name'), p.find('volumeref').get('ref'),
                                                                position_of(p)[2]) for p in v.findall('physvol')])
WORLD = root.find('setup').find('world').get('ref')
PLACED = {}                       # pv name -> dict(lv, solid(Solid), mat, z0)


def place(lv, z0):
    for pv, sub, dz in VOL[lv]['pvs']:
        PLACED[pv] = dict(lv=sub, s=Solid(VOL[sub]['solid']), mat=VOL[sub]['mat'], z0=z0 + dz, color=VOL[sub]['color'])
        place(sub, z0 + dz)


place(WORLD, 0.0)
RHO = {'G4_STAINLESS-STEEL': 8.00, 'G4_lAr': 1.396, 'G4_Ar': 1.66201e-3}     # g/cm^3 (Geant4 NIST)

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

for k, p in PLACED.items():
    p['prof'] = p['s'].profile(p['z0'])
    p['V'] = p['s'].volume()
    p['m'] = p['V'] * 1e-3 * RHO[p['mat']] * 1e-3          # mm^3 -> cm^3 -> g -> kg
VLm, VLd = Lm.volume(), Ld.volume()
print('analytic check  LAr cyl %.3f L (exact %.3f), dish %.3f L (exact %.3f)'
      % (VLm/1e6, math.pi*Lm.rmax**2*Lm.h/1e6, VLd/1e6, 2/3*math.pi*Ld.a**2*Ld.c/1e6))


# ----------------------------------------------------------------------------------------------------------
# drawing helpers
# ----------------------------------------------------------------------------------------------------------
STEEL_FC, LAR_FC, GAR_FC = '#f2f2f2', '#cfe6f7', '#f6dff6'
HATCH = ['////', '\\\\\\\\', '////', '\\\\\\\\']


def draw_profile(v, polys, kind, hi=0, z=2, mirror=True, outline=True):
    ax = v.ax
    sides = (1, -1) if mirror else (1,)
    for sgn in sides:
        for P in polys:
            Q = P.copy(); Q[:, 0] *= sgn
            Pp = v.Pa(Q)
            path = Path(np.vstack([Pp, Pp[:1]]), [Path.MOVETO] + [Path.LINETO]*(len(Pp)-1) + [Path.CLOSEPOLY])
            if kind == 'steel':
                p = PathPatch(path, fc=STEEL_FC, ec='0.3', lw=0, hatch=HATCH[hi % 4], zorder=z)
            else:
                p = PathPatch(path, fc=LAR_FC if kind == 'lar' else GAR_FC, ec='none', lw=0, zorder=z-1)
            ax.add_patch(v._clip(p))
            if not outline: continue
            # outline, without the edges lying on the axis (x = 0) where both halves join
            C = np.vstack([Q, Q[:1]])
            lines, cur = [], [C[0]]
            for a, b in zip(C[:-1], C[1:]):
                if mirror and abs(a[0]) < 1e-6 and abs(b[0]) < 1e-6:
                    if len(cur) > 1: lines.append(np.array(cur))
                    cur = [b]
                else:
                    cur.append(b)
            if len(cur) > 1: lines.append(np.array(cur))
            lw = LW_VIS*0.75 if kind == 'steel' else LW_VIS*0.5
            ax.add_collection(v._clip(LineCollection([v.Pa(l) for l in lines], colors='k', linewidths=lw,
                                                     zorder=z+1, capstyle='round', joinstyle='round')))


def draw_assembly(v, which=None, seam=True):
    hi = 0
    for name, p in PLACED.items():
        if which and name not in which: continue
        kind = {'G4_STAINLESS-STEEL': 'steel', 'G4_lAr': 'lar', 'G4_Ar': 'gar'}[p['mat']]
        draw_profile(v, p['prof'], kind, hi=hi)
        hi += kind == 'steel'
    if seam and (which is None or 'Lar_p' in which):
        phantom(v, (-Ld.a, zseam), (Ld.a, zseam))


def phantom(v, p1, p2):
    A, B = v.P(*p1), v.P(*p2)
    v.ax.add_line(v._clip(plt.Line2D([A[0], B[0]], [A[1], B[1]], color='0.25', lw=LW_THIN,
                                     ls=(0, (10, 1.5, 1.5, 1.5, 1.5, 1.5)), zorder=5)))


def title(v, x, y, text, ha='center', size=TXT):
    v.ax.text(*v.P(x, y), text, fontsize=size, weight='bold', ha=ha, va='bottom')


def fmt(x, nd=1):
    return '{:.0f}'.format(x) if abs(x - round(x)) < 0.05 else ('{:.%df}' % nd).format(x)


class GSheet(Sheet):
    pdf = None

    def title_block(self, title_, subtitle, dwg_no, scale, sheet):
        a = self.ax
        w, h = 180, 48
        x0, y0 = self.W-10-w, 10
        a.add_patch(Rectangle((x0, y0), w, h, fill=True, fc='white', ec='k', lw=LW_FRAME, zorder=20))
        rows = [y0+h-14, y0+h-24, y0+h-34]
        for r in rows: a.plot([x0, x0+w], [r, r], 'k', lw=LW_THIN, zorder=21)
        a.text(x0+3, y0+h-7, title_, fontsize=5*PT, weight='bold', va='center', zorder=21)
        a.text(x0+3, rows[0]-5, subtitle, fontsize=TXT, va='center', zorder=21)
        cells = [('Scale', scale), ('Units', 'mm'), ('Sheet', sheet), ('Size', self.size)]
        cw = w/len(cells)
        for i, (k, val) in enumerate(cells):
            cx = x0 + i*cw
            if i: a.plot([cx, cx], [rows[2], rows[1]], 'k', lw=LW_THIN, zorder=21)
            a.text(cx+1.5, rows[1]-2.2, k, fontsize=1.8*PT, va='center', color='0.3', zorder=21)
            a.text(cx+cw/2, rows[1]-6.2, val, fontsize=TXT, va='center', ha='center', zorder=21)
        a.text(x0+3, rows[2]-2.5, 'Drawing no.', fontsize=1.8*PT, va='center', color='0.3', zorder=21)
        a.text(x0+3, rows[2]-7.5, dwg_no, fontsize=TXT, va='center', weight='bold', zorder=21)
        a.plot([x0+70, x0+70], [y0, rows[2]], 'k', lw=LW_THIN, zorder=21)
        a.text(x0+73, rows[2]-3, f'Source: {os.path.basename(GDML)} (pyg4ometry / pygeomtools)', fontsize=2.0*PT, va='center', zorder=21)
        a.text(x0+73, rows[2]-7.2, f'Generated {TODAY} from the GDML solids (exact x–z sections).', fontsize=2.0*PT, va='center', zorder=21)
        a.text(x0+73, rows[2]-11.0, 'GDML world coordinates, z up. Nominal values, no tolerances.', fontsize=2.0*PT, va='center', zorder=21)

    def save(self, path_noext):
        self.fig.savefig(path_noext + '.pdf')
        self.fig.savefig(path_noext + '.svg')
        self.fig.savefig(path_noext + '.png', dpi=200)
        if GSheet.pdf is not None: GSheet.pdf.savefig(self.fig)
        plt.close(self.fig)


def kg(p): return '{:.1f}'.format(p['m']) if p['m'] >= 0.1 else '{:.2f}'.format(p['m'])
def litre(V): return '{:.1f}'.format(V/1e6)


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
    v.dim((-W.rmin, -100), (W.rmin, -100), 'h', off=0, prefix='Ø', tpos=0.62)
    # ordinates (heights in world z)
    ordinates(v, [(-L.rmax, zl1, 'lid top'), (-W.rmax, zw1, 'wall top = GAr top'), (-Lm.rmax, zlar_top, 'LAr level'),
                  (-W.rmax, 0.0, 'world origin'), (-W.rmax, zw0, 'dish seam'), (-1, zb_in, 'LAr bottom'),
                  (-1, zb_out, 'vessel bottom')], xcol=-830, header='z [mm]')
    # balloons
    for n, p, b in [(1, (-W.rmax, 100), (90, 190)),
                    (2, (-Bo.a*0.6, zb - Bo.c*0.8), (95, 114)),
                    (3, (-L.rmax + 20, (zl0 + zl1)/2), (105, 250)),
                    (4, (330, -480), (175, 140)),
                    (5, (320, 260), (175, 210))]:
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
    rows = [
        ['1', 'Cryo_inner_wall_p', 'tube', 'stainless steel', f'Ø{fmt(2*W.rmax)}/Ø{fmt(2*W.rmin)} × {fmt(W.h)}', fmt(P_wall['z0']), litre(P_wall['V']), kg(P_wall)],
        ['2', 'Cryo_inner_bottom_p', 'ellipsoid − ellipsoid', 'stainless steel', f'a {fmt(Bo.a)}/{fmt(Bi.a)}, c {fmt(Bo.c)}/{fmt(Bi.c)}', fmt(zb), litre(P_bot['V']), kg(P_bot)],
        ['3', 'Cryo_lid_p', 'tube', 'stainless steel', f'Ø{fmt(2*L.rmax)} × {fmt(L.h)}', fmt(P_lid['z0']), litre(P_lid['V']), kg(P_lid)],
        ['4', 'Lar_p', 'union (4a ∪ 4b)', 'G4_lAr', f'see 4a, 4b', fmt(P_lar['z0']), litre(P_lar['V']), kg(P_lar)],
        ['4a', '  lar_main_s', 'tube', 'G4_lAr', f'Ø{fmt(2*Lm.rmax)} × {fmt(Lm.h)}', fmt(P_lar['z0']), litre(VLm), '{:.1f}'.format(VLm*1.396e-6)],
        ['4b', '  Lar_bottom_s', 'ellipsoid (half)', 'G4_lAr', f'a {fmt(Ld.a)}, c {fmt(Ld.c)}', fmt(zseam), litre(VLd), '{:.1f}'.format(VLd*1.396e-6)],
        ['5', 'Gar_p', 'tube', 'G4_Ar (gas)', f'Ø{fmt(2*G.rmax)} × {fmt(G.h)}', fmt(P_gar['z0']), litre(P_gar['V']), kg(P_gar)],
    ]
    table(sh.ax, 228, 190, ['No.', 'Physical volume', 'Solid', 'Material', 'Dimensions', 'z', 'V [L]', 'm [kg]'], rows,
          [7, 31, 30, 24, 42, 10, 13, 13], rowh=5.0, size=2.1*PT)
    sh.note(228, 147, 'NOTES\n'
            '1. Section A–A in the x–z plane (y = 0); all solids are rotationally symmetric about z.\n'
            '2. z = placement position of the volume (centre of the tube / union origin / dish seam).\n'
            '3. Masses from Geant4 NIST densities: steel 8.00, LAr 1.396, GAr 0.00166 g/cm³.\n'
            '4. LAr (4) is one volume, the union of cylinder 4a and dish 4b; joint shown dash-dotted.\n'
            '5. All placements are in World_l (no mother/daughter nesting). Wall, lid and bottom\n'
            '    touch, as do LAr, GAr and steel (checked: no overlaps).',
            size=2.1*PT)
    sh.projection_symbol(395, 68)
    sh.title_block('LArA – GDML GEOMETRY', 'General arrangement: cryostat, LAr and GAr volumes', 'LARA-GDML-01', '1:10, 1:20', '1 / 3')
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
    draw_assembly(v, which=('Lar_p', 'Gar_p'))
    v.centerline((0, zlar_bot), (0, zg1), ext=6)
    v.dim((Lm.rmax, zseam), (Lm.rmax, zlar_top), 'v', off=8)
    v.dim((Lm.rmax, zg0), (Lm.rmax, zg1), 'v', off=8)
    v.dim((0, zlar_bot), (Ld.a, zseam), 'v', off=8 + Ld.a/10 - Ld.a/10)
    v.dim((0, zlar_bot), (Lm.rmax, zlar_top), 'v', off=20)
    v.dim((-G.rmax, zg1), (G.rmax, zg1), 'h', off=7, prefix='Ø')
    v.dim((-Lm.rmax, 0), (Lm.rmax, 0), 'h', off=0, prefix='Ø', tpos=0.62)
    ordinates(v, [(-G.rmax, zg1, 'GAr top'), (-G.rmax, zg0, 'LAr level'), (-Lm.rmax, zseam, 'seam 4a/4b'),
                  (-1, zlar_bot, 'LAr bottom')], xcol=-700, header='z [mm]')
    for n, p in [('5', (-280, (zg0 + zg1)/2)), ('4a', (-280, (zseam + zlar_top)/2)), ('4b', (0, zseam - 120))]:
        x, y = v.P(*p)
        v.ax.text(x, y, n, fontsize=5*PT, weight='bold', ha='center', va='center', zorder=9,
                  path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
    v.leader((-Ld.a*0.6, zseam), 4, -9, 'joint of the union\n(not a volume boundary)', dot=True, size=TXT_S)
    v.leader((0, P_lar['z0']), 10, 6, f'Lar_p origin z = {fmt(P_lar["z0"])}', dot=True, size=TXT_S)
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

    rows = []
    for n, nm, p_, V, m, z0_, z1_ in [
            ('4a', 'LAr, cylinder part', None, VLm, VLm*1.396e-6, zseam, zlar_top),
            ('4b', 'LAr, dish part', None, VLd, VLd*1.396e-6, zlar_bot, zseam),
            ('4', 'Lar_p total', P_lar, P_lar['V'], P_lar['m'], zlar_bot, zlar_top),
            ('5', 'Gar_p', P_gar, P_gar['V'], P_gar['m'], zg0, zg1)]:
        rows.append([n, nm, 'G4_Ar' if n == '5' else 'G4_lAr', f'{fmt(z0_)} … {fmt(z1_)}', fmt(z1_ - z0_), litre(V),
                     '{:.1f}'.format(m) if m > 1 else '{:.3f}'.format(m)])
    table(sh.ax, 240, 182, ['No.', 'Volume', 'Material', 'z range', 'height', 'V [L]', 'm [kg]'], rows,
          [9, 36, 20, 30, 15, 16, 16], rowh=5.0, size=2.1*PT)
    sh.note(240, 152, 'NOTES\n'
            f'1. LAr fill: {fmt(zlar_top - zseam)} above the dish seam, {fmt(zlar_top - zlar_bot)} above the lowest point.\n'
            f'2. GAr fills the rest of the vessel up to the lid (z = {fmt(zg1)}).\n'
            '3. Both argon volumes touch the steel inner surfaces (Ø1000, dish a = 500, c = 250).\n'
            '4. Densities (Geant4 NIST): G4_lAr 1.396 g/cm³, G4_Ar 1.662 mg/cm³ (gas at STP).',
            size=2.1*PT)
    sh.title_block('LArA – GDML GEOMETRY', 'Argon volumes: LAr (4 = 4a ∪ 4b) and GAr (5)', 'LARA-GDML-03', '1:10, 1:20', '3 / 3')
    sh.save(os.path.join(OUT, 'gdml_sheet3_argon'))


with PdfPages(os.path.join(OUT, 'LArA_gdml_drawings.pdf')) as pdf:
    GSheet.pdf = pdf
    sheet1(); sheet2(); sheet3()
print('written to', OUT)

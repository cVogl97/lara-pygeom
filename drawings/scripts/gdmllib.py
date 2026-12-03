"""Shared GDML machinery for the drawing scripts (make_gdml_drawings.py, make_pmt_drawing.py).

All solids must be rotationally symmetric about z (tube with full phi, ellipsoid with ax == by, full-phi
genericPolycone, booleans of those) and translated along z only -- asserted while parsing.  Sections are then
exact: for every z a solid is a set of radial intervals, booleans are interval operations.

Usage:  from gdmllib import *;  load_gdml(path)   -> fills SOL, DEF, VOL, PLACED, RHO in place."""
import os, math, datetime
import xml.etree.ElementTree as ET
import numpy as np

from sheetlib import *                                        # noqa: F401,F403

TODAY = datetime.date.today().isoformat()
GDML = None                       # path of the loaded file (title block)
SOL, DEF, VOL, PLACED = {}, {}, {}, {}
RHO = {'G4_STAINLESS-STEEL': 8.00, 'G4_lAr': 1.396, 'G4_Ar': 1.66201e-3,      # g/cm^3 (Geant4 NIST)
       'G4_Al': 2.699, 'G4_Galactic': 1e-25}
KIND = {'G4_lAr': 'lar', 'liquidargon': 'lar', 'G4_Ar': 'gar', 'gaseousargon': 'gar', 'G4_Galactic': 'vac'}

# ----------------------------------------------------------------------------------------------------------
# GDML parsing
# ----------------------------------------------------------------------------------------------------------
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
        elif e.tag == 'genericPolycone':
            dphi = num(e, 'deltaphi') * AUNIT[e.get('aunit', 'rad')]
            assert abs(dphi - 360) < 1e-6, f'{name}: only full polycones supported'
            u = LUNIT[e.get('lunit', 'mm')]
            self.rz = [(num(p, 'r') * u, num(p, 'z') * u) for p in e.findall('rzpoint')]
            zz = [z for r, z in self.rz]
            self.zlo, self.zhi = min(zz), max(zz)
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
        if self.tag == 'genericPolycone':
            return sorted({z for r, z in self.rz})
        return self.A.bps + [b + self.dz for b in self.B.bps]

    def iv(self, z):
        if self.tag in ('tube', 'ellipsoid'):
            if not (self.zlo - 1e-9 <= z <= self.zhi + 1e-9): return []
            if self.tag == 'tube': return [(self.rmin, self.rmax)]
            return [(0.0, self.a * math.sqrt(max(0.0, 1 - (z/self.c)**2)))]
        if self.tag == 'genericPolycone':
            # scanline through the closed (r, z) polygon -> sorted crossings pair up into intervals
            xs, n = [], len(self.rz)
            for i in range(n):
                (r1, z1), (r2, z2) = self.rz[i], self.rz[(i + 1) % n]
                if (z1 <= z < z2) or (z2 <= z < z1):
                    xs.append(r1 + (z - z1) * (r2 - r1) / (z2 - z1))
            if not xs and abs(z - self.zhi) < 1e-9:      # top cap (half-open rule misses it)
                return self.iv(z - 1e-9)
            xs.sort()
            return [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2) if xs[i + 1] - xs[i] > 1e-7]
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


def place(lv, z0):
    for pv, sub, dz in VOL[lv]['pvs']:
        PLACED[pv] = dict(lv=sub, s=Solid(VOL[sub]['solid']), mat=VOL[sub]['mat'], z0=z0 + dz, color=VOL[sub]['color'])
        place(sub, z0 + dz)


def load_gdml(path):
    """Parse the file, place every physical volume (world z) and compute sections, volumes and masses."""
    global GDML
    GDML = path
    root = ET.parse(path).getroot()
    SOL.update({e.get('name'): e for e in root.find('solids')})
    DEF.update({e.get('name'): e for e in (root.find('define') if root.find('define') is not None else [])})
    for v in root.find('structure').findall('volume'):      # skip <skinsurface>/<bordersurface>
        aux = {a.get('auxtype'): a.get('auxvalue') for a in v.findall('auxiliary')}
        VOL[v.get('name')] = dict(mat=v.find('materialref').get('ref'), solid=v.find('solidref').get('ref'),
                                  color=aux.get('rmg_color'), pvs=[(p.get('name'), p.find('volumeref').get('ref'),
                                                                    position_of(p)[2]) for p in v.findall('physvol')])
    place(root.find('setup').find('world').get('ref'), 0.0)
    for m in root.find('materials').findall('material'):                      # custom materials: <D value=.. unit=..>
        d = m.find('D')
        if d is not None:
            RHO[m.get('name')] = float(d.get('value')) * {'g/cm3': 1.0, 'kg/m3': 1e-3, 'mg/cm3': 1e-3}[d.get('unit', 'g/cm3')]
    for k, p in PLACED.items():
        p['prof'] = p['s'].profile(p['z0'])
        p['Vsolid'] = p['s'].volume()
    for k, p in PLACED.items():
        # Geant4 fills a mother with its material only outside its daughters -> net volume and mass
        p['V'] = p['Vsolid'] - sum(PLACED[d]['Vsolid'] for d, _, _ in VOL[p['lv']]['pvs'])
        p['m'] = p['V'] * 1e-3 * RHO[p['mat']] * 1e-3          # mm^3 -> cm^3 -> g -> kg


def daughters(pv):
    """placed daughters of a physical volume, each as its PLACED dict plus pv=name."""
    return [PLACED[d] | dict(pv=d) for d, _, _ in VOL[PLACED[pv]['lv']]['pvs']]


# ----------------------------------------------------------------------------------------------------------
# drawing helpers
# ----------------------------------------------------------------------------------------------------------
STEEL_FC, LAR_FC, GAR_FC, CATHODE_FC = '#f2f2f2', '#cfe6f7', '#f6dff6', '#e9a33a'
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
                fc = {'lar': LAR_FC, 'gar': GAR_FC, 'vac': 'white', 'cathode': CATHODE_FC}[kind]
                p = PathPatch(path, fc=fc, ec='none', lw=0, zorder=z if kind in ('vac', 'cathode') else z-1)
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


def small(x):
    """1 decimal from 0.1 up, else 2 significant digits without exponent (thin foils); ≈ 0 for vacuum."""
    if x >= 0.1: return '{:.1f}'.format(x)
    if x < 1e-7: return '≈ 0'
    return np.format_float_positional(x, precision=2, unique=False, fractional=False, trim='-')


def kg(p): return small(p['m'])
def litre(V): return small(V/1e6)


def rmax_of(s):
    """largest radius of a solid (tube, ellipsoid, polycone)."""
    return {'tube': lambda: s.rmax, 'ellipsoid': lambda: s.a, 'genericPolycone': lambda: max(r for r, z in s.rz)}[s.tag]()


def dims(p):
    s = p['s']
    if s.tag == 'tube': return f'Ø{fmt(2*s.rmax)} × ' + (fmt(s.h) if s.h >= 1 else f'{s.h:g}')   # foils: 0.05, 0.0006
    return f'Ø{fmt(2*rmax_of(s))} × {fmt(s.zhi - s.zlo)}  ({len(s.rz)} rz pts)'


def rho_txt():
    """'material density, ...' for all placed materials, in placement order."""
    return ', '.join(f'{m} {RHO[m]:g}' for m in dict.fromkeys(p['mat'] for p in PLACED.values()))

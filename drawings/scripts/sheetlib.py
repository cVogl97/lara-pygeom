"""Minimal ISO-style technical drawing toolkit on top of matplotlib.
Paper coordinates are millimetres; each View maps model mm -> paper mm by a scale."""
import os, pickle, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle, Rectangle, Polygon, FancyArrow
import matplotlib.patheffects as pe

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache')
PT = 72/25.4          # pt per mm
LW_VIS = 0.35*PT      # visible edges
LW_THIN = 0.18*PT     # dims, hatch, hidden, centre
LW_FRAME = 0.5*PT
TXT = 3.5*PT          # 3.5 mm text height
TXT_S = 2.5*PT
ARROW = 3.0           # arrow length mm
plt.rcParams.update({'font.family': 'DejaVu Sans', 'hatch.linewidth': 0.13*PT,
                     'pdf.fonttype': 42, 'svg.fonttype': 'none'})
DIMC = '#000000'


def load(name):
    return pickle.load(open(os.path.join(CACHE, name + '.pkl'), 'rb'))


class Sheet:
    SIZES = {'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}

    def __init__(self, size='A3'):
        self.W, self.H = self.SIZES[size]
        self.size = size
        self.fig = plt.figure(figsize=(self.W/25.4, self.H/25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W); self.ax.set_ylim(0, self.H)
        self.ax.set_aspect('equal'); self.ax.axis('off')
        self._frame()

    def _frame(self):
        a = self.ax
        a.add_patch(Rectangle((20, 10), self.W-30, self.H-20, fill=False, lw=LW_FRAME*1.4))
        # centring marks
        for x, y, dx, dy in [(self.W/2, 10, 0, -5), (self.W/2, self.H-10, 0, 5), (20, self.H/2, -5, 0), (self.W-10, self.H/2, 5, 0)]:
            a.plot([x, x+dx], [y, y+dy], 'k', lw=LW_FRAME)

    def title_block(self, title, subtitle, dwg_no, scale, sheet, extra=None):
        a = self.ax
        w, h = 180, 48
        x0, y0 = self.W-10-w, 10
        a.add_patch(Rectangle((x0, y0), w, h, fill=True, fc='white', ec='k', lw=LW_FRAME))
        rows = [y0+h-14, y0+h-24, y0+h-34]
        a.plot([x0, x0+w], [rows[0], rows[0]], 'k', lw=LW_THIN)
        a.plot([x0, x0+w], [rows[1], rows[1]], 'k', lw=LW_THIN)
        a.plot([x0, x0+w], [rows[2], rows[2]], 'k', lw=LW_THIN)
        a.text(x0+3, y0+h-7, title, fontsize=5*PT, weight='bold', va='center')
        a.text(x0+3, rows[0]-5, subtitle, fontsize=TXT, va='center')
        # cells row 2
        cells = [('Scale', scale), ('Units', 'mm'), ('Sheet', sheet), ('Size', self.size)]
        cw = w/len(cells)
        for i, (k, v) in enumerate(cells):
            cx = x0 + i*cw
            if i: a.plot([cx, cx], [rows[2], rows[1]], 'k', lw=LW_THIN)
            a.text(cx+1.5, rows[1]-2.2, k, fontsize=1.8*PT, va='center', color='0.3')
            a.text(cx+cw/2, rows[1]-6.2, v, fontsize=TXT, va='center', ha='center')
        a.text(x0+3, rows[2]-2.5, 'Drawing no.', fontsize=1.8*PT, va='center', color='0.3')
        a.text(x0+3, rows[2]-7.5, dwg_no, fontsize=TXT, va='center', weight='bold')
        a.plot([x0+70, x0+70], [y0, rows[2]], 'k', lw=LW_THIN)
        src = extra or 'Source: lara.step  ›  Cryo_Tank_Asm_0914'
        a.text(x0+73, rows[2]-3, src, fontsize=2.0*PT, va='center')
        a.text(x0+73, rows[2]-7.2, 'Generated 2026-11-20 from CAD model (OpenCASCADE HLR).', fontsize=2.0*PT, va='center')
        a.text(x0+73, rows[2]-11.0, 'Nominal model dimensions – no tolerances.', fontsize=2.0*PT, va='center')

    def projection_symbol(self, x, y):
        a = self.ax; s = 1.0
        # first angle (ISO E): cone side view on right, circles on left
        a.add_patch(Circle((x-5, y), 3.0, fill=False, lw=LW_THIN*1.5))
        a.add_patch(Circle((x-5, y), 1.5, fill=False, lw=LW_THIN*1.5))
        a.add_patch(Polygon([[x+1, y-1.5], [x+1, y+1.5], [x+9, y+3], [x+9, y-3]], closed=True, fill=False, lw=LW_THIN*1.5))
        a.plot([x-10, x+11], [y, y], 'k', lw=LW_THIN*0.8, ls=(0, (6, 1.5, 1, 1.5)))
        a.text(x+2, y-5.2, 'first angle', fontsize=1.6*PT, ha='center')

    def note(self, x, y, text, size=TXT_S, **kw):
        self.ax.text(x, y, text, fontsize=size, va='top', ha='left', linespacing=1.5, **kw)

    def save(self, path_noext):
        self.fig.savefig(path_noext + '.pdf')
        self.fig.savefig(path_noext + '.svg')
        self.fig.savefig(path_noext + '.png', dpi=200)
        plt.close(self.fig)


def _hatch_for(i):
    return ['////', '\\\\\\\\', '////', '\\\\\\\\'][i % 4] if i % 2 == 0 else '\\\\\\\\'


class View:
    def __init__(self, sheet, data, ox, oy, scale, clip=None, label=None, z=2):
        """data: pickle dict from compute.py; (ox, oy) paper position of model origin; scale = model/paper.
        clip: None | ('circle', cx, cy, r) | ('rect', x0, y0, x1, y1) in MODEL coords."""
        self.s, self.ax = sheet, sheet.ax
        self.ox, self.oy, self.k = ox, oy, 1.0/scale
        self.scale = scale
        self.clip_patch = None
        if clip is not None:
            if clip[0] == 'circle':
                _, cx, cy, r = clip
                self.clip_patch = Circle(self.P(cx, cy), r*self.k, transform=self.ax.transData, fill=False)
            else:
                _, x0, y0, x1, y1 = clip
                p0 = self.P(x0, y0); p1 = self.P(x1, y1)
                self.clip_patch = Polygon([p0, (p1[0], p0[1]), p1, (p0[0], p1[1])], closed=True, transform=self.ax.transData, fill=False)
                self.ax.add_patch(Polygon([p0, (p1[0], p0[1]), p1, (p0[0], p1[1])], closed=True, fill=False, lw=LW_THIN, ls=(0, (6, 2)), ec='0.3', zorder=9))
        if data is not None:
            self.draw(data, z)

    def P(self, x, y):
        return (self.ox + x*self.k, self.oy + y*self.k)

    def Pa(self, arr):
        return np.c_[self.ox + arr[:, 0]*self.k, self.oy + arr[:, 1]*self.k]

    def _clip(self, art):
        if self.clip_patch is not None:
            art.set_clip_path(self.clip_patch)
        return art

    def draw(self, data, z=2, hidden=True, lar_color='#cfe6f7'):
        ax = self.ax
        # section faces
        for i, sec in enumerate(data.get('secs', [])):
            verts, codes = [], []
            for L in sec['loops']:
                L = self.Pa(L)
                if len(L) < 3: continue
                verts += list(L) + [L[0]]
                codes += [Path.MOVETO] + [Path.LINETO]*(len(L)-1) + [Path.CLOSEPOLY]
            if not verts: continue
            path = Path(verts, codes)
            is_lar = sec['path'].split('/')[-1] == 'LAr'
            if is_lar:
                p = PathPatch(path, fc=lar_color, ec='none', lw=0, zorder=z-1)
            else:
                p = PathPatch(path, fc='#f2f2f2', ec='0.3', lw=0, hatch=_hatch_for(i), zorder=z)
            ax.add_patch(self._clip(p))
        L = data['lines']
        segs = [self.Pa(l) for k in ('vis_sharp', 'vis_outline') for l in L.get(k, [])]
        ax.add_collection(self._clip(LineCollection(segs, colors='k', linewidths=LW_VIS*0.75, zorder=z+1, capstyle='round')))
        if hidden:
            hs = [self.Pa(l) for k in ('hid_sharp', 'hid_outline') for l in L.get(k, [])]
            if hs:
                ax.add_collection(self._clip(LineCollection(hs, colors='0.45', linewidths=LW_THIN*0.8, linestyles=(0, (3, 1.5)), zorder=z)))

    # ---------- annotation helpers (model coordinates in, paper offsets in mm) ----------
    def centerline(self, p1, p2, ext=3):
        a, b = np.array(self.P(*p1)), np.array(self.P(*p2))
        d = (b-a)/np.linalg.norm(b-a)
        a, b = a - d*ext, b + d*ext
        self.ax.plot([a[0], b[0]], [a[1], b[1]], color='k', lw=LW_THIN, ls=(0, (12, 2, 1.5, 2)), zorder=6)

    def centermark(self, c, r_model=None, size=4):
        x, y = self.P(*c)
        h = size if r_model is None else r_model*self.k + 2
        self.ax.plot([x-h, x+h], [y, y], color='k', lw=LW_THIN, ls=(0, (8, 1.5, 1.5, 1.5)), zorder=6)
        self.ax.plot([x, x], [y-h, y+h], color='k', lw=LW_THIN, ls=(0, (8, 1.5, 1.5, 1.5)), zorder=6)

    def circle(self, c, r, **kw):
        kw.setdefault('lw', LW_THIN); kw.setdefault('ls', (0, (8, 1.5, 1.5, 1.5)))
        self.ax.add_patch(Circle(self.P(*c), r*self.k, fill=False, ec='k', zorder=6, **kw))

    def hdim(self, c, p2, value, prefix='Ø', off=0, over=6, tpos=0.6):
        """half dimension (horizontal) for symmetric parts: line from just past the centreline c to p2, one arrow"""
        C = np.array(self.P(*c)); B = np.array(self.P(*p2)); y = B[1] + off
        if off: self.ax.plot([B[0], B[0]], [B[1], y + np.sign(off)*2], color=DIMC, lw=LW_THIN, zorder=7)
        u = np.sign(B[0]-C[0])
        self.ax.plot([C[0]-u*over, B[0]], [y, y], color=DIMC, lw=LW_THIN, zorder=7)
        self._arrow(np.array([B[0], y]), np.array([u, 0.]))
        txt = prefix + ('{:.0f}'.format(value) if abs(value-round(value)) < .05 else '{:.1f}'.format(value))
        self.ax.text(C[0] + (B[0]-C[0])*tpos, y + 1, txt, fontsize=TXT, ha='center', va='bottom', zorder=8,
                     path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])

    def dim(self, p1, p2, orient='h', off=10, text=None, prefix='', suffix='', fmt=None, tpos=0.5, side=None, ext_gap=1.0):
        """Linear dimension between model points p1, p2.
        orient 'h' measures |dx| with a horizontal dim line offset 'off' mm vertically from p1/p2 baseline
        (positive = up); 'v' measures |dy| with line offset horizontally (positive = right);
        'a' aligned (off perpendicular, positive = left of p1->p2)."""
        ax = self.ax
        P1, P2 = np.array(self.P(*p1)), np.array(self.P(*p2))
        if orient == 'h':
            val = abs(p2[0]-p1[0]); base = max(P1[1], P2[1]) if off > 0 else min(P1[1], P2[1])
            yl = base + off
            A, B = np.array([P1[0], yl]), np.array([P2[0], yl])
            e1 = (P1, A); e2 = (P2, B); ang = 0
        elif orient == 'v':
            val = abs(p2[1]-p1[1]); base = max(P1[0], P2[0]) if off > 0 else min(P1[0], P2[0])
            xl = base + off
            A, B = np.array([xl, P1[1]]), np.array([xl, P2[1]])
            e1 = (P1, A); e2 = (P2, B); ang = 90
        else:
            val = float(np.hypot(p2[0]-p1[0], p2[1]-p1[1]))
            d = (P2-P1)/np.linalg.norm(P2-P1); n = np.array([-d[1], d[0]])
            A, B = P1 + n*off, P2 + n*off
            e1 = (P1, A); e2 = (P2, B); ang = np.degrees(np.arctan2(d[1], d[0]))
            if ang > 90.1: ang -= 180
            if ang < -89.9: ang += 180
        # extension lines
        for (s, e) in (e1, e2):
            v = e - s; L = np.linalg.norm(v)
            if L < 1e-6: continue
            u = v/L
            a0 = s + u*min(ext_gap, L); a1 = e + u*2
            ax.plot([a0[0], a1[0]], [a0[1], a1[1]], color=DIMC, lw=LW_THIN, zorder=7)
        if text is None:
            f = fmt or ('{:.0f}' if abs(val-round(val)) < 0.05 else '{:.1f}')
            text = prefix + f.format(val) + suffix
        L = np.linalg.norm(B-A)
        tw = len(text)*TXT/PT*0.62 + 2
        inside = L > 2*ARROW + 1.5 and (L > tw + 2*ARROW or side is None and L > 2*ARROW + 2)
        u = (B-A)/L if L > 0 else np.array([1, 0])
        if inside:
            ax.plot([A[0], B[0]], [A[1], B[1]], color=DIMC, lw=LW_THIN, zorder=7)
            self._arrow(A, u*-1); self._arrow(B, u)
        else:
            ax.plot([A[0]-u[0]*(ARROW+4), B[0]+u[0]*(ARROW+4)], [A[1]-u[1]*(ARROW+4), B[1]+u[1]*(ARROW+4)], color=DIMC, lw=LW_THIN, zorder=7)
            self._arrow(A, u); self._arrow(B, -u)
        # text placement
        n = np.array([-u[1], u[0]])
        if n[1] < 0 or (abs(n[1]) < 1e-9 and n[0] > 0): n = -n
        M = A + (B-A)*tpos
        if not inside and side is None and tw > L:
            # put text beyond B
            M = B + u*(ARROW + 4 + tw/2)
        if side == 'out1':
            M = A - u*(ARROW + 4 + tw/2)
        elif side == 'out2':
            M = B + u*(ARROW + 4 + tw/2)
        T = M + n*1.0
        ax.text(T[0], T[1], text, fontsize=TXT, rotation=ang, ha='center', va='bottom', rotation_mode='anchor', zorder=8,
                path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
        return val

    def _arrow(self, tip, u):
        """filled arrow with tip at 'tip', pointing along u (unit, paper)"""
        u = np.asarray(u, float); n = np.array([-u[1], u[0]])
        b = tip - u*ARROW
        tri = [tip, b + n*ARROW/6, b - n*ARROW/6]
        self.ax.add_patch(Polygon(tri, closed=True, fc=DIMC, ec=DIMC, lw=0.2, zorder=7))

    def leader(self, p, dx, dy, text, dot=False, ha=None, size=TXT):
        x, y = self.P(*p)
        tx, ty = x+dx, y+dy
        ha = ha or ('left' if dx >= 0 else 'right')
        sh = 1.5 if dx >= 0 else -1.5
        tw = len(max(text.split('\n'), key=len))*size/PT*0.6
        self.ax.plot([x, tx, tx + (tw+1)*np.sign(sh)], [y, ty, ty], color=DIMC, lw=LW_THIN, zorder=7)
        if dot:
            self.ax.add_patch(Circle((x, y), 0.6, fc='k', ec='k', zorder=7))
        else:
            u = np.array([x-tx, y-ty]); u /= np.linalg.norm(u)
            self._arrow(np.array([x, y]), u)
        self.ax.text(tx + sh, ty + 0.8, text, fontsize=size, ha=ha, va='bottom', zorder=8,
                     path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])

    def radius_dim(self, c, r, ang_deg, text=None, out=8, prefix='R'):
        """radial dimension: arrow from centre direction to the arc at angle"""
        a = np.radians(ang_deg)
        p = (c[0] + r*np.cos(a), c[1] + r*np.sin(a))
        P = np.array(self.P(*p)); C = np.array(self.P(*c))
        u = (P-C)/np.linalg.norm(P-C)
        Q = P + u*out
        self.ax.plot([C[0], Q[0]], [C[1], Q[1]], color=DIMC, lw=LW_THIN, zorder=7)
        self._arrow(P, u)
        text = text or (prefix + ('{:.0f}'.format(r) if abs(r-round(r)) < .05 else '{:.1f}'.format(r)))
        angt = np.degrees(np.arctan2(u[1], u[0]))
        if angt > 90 or angt < -90: angt += 180; ha = 'right'
        else: ha = 'left'
        self.ax.text(Q[0], Q[1], ' ' + text + ' ', fontsize=TXT, rotation=angt, rotation_mode='anchor', ha=ha, va='center', zorder=8,
                     path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])

    def label(self, x, y, text, size=5*PT, model=False, **kw):
        if model: x, y = self.P(x, y)
        self.ax.text(x, y, text, fontsize=size, ha='center', va='top', weight='bold', **kw)

    def section_mark(self, p1, p2, letter, look):
        """cutting plane line on this view between model points p1,p2; look = paper direction vector of viewing arrows"""
        A, B = np.array(self.P(*p1)), np.array(self.P(*p2))
        self.ax.plot([A[0], B[0]], [A[1], B[1]], color='k', lw=LW_THIN, ls=(0, (12, 2, 1.5, 2)), zorder=6)
        u = (B-A)/np.linalg.norm(B-A)
        lk = np.asarray(look, float)
        for E in (A, B):
            seg0, seg1 = E - u*6*(1 if E is A else -1)*-1, E
            S0 = E + (u*-6 if E is A else u*6)
            self.ax.plot([E[0], E[0] + (-u[0]*6 if E is A else u[0]*6)], [E[1], E[1] + (-u[1]*6 if E is A else u[1]*6)], color='k', lw=LW_FRAME*1.5, zorder=6)
            base = E + (-u*4 if E is A else u*4)
            self._arrow(base + lk*7, lk)
            self.ax.plot([base[0], base[0]+lk[0]*4], [base[1], base[1]+lk[1]*4], color='k', lw=LW_THIN*1.5, zorder=6)
            self.ax.text(*(base + lk*10 + (-u*3 if E is A else u*3)), letter, fontsize=5*PT, ha='center', va='center', weight='bold')

    def detail_circle(self, c, r, letter, lab_off=(1, 1)):
        x, y = self.P(*c)
        self.ax.add_patch(Circle((x, y), r*self.k, fill=False, ec='k', lw=LW_THIN*1.5, zorder=9))
        d = np.array(lab_off, float); d /= np.linalg.norm(d)
        q = np.array([x, y]) + d*(r*self.k + 4)
        self.ax.text(q[0], q[1], letter, fontsize=5*PT, weight='bold', ha='center', va='center')


def ordinates(view, items, xcol, side='left', gap=1.0, minsp=4.6, size=TXT_S, header=None):
    """Ordinate (height) dimensions. items: list of (x_feature, y, tag). xcol model x of the column."""
    ax = view.ax
    X = view.P(xcol, 0)[0]
    items = sorted(items, key=lambda t: t[1])
    ty = []
    for _, y, _ in items:
        p = view.P(0, y)[1]
        if ty and p < ty[-1] + minsp: p = ty[-1] + minsp
        ty.append(p)
    sgn = -1 if side == 'left' else 1
    for (xf, y, tag), tyy in zip(items, ty):
        Fx, Fy = view.P(xf, y)
        k = X - sgn*6
        ax.plot([Fx + sgn*gap, k, X], [Fy, Fy, tyy], color=DIMC, lw=LW_THIN, zorder=7)
        ax.plot([X, X + sgn*2], [tyy, tyy], color=DIMC, lw=LW_THIN, zorder=7)
        val = '{:.0f}'.format(y) if abs(y-round(y)) < .05 else '{:.1f}'.format(y)
        txt = (f'{tag}  {val}' if side == 'left' else f'{val}  {tag}')
        ax.text(X + sgn*3, tyy, txt, fontsize=size, ha='right' if side == 'left' else 'left', va='center', zorder=8,
                path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
    if header:
        ax.text(X + sgn*3, ty[-1] + 7, header, fontsize=size, weight='bold', ha='right' if side == 'left' else 'left', va='center')


def balloon(view, p, bx, by, n, r=3.6):
    """balloon with number n at paper (bx,by), leader to model point p (dot)."""
    ax = view.ax
    x, y = view.P(*p)
    d = np.array([bx-x, by-y]); L = np.linalg.norm(d); u = d/L
    e = np.array([bx, by]) - u*r
    ax.plot([x, e[0]], [y, e[1]], color='k', lw=LW_THIN, zorder=9)
    ax.add_patch(Circle((x, y), 0.6, fc='k', ec='k', zorder=9))
    ax.add_patch(Circle((bx, by), r, fc='white', ec='k', lw=LW_THIN*1.6, zorder=9))
    ax.text(bx, by, str(n), fontsize=TXT, ha='center', va='center', zorder=10)


def table(ax, x0, ytop, cols, rows, widths, rowh=5.0, size=2.3*PT):
    W = sum(widths)
    n = len(rows) + 1
    ax.add_patch(Rectangle((x0, ytop - n*rowh), W, n*rowh, fill=False, lw=LW_FRAME))
    for i in range(1, n):
        ax.plot([x0, x0+W], [ytop - i*rowh]*2, color='k', lw=LW_THIN if i > 1 else LW_FRAME)
    cx = x0
    for w in widths[:-1]:
        cx += w; ax.plot([cx, cx], [ytop, ytop - n*rowh], color='k', lw=LW_THIN)
    for j, row in enumerate([cols] + rows):
        cx = x0
        for w, c in zip(widths, row):
            ax.text(cx + 1.5, ytop - (j+0.5)*rowh, str(c), fontsize=size, va='center', ha='left',
                    weight='bold' if j == 0 else 'normal')
            cx += w

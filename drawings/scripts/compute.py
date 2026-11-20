import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drawlib import *
import time

def leaf(p): return p.split('/')[-1]
def top(p): return p.split('/')[0]
INNER = lambda p: top(p)=='Inner_Shell_ASM' or leaf(p) in ('Thermal_Isolator_G10','Oring_563_10','Oring_547_10')
OUTER = lambda p: top(p) in ('Outer_Shell','Outer_Bot_Shell')
LID   = lambda p: p.startswith('Lid_SYS_ASM/Lid_ASM/')
BASE  = lambda p: top(p) in ('Base_Plate','Inner_Support_Tube','Isolator01_PTFE','Isolator02_PTFE','Guide_Pin','JZF12-20','DS-0216100N','Adapter_Plate')
ALL   = lambda p: True
ZCUT = ((0,0,0),(0,0,1)); XCUT=((0,0,0),(1,0,0))
SPECS = {
 'asm_A':   (ALL,  'front', ZCUT),
 'asm_B':   (ALL,  'side',  XCUT),
 'asm_top': (ALL,  'top',   None),
 'asm_iso': (ALL,  'iso',   None),
 'inner_A': (INNER,'front', ZCUT),
 'inner_B': (INNER,'side',  XCUT),
 'inner_top':(INNER,'top',  None),
 'outer_A': (OUTER,'front', ZCUT),
 'outer_B': (OUTER,'side',  XCUT),
 'outer_top':(OUTER,'top',  None),
 'lid_A':   (LID,  'front', ZCUT),
 'lid_top': (LID,  'top',   None),
 'lid_B':   (LID,  'side',  XCUT),
 'base_A':  (BASE, 'front', ZCUT),
 'base_B':  (BASE, 'side',  XCUT),
 'base_top':(BASE, 'top',   None),
}
def proj2d(P, view):
    N, Vx = VIEWS[view]
    N = np.array(N,float); N/=np.linalg.norm(N); Vx=np.array(Vx,float); Vx/=np.linalg.norm(Vx)
    Y = np.cross(N, Vx)
    return np.c_[P@Vx, P@Y]

def run(name):
    sel, view, cut = SPECS[name]
    t = time.time()
    sh = select(sel)
    paths = [p for p,_ in sh]; shapes = [s for _,s in sh]
    secs = []
    if cut:
        res = halfcut(shapes, *cut)
        shapes = []
        for (p, (s, faces)) in zip(paths, res) if len(res)==len(paths) else []:
            pass
        # halfcut drops fully-removed shapes; redo pairing
        res2 = []
        big = halfcut_pairs(paths, [s for _,s in sh], cut)
        shapes = [s for _,s,_ in big]
        for p, s, faces in big:
            for f in faces or []:
                loops = [proj2d(L, view) for L in face_loops(f)]
                secs.append({'path': p, 'loops': loops})
    lines = hlr(shapes, view, hidden=(view in ('top',) and name!='asm_top'), exact=True)
    pickle.dump({'lines': lines, 'secs': secs, 'view': view, 'paths': paths}, open(os.path.join(CACHE, name+'.pkl'),'wb'))
    print(name, 'done', round(time.time()-t), 's', flush=True)

def halfcut_pairs(paths, shapes, cut):
    out = []
    for p, s in zip(paths, shapes):
        r = halfcut([s], *cut)
        if r: out.append((p, r[0][0], r[0][1]))
    return out

if __name__ == '__main__':
    for n in sys.argv[1:]: run(n)

import json, numpy as np, os, pickle, hashlib
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.TopoDS import TopoDS_Shape, TopoDS, TopoDS_Compound
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE, TopAbs_SOLID
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape, HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir, gp_Pln, gp_Vec
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.GCPnts import GCPnts_QuasiUniformDeflection, GCPnts_TangentialDeflection
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeHalfSpace
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopLoc import TopLoc_Location
from OCP.GeomAbs import GeomAbs_Plane
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

D = os.path.join(os.path.dirname(__file__), "..", "brep")
CACHE = os.path.join(os.path.dirname(__file__), "..", "cache"); os.makedirs(CACHE, exist_ok=True)
META = json.load(open(D+"/meta.json"))

def load_file(f):
    s = TopoDS_Shape(); BRepTools.Read_s(s, os.path.join(D,f), BRep_Builder()); return s

def select(pred):
    return [(m['path'], load_file(m['file'])) for m in META if pred(m['path'])]

def compound(shapes):
    c = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(c)
    for s in shapes: b.Add(c, s)
    return c

def bbox(s):
    b=Bnd_Box(); BRepBndLib.Add_s(s,b,False); return b.Get()

def edge_pts(e, defl=0.2):
    c = BRepAdaptor_Curve(e)
    try:
        d = GCPnts_TangentialDeflection(c, 0.05, defl)
        pts = [d.Value(i) for i in range(1, d.NbPoints()+1)]
    except Exception:
        return None
    return np.array([[p.X(), p.Y()] for p in pts])

# views: name -> (N towards viewer, Vx = screen x)
VIEWS = {
  'front': ((0,0,1), (1,0,0)),   # look along -Z, X right, Y up
  'top':   ((0,1,0), (1,0,0)),   # look down -Y, X right, screen-up = -Z
  'side':  ((1,0,0), (0,0,-1)),  # look along -X, -Z right, Y up
  'iso':   ((1,1,1), (1,0,-1)),
}

def hlr(shapes, view, hidden=False, exact=True, key=None):
    if key:
        fn = os.path.join(CACHE, key+".pkl")
        if os.path.exists(fn): return pickle.load(open(fn,'rb'))
    N, Vx = VIEWS[view] if isinstance(view,str) else view
    proj = HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0), gp_Dir(*N), gp_Dir(*Vx)))
    if exact:
        algo = HLRBRep_Algo()
        for s in shapes: algo.Add(s)
        algo.Projector(proj); algo.Update(); algo.Hide()
        h = HLRBRep_HLRToShape(algo)
    else:
        for s in shapes: BRepMesh_IncrementalMesh(s, 0.5, False, 0.3, True)
        algo = HLRBRep_PolyAlgo()
        for s in shapes: algo.Load(s)
        algo.Projector(proj); algo.Update()
        h = HLRBRep_PolyHLRToShape(); h.Update(algo)
    out = {}
    cats = {'vis_sharp': h.VCompound, 'vis_smooth': h.Rg1LineVCompound, 'vis_outline': h.OutLineVCompound}
    if hidden:
        cats.update({'hid_sharp': h.HCompound, 'hid_outline': h.OutLineHCompound})
    for k, fn_ in cats.items():
        comp = fn_()
        lines = []
        if not comp.IsNull():
            e = TopExp_Explorer(comp, TopAbs_EDGE)
            while e.More():
                p = edge_pts(TopoDS.Edge_s(e.Current()))
                if p is not None and len(p) > 1: lines.append(p)
                e.Next()
        out[k] = lines
    if key: pickle.dump(out, open(fn,'wb'))
    return out

def halfcut(shapes, plane_pt, plane_n):
    """Remove the half of each shape lying on the +n side of the plane. Returns (cut shapes, section faces)"""
    big = 1e4
    n = np.array(plane_n, float)
    # big box on +n side
    p = np.array(plane_pt, float)
    # build box aligned with axes; assumes axis-aligned n
    lo = p - big; hi = p + big
    ax = int(np.argmax(np.abs(n)))
    if n[ax] > 0: lo[ax] = p[ax]
    else: hi[ax] = p[ax]
    box = BRepPrimAPI_MakeBox(gp_Pnt(*lo), gp_Pnt(*hi)).Shape()
    cut, secfaces = [], []
    for s in shapes:
        bb = bbox(s)
        if (n[ax] > 0 and bb[ax] >= p[ax]-1e-6) or (n[ax] < 0 and bb[ax+3] <= p[ax]+1e-6):
            continue  # fully removed
        if (n[ax] > 0 and bb[ax+3] <= p[ax]) or (n[ax] < 0 and bb[ax] >= p[ax]):
            cut.append((s, None)); continue
        op = BRepAlgoAPI_Cut(s, box); op.SetFuzzyValue(1e-5); op.Build()
        if not op.IsDone(): cut.append((s,None)); continue
        r = op.Shape(); faces = []
        e = TopExp_Explorer(r, TopAbs_FACE)
        while e.More():
            f = TopoDS.Face_s(e.Current()); a = BRepAdaptor_Surface(f)
            if a.GetType() == GeomAbs_Plane:
                pl = a.Plane(); d = pl.Axis().Direction(); o = pl.Location()
                if abs(abs(d.X()*n[0]+d.Y()*n[1]+d.Z()*n[2]) - 1) < 1e-6 and abs((o.X()-p[0])*n[0]+(o.Y()-p[1])*n[1]+(o.Z()-p[2])*n[2]) < 1e-4:
                    faces.append(f)
            e.Next()
        cut.append((r, faces))
    return cut

def face_tris(f, defl=0.3):
    BRepMesh_IncrementalMesh(f, defl, False, 0.3, True)
    loc = TopLoc_Location()
    t = BRep_Tool.Triangulation_s(f, loc)
    if t is None: return None
    tr = loc.Transformation()
    P = np.array([[ (q:=t.Node(i).Transformed(tr)).X(), q.Y(), q.Z()] for i in range(1, t.NbNodes()+1)])
    T = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles()+1)]) - 1
    return P, T

def face_loops(f, defl=0.2):
    """boundary loops of a planar face as 3D point arrays"""
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.TopAbs import TopAbs_WIRE
    loops = []
    w = TopExp_Explorer(f, TopAbs_WIRE)
    while w.More():
        wire = TopoDS.Wire_s(w.Current())
        pts = []
        we = BRepTools_WireExplorer(wire, f)
        while we.More():
            e = we.Current(); c = BRepAdaptor_Curve(e)
            try:
                d = GCPnts_TangentialDeflection(c, 0.05, defl)
                ps = [d.Value(i) for i in range(1, d.NbPoints()+1)]
            except Exception: ps=[]
            ps = [[p.X(),p.Y(),p.Z()] for p in ps]
            from OCP.TopAbs import TopAbs_REVERSED
            if e.Orientation() == TopAbs_REVERSED: ps = ps[::-1]
            pts += ps
            we.Next()
        if pts: loops.append(np.array(pts))
        w.Next()
    return loops

import sys, json, re
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.BRepTools import BRepTools
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
step, out = sys.argv[1], sys.argv[2]
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(step); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    n = TDataStd_Name()
    return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), n) else "?"
leaves = []  # (path, name, shape)
def walk(l, loc, path):
    if st.IsReference_s(l):
        ref = TDF_Label(); st.GetReferredShape_s(l, ref)
        walk(ref, loc.Multiplied(st.GetLocation_s(l)), path); return
    nm = name(l).replace('.STEP','')
    p = path+[nm]
    if st.IsAssembly_s(l):
        ch = TDF_LabelSequence(); st.GetComponents_s(l, ch)
        for i in range(1, ch.Length()+1): walk(ch.Value(i), loc, p)
    else:
        leaves.append(("/".join(p), st.GetShape_s(l).Moved(loc)))
roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
for i in range(1, roots.Length()+1): walk(roots.Value(i), TopLoc_Location(), [])
cryo = [(p,s) for p,s in leaves if '/Cryo_Tank_Asm_0914/' in p]
print(len(leaves), len(cryo))
# group by first level under cryo tank and also save individual unique-named leaves
groups = {}
meta = []
for i,(p,s) in enumerate(cryo):
    sub = p.split('/Cryo_Tank_Asm_0914/')[1]
    g = sub.split('/')[0]
    groups.setdefault(g, []).append(s)
    fn = f"leaf_{i:03d}.brep"
    BRepTools.Write_s(s, f"{out}/{fn}")
    meta.append({"path": sub, "file": fn})
json.dump(meta, open(f"{out}/meta.json","w"), indent=1)

# LArA cryostat – technical drawings

Generated from `../../lara.step` (component `Cryo_Tank_Asm_0914`) with OpenCASCADE hidden-line removal.
All dimensions in mm, nominal CAD values (no tolerances). Model Y is vertical; Y = 0 is the floor.

| Sheet | File | Content |
|---|---|---|
| 1 (A2) | sheet1_asm | General arrangement: sections A–A / B–B, heights above floor, parts list |
| 2 | sheet2_inner | Inner (LAr) vessel |
| 3 | sheet3_outer | Outer (vacuum) vessel |
| 4 | sheet4_lid | Lid and ports |
| 5 | sheet5_base | Base plate, support posts, feet |
| 6 | sheet6_plan | Plan view, overall envelope, isometric |

`LArA_cryostat_drawings.pdf` contains all sheets.

## Regenerating
Needs Python with `cadquery-ocp`, `numpy`, `matplotlib` (separate from the pixi env), e.g.
`python -m venv venv && venv/bin/pip install cadquery-ocp matplotlib numpy`.

1. `python scripts/export.py ../../lara.step brep` – exports cryostat parts to BREP (`brep/` must sit next to `scripts/`).
2. `python scripts/compute.py <view ...>` and `python scripts/iso_poly.py` – projections/sections cached in `cache/`
   (the full-assembly views `asm_A`, `asm_B`, `asm_top` take 10–80 min each).
3. `python scripts/sheet_*.py <output-basename>` – writes .pdf/.svg/.png.

# LArA – drawings from the GDML geometry (`gdml/`)

Generated directly from the exported GDML (exact x–z sections; all solids must be axisymmetric and
translated along z only). Needs only `numpy` and `matplotlib`.

| Sheet | File | Content |
|---|---|---|
| 1 (A3) | gdml_sheet1_ga | General arrangement: cryostat, LAr/GAr, PMT, WLSR; parts list with volumes and masses |
| 2 (A3) | gdml_sheet2_steel | Steel parts: wall, bottom head, lid |
| 3 (A3) | gdml_sheet3_argon | Argon volumes |
| 4 (A2) | gdml_sheet4_pmt | PMT: section 1:1, layer details at the apex and the cathode rim, outer profile table |

From the repository root:

    python drawings/scripts/make_gdml_drawings.py lara-geometry.gdml drawings/gdml/   # sheets 1–3 (+ LArA_gdml_drawings.pdf)
    python drawings/scripts/make_pmt_drawing.py   lara-geometry.gdml drawings/gdml/   # sheet 4

`scripts/gdmllib.py` holds the shared GDML parsing (solids, placements, densities) and drawing helpers.

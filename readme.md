# LARA Geometry

Geometry of the **LARA** cryostat at National Taiwan University, written in Python and exported to [GDML](https://gdml.web.cern.ch/).

## Dependencies

The implementation is built on:

- [pyg4ometry](https://github.com/g4edge/pyg4ometry)
- [pygeomtools](https://github.com/legend-exp/pygeomtools)
- [pygeoml200](https://github.com/legend-exp/legend-pygeom-l200)

Optical properties are taken from LEGEND-200 (via [pygeomoptics](https://github.com/legend-exp/legend-pygeom-optics)).

## Usage

Build the geometry with:

```bash
python build_geom.py
```

This writes `lara-geometry.gdml`.
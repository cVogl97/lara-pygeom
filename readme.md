# LARA Geometry

Geometry of the **LARA** cryostat at National Taiwan University, written in Python and exported to [GDML](https://gdml.web.cern.ch/).

## Dependencies

The implementation is built on:

- [pyg4ometry](https://github.com/g4edge/pyg4ometry)
- [pygeomtools](https://github.com/legend-exp/pygeomtools)
- [pygeoml200](https://github.com/legend-exp/legend-pygeom-l200)

Optical properties are taken from LEGEND-200 (via [pygeomoptics](https://github.com/legend-exp/legend-pygeom-optics)).
Some arbitrary choices I had to make:
 - PMT photocathode efficiency is taken from Hamamatsu R7081 which is also a bialkali photocathode with 420 nm peak wavelength, but not the R15424-41 planned for LARA as I could not find efficiency curves for it.
 - PMT glass thickness missing on dataset and assumed around 1mm.
 - Cryostat wall thickness is 10 mm as in CAD model. Seems excessive.
 - GAr does not scintillate, but could be implemented.
 
 Other choices that seem solid to me:
 - PMT glass is LEGEND-like borosilicate
 - TPB on tetratex emission is same as measured for L-200 WLSR sample
 - Copper and steel reflectivity same as in LEGEND.
 - LAr scintillation and optical properties from L-200.

## Usage

Build the geometry with:

```bash
python build_geom.py
```

This writes `lara-geometry.gdml`.
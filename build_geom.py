import pyg4ometry as pg4
import pygeomtools
from pygeomtools.materials import LegendMaterialRegistry

from pygeom_lara.cryostat import place_cryostat
from pygeom_lara.pmt import construct_pmt_solids, place_pmt
from pathlib import Path

# Get the pyg4ometry registry. This registry will keep track of the geometry
reg = pg4.geant4.Registry()
mats = LegendMaterialRegistry(reg)

# Define the (solid) world volume; everything else must be inside
world_s = pg4.geant4.solid.Box('World_s', 5000, 5000, 5000, registry=reg, lunit='mm')
# Define the logical world volume; set material to vacuum, 'G4_Galactic'
world_l = pg4.geant4.LogicalVolume(world_s, 'G4_Galactic', 'World_l', registry=reg)
reg.setWorld(world_l)

# place the cryostat and argon volumes
lar_l, lar_p = place_cryostat(reg, world_l)

# place the PMT in the LAr volume
pmt_solids = construct_pmt_solids(reg)
place_pmt(reg, mats, lar_l, pmt_solids)


pygeomtools.write_pygeom(reg, str(Path(__file__).parent / "geometry.gdml"))
print('Successfully wrote geometry.gdml')
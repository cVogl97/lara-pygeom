import pyg4ometry as pg4
import pygeomtools
from pygeoml200.materials import OpticalMaterialRegistry
from pathlib import Path

from pygeom_lara.cryostat import place_cryostat
from pygeom_lara.pmt import place_pmts
from pygeom_lara.wlsr import place_wlsr

import logging
logging.basicConfig()
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Get the pyg4ometry registry. This registry will keep track of the geometry
reg = pg4.geant4.Registry()
mats = OpticalMaterialRegistry(reg)

# Define the (solid) world volume; everything else must be inside
world_s = pg4.geant4.solid.Box('World_s', 5000, 5000, 5000, registry=reg, lunit='mm')
# Define the logical world volume; set material to vacuum, 'G4_Galactic'
world_l = pg4.geant4.LogicalVolume(world_s, 'G4_Galactic', 'World_l', registry=reg)
reg.setWorld(world_l)

# place the cryostat and argon volumes
lar_l, lar_p = place_cryostat(reg, mats, world_l)
logger.info('Placed cryostat')

# place the PMT in the LAr volume
place_pmts(reg, mats, lar_l)
logger.info('Placed PMT')

# place a WLSR in the LAr volume
place_wlsr(reg, mats, lar_l, lar_p)
logger.info('Placed WLSR')

pygeomtools.write_pygeom(reg, str(Path(__file__).parent / "lara-geometry.gdml"))
logger.info('Wrote GDML file, done!')
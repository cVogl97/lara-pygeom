import pyg4ometry as pg4
import pygeomtools

# Let's define geometry parameters here (values from AI-generated technical drawings based on a CAD model in STEP format, 20 November 2026)
cryo_inner_wall_inner_radius = 1000/2
cryo_inner_wall_outer_radius = 1020/2 # hard to believe; 10mm thick steel seems way too much
cryo_inner_wall_height = 1050 # without 30mm flange thickness



# Get the pyg4ometry registry. This registry will keep track of the geometry
reg = pg4.geant4.Registry()

# Define the (solid) world volume; everything else must be inside
world_s = pg4.geant4.solid.Box('World_s', 5000, 5000, 5000, registry=reg, lunit='mm')
# Define the logical world volume; set material to vacuum, 'G4_Galactic'
world_l = pg4.geant4.LogicalVolume(world_s, 'G4_Galactic', 'World_l', registry=reg)

reg.setWorld(world_l)

# Define the inner cryostat; first the wall, then the bottom
cryo_inner_wall_s = pg4.geant4.solid.Tubs('Cryo_inner_wall_s', 
                                        cryo_inner_wall_inner_radius,
                                        cryo_inner_wall_outer_radius,
                                        cryo_inner_wall_height,
                                        0,
                                        360,
                                        registry=reg,
                                        lunit='mm',
                                        aunit='degree')

cryo_inner_wall_l = pg4.geant4.LogicalVolume(cryo_inner_wall_s, 'G4_STAINLESS-STEEL', 'cryo_inner_wall_l', registry=reg)

cryo_inner_wall_p = pg4.geant4.PhysicalVolume([0, 0, 0], [0, 0, 0], cryo_inner_wall_l, 'Cryo_inner_wall_p', world_l, registry=reg)

pygeomtools.write_pygeom(reg, "geometry.gdml")


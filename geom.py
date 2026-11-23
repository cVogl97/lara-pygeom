import pyg4ometry as pg4
import pygeomtools

# Let's define geometry parameters here (values from AI-generated technical drawings based on a CAD model in STEP format, 20 November 2026)
cryo_inner_wall_inner_radius = 1000/2
cryo_steel_thickness = 10 # TODO: hard to believe; 10mm thick steel seems way too much
cryo_inner_wall_outer_radius = cryo_inner_wall_inner_radius + cryo_steel_thickness 
cryo_inner_wall_height = 1050 + 30 # with 30mm flange thickness on top
cryo_inner_bottom_height = 250
lar_main_fill = 750
color_lar = (0, 0, 1, 0.1)
color_gar = (1, 0.8, 1, 0.3)
cryo_lid_radius = 1160/2


# Get the pyg4ometry registry. This registry will keep track of the geometry
reg = pg4.geant4.Registry()

# Define the (solid) world volume; everything else must be inside
world_s = pg4.geant4.solid.Box('World_s', 5000, 5000, 5000, registry=reg, lunit='mm')
# Define the logical world volume; set material to vacuum, 'G4_Galactic'
world_l = pg4.geant4.LogicalVolume(world_s, 'G4_Galactic', 'World_l', registry=reg)
reg.setWorld(world_l)


# Define the inner cryostat; first the wall, then the bottom
cryo_inner_wall_s = pg4.geant4.solid.Tubs(
    'Cryo_inner_wall_s', 
    cryo_inner_wall_inner_radius,
    cryo_inner_wall_outer_radius,
    cryo_inner_wall_height,
    0,
    360,
    registry=reg,
    lunit='mm',
    aunit='degree',
    nslice=64
)
cryo_inner_wall_l = pg4.geant4.LogicalVolume(cryo_inner_wall_s, 'G4_STAINLESS-STEEL', 'cryo_inner_wall_l', registry=reg)
cryo_inner_wall_p = pg4.geant4.PhysicalVolume([0, 0, 0], [0, 0, 0], cryo_inner_wall_l, 'Cryo_inner_wall_p', world_l, registry=reg)

cryo_inner_bottom_inner_surface_s = pg4.geant4.solid.Ellipsoid(
    'Cryo_inner_bottom_inner_surface_s',
    cryo_inner_wall_inner_radius,
    cryo_inner_wall_inner_radius,
    cryo_inner_bottom_height,
    -cryo_inner_bottom_height,
    1, # to ease subtraction
    registry=reg,
    lunit='mm',
    nslice=64,
    nstack=32
)
cryo_inner_bottom_outer_surface_s = pg4.geant4.solid.Ellipsoid(
    'Cryo_inner_bottom_outer_surface_s',
    cryo_inner_wall_outer_radius,
    cryo_inner_wall_outer_radius,
    cryo_inner_bottom_height + cryo_steel_thickness,
    -(cryo_inner_bottom_height + cryo_steel_thickness),
    0,
    registry=reg,
    lunit='mm',
    nslice=64,
    nstack=32
)
cryo_inner_bottom_s = pg4.geant4.solid.Subtraction(
    'Cryo_inner_bottom_s',
    cryo_inner_bottom_outer_surface_s,
    cryo_inner_bottom_inner_surface_s,
    [[0, 0, 0], [0, 0, 0]],
    registry=reg
)
cryo_inner_bottom_l = pg4.geant4.LogicalVolume(
    cryo_inner_bottom_s, 
    'G4_STAINLESS-STEEL', 
    'cryo_inner_bottom_l', 
    registry=reg
)
cryo_inner_bottom_p = pg4.geant4.PhysicalVolume([0, 0, 0], [0, 0, -cryo_inner_wall_height/2], cryo_inner_bottom_l, 'Cryo_inner_bottom_p', world_l, registry=reg)


# Define cryostat lid (blind flange for now)
cryo_lid_s = pg4.geant4.solid.Tubs(
    'Cryo_lid_s',
    0,
    cryo_lid_radius,
    cryo_steel_thickness,
    0,
    360,
    registry=reg,
    lunit='mm',
    aunit='deg',
    nslice=64
)
cryo_lid_l = pg4.geant4.LogicalVolume(
    cryo_lid_s,
    'G4_STAINLESS-STEEL',
    'Cryo_lid_l',
    registry=reg
)
cryo_lid_p = pg4.geant4.PhysicalVolume(
    [0, 0, 0],
    [0, 0, (cryo_inner_wall_height+cryo_steel_thickness)/2],
    cryo_lid_l,
    'Cryo_lid_p',
    world_l,
    registry=reg
)

# Define liquid argon volumes
lar_main_s = pg4.geant4.solid.Tubs(
    'lar_main_s', 
    0, 
    cryo_inner_wall_inner_radius, 
    lar_main_fill, 
    0, 
    360, 
    registry=reg, 
    lunit='mm', 
    aunit='deg',
    nslice=64
)
lar_bottom_s = pg4.geant4.solid.Ellipsoid(
    'Lar_bottom_s',
    cryo_inner_wall_inner_radius,
    cryo_inner_wall_inner_radius,
    cryo_inner_bottom_height,
    -cryo_inner_bottom_height,
    0,
    registry=reg,
    nslice=64,
    nstack=32
)
lar_s = pg4.geant4.solid.Union(
    'Lar_s',
    lar_main_s,
    lar_bottom_s,
    [[0, 0, 0], [0, 0, -lar_main_fill/2]],
    registry=reg
)

lar_l = pg4.geant4.LogicalVolume(lar_s, 'G4_lAr', 'Lar_l', registry=reg)
lar_p = pg4.geant4.PhysicalVolume(
    [0, 0, 0], [0, 0, -(cryo_inner_wall_height-lar_main_fill)/2], 
    lar_l, 
    'Lar_p', 
    world_l, 
    registry=reg
)
lar_l.pygeom_color_rgba = color_lar


# Define gaseous argon volumes
gar_s = pg4.geant4.solid.Tubs(
    'Gar_s',
    0,
    cryo_inner_wall_inner_radius,
    cryo_inner_wall_height-lar_main_fill,
    0,
    360,
    registry=reg,
    lunit='mm',
    aunit='deg',
    nslice=64
)
gar_l = pg4.geant4.LogicalVolume(gar_s, 'G4_Ar', 'Gar_l', registry=reg)
gar_p = pg4.geant4.PhysicalVolume(
    [0, 0, 0], 
    [0, 0, lar_main_fill/2],
    gar_l,
    'Gar_p',
    world_l,
    registry=reg)
gar_l.pygeom_color_rgba = color_gar

pygeomtools.write_pygeom(reg, "geometry.gdml")
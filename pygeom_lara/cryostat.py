import pyg4ometry as pg4
import pygeomtools
import pygeomoptics

# Let's define geometry parameters here (values from AI-generated technical drawings based on a CAD model in STEP format, 20 November 2026)
cryo_inner_wall_inner_radius = 1000/2
cryo_steel_thickness = 10 # TODO: hard to believe; 10mm thick steel seems way too much
cryo_inner_wall_outer_radius = cryo_inner_wall_inner_radius + cryo_steel_thickness 
cryo_inner_wall_height = 1050 + 30 # with 30mm flange thickness on top
cryo_inner_bottom_height = 250
lar_main_fill = 750
cryo_lid_radius = 1160/2

color_steel = (0.5, 0.5, 0.5, 0.1)
color_lar = (0, 0, 1, 0.1)
color_gar = (1, 0.8, 1, 0.1)


def place_cryostat(reg, mats, world_l):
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
    cryo_inner_wall_l.pygeom_color_rgba = color_steel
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
    cryo_inner_bottom_l.pygeom_color_rgba = color_steel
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
    cryo_lid_l.pygeom_color_rgba = color_steel

    cryo_lid_p = pg4.geant4.PhysicalVolume(
        [0, 0, 0],
        [0, 0, (cryo_inner_wall_height+cryo_steel_thickness)/2],
        cryo_lid_l,
        'Cryo_lid_p',
        world_l,
        registry=reg
    )


    def construct_steel_surface(registry):
        # use LEGEND values for steel reflectivity
        # LARA might have different steel, but hopefully doesn't make a huge difference
        surf = pg4.geant4.solid.OpticalSurface(
            'Steel_surface', finish='polished', model='unified',
            surf_type='dielectric_metal', value=0, registry=registry
        )
        pygeomoptics.steel.pyg4_steel_attach_reflectivity(surf, registry)
        return surf

    # Attach optical surface to steel volumes for reflectivity
    steel_surface = construct_steel_surface(reg)
    for lv in (cryo_inner_wall_l, cryo_inner_bottom_l, cryo_lid_l):
        pg4.geant4.SkinSurface(f'{lv.name}_skin', lv, steel_surface, reg)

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

    lar_l = pg4.geant4.LogicalVolume(lar_s, mats.liquidargon, 'Lar_l', registry=reg)
    lar_l.pygeom_color_rgba = color_lar
    lar_p = pg4.geant4.PhysicalVolume(
        [0, 0, 0], [0, 0, -(cryo_inner_wall_height-lar_main_fill)/2], 
        lar_l, 
        'Lar_p', 
        world_l, 
        registry=reg
    )
    lar_p.set_pygeom_active_detector(pygeomtools.RemageDetectorInfo('scintillator', uid=0))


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
    gar_l = pg4.geant4.LogicalVolume(gar_s, mats.gaseousargon, 'Gar_l', registry=reg)
    gar_l.pygeom_color_rgba = color_gar
    gar_p = pg4.geant4.PhysicalVolume(
        [0, 0, 0], 
        [0, 0, lar_main_fill/2],
        gar_l,
        'Gar_p',
        world_l,
        registry=reg)
    gar_p.set_pygeom_active_detector(pygeomtools.RemageDetectorInfo('scintillator', uid=1))

    return lar_l, lar_p
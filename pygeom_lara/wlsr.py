import pyg4ometry.geant4 as g4
from pygeom_lara.pmt import pmt_apex

# 50 um copper foil for structure
# 254 um Tetratex foil
# 600 nm of TPB coating
from pygeoml200.wlsr import wlsr_cu_thickness, wlsr_ttx_thickness, wlsr_tpb_thickness

wlsr_radius = 350 / 2
distance_cu_to_pmt = 100

# calculate shift along z axis such that distance_to_pmt is correct
zshift_cu = pmt_apex[2] - distance_cu_to_pmt - wlsr_cu_thickness / 2


def place_cu(registry, materials, mother_l):
    wlsr_cu_s = g4.solid.Tubs(
        'Wlsr_copper_s',
        0,
        wlsr_radius,
        wlsr_cu_thickness,
        0,
        360,
        registry=registry,
        lunit='mm',
        aunit='deg'
    )
    wlsr_cu_l = g4.LogicalVolume(
        wlsr_cu_s,
        materials.metal_copper,
        'Wlsr_copper_l',
        registry=registry
    )
    wlsr_cu_p = g4.PhysicalVolume(
        [0, 0, 0], [0, 0, zshift_cu], 
        wlsr_cu_l,
        'Wlsr_cu_p',
        mother_l,
        registry=registry
    )
    return wlsr_cu_l, wlsr_cu_p

def place_ttx(registry, materials, mother_l):
    wlsr_ttx_s = g4.solid.Tubs(
        'Wlsr_ttx_s',
        0,
        wlsr_radius,
        wlsr_ttx_thickness,
        0,
        360,
        registry=registry,
        lunit='mm',
        aunit='deg'
    )
    wlsr_ttx_l = g4.LogicalVolume(
        wlsr_ttx_s,
        materials.tetratex,
        'Wlsr_ttx_l',
        registry=registry
    )
    wlsr_ttx_p = g4.PhysicalVolume(
        [0, 0, 0], 
        [0, 0, zshift_cu + (wlsr_cu_thickness + wlsr_ttx_thickness)/2], # make Cu and TTX touch 
        wlsr_ttx_l,
        'Wlsr_ttx_p',
        mother_l,
        registry=registry
    )
    return wlsr_ttx_l, wlsr_ttx_p


def place_tpb(registry, materials, mother_l):
    wlsr_tpb_s = g4.solid.Tubs(
        'Wlsr_tpb_s',
        0,
        wlsr_radius,
        wlsr_tpb_thickness,
        0,
        360,
        registry=registry,
        lunit='mm',
        aunit='deg'
    )
    wlsr_tpb_l = g4.LogicalVolume(
        wlsr_tpb_s,
        materials.tpb_on_tetratex,
        'Wlsr_tpb_l',
        registry=registry
    )
    wlsr_tpb_p = g4.PhysicalVolume(
        [0, 0, 0], 
        [0, 0, zshift_cu + (wlsr_cu_thickness + wlsr_tpb_thickness)/2 + wlsr_ttx_thickness], # make  TTX and TPB touch 
        wlsr_tpb_l,
        'Wlsr_tpb_p',
        mother_l,
        registry=registry
    )
    return wlsr_tpb_l, wlsr_tpb_p

def add_border_surfaces(wlsr_tpb_p, wlsr_ttx_p, mother_p, registry, materials):
    # TPB to TTX has only one direction since optical photons cannot live in TTX
    g4.BorderSurface(
        'bsurface_tpb_to_ttx', 
        wlsr_tpb_p, 
        wlsr_ttx_p, 
        materials.surfaces.to_tetratex,
        registry
    )
    # LAr to TPB is where VUV photons enter
    g4.BorderSurface(
        'bsurface_lar_to_tpb', 
        mother_p, 
        wlsr_tpb_p,
        materials.surfaces.lar_to_tpb,
        registry
    )
    # TPB to LAr is where optical photons exit
    g4.BorderSurface(
        'bsurface_tpb_to_lar',
        wlsr_tpb_p,
        mother_p,
        materials.surfaces.lar_to_tpb,
        registry
    )


def place_wlsr(registry, materials, mother_l, mother_p):
    wlsr_cu_l, _ = place_cu(registry, materials, mother_l)
    _, wlsr_ttx_p = place_ttx(registry, materials, mother_l)
    _, wlsr_tpb_p = place_tpb(registry, materials, mother_l)
    add_border_surfaces(wlsr_tpb_p,wlsr_ttx_p, mother_p, registry, materials)
    g4.SkinSurface('wlsr_cu_skin', wlsr_cu_l, materials.surfaces.to_copper, registry)
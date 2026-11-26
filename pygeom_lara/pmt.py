from typing import NamedTuple

import numpy as np
import pyg4ometry as pg4
import pygeomtools
import pygeomoptics.pmts

from pygeom_lara.cryostat import lar_main_fill

# AI-generated!
# PMT geometry from tentative data sheet. PMT model R15424-41 from Hamamatsu (Sep-24)
# Profile of the glass bulb: z = distance from window apex towards the base, r = radius (mm).
# Dimensioned on the data sheet: R131 window, Ø202 max, Ø84.5 neck, 220 length.
# Everything else is digitised from the dimensional outline drawing (~1-2 mm accuracy).
pmt_window_radius = 131
_z_window = np.linspace(0, 28, 15)  # exact R131 sphere up to r ~ 81 mm
pmt_outer_z = list(_z_window) + [
    37.8, 44.5, 51.2, 58.0, 64.7, 81.5, 88.2, 94.9, 101.6, 108.4,
    115.1, 121.8, 128.6, 135.3, 142.1, 148.8, 155.0, 220.0,
]
pmt_outer_r = list(np.sqrt(pmt_window_radius**2 - (pmt_window_radius - _z_window) ** 2)) + [
    88.4, 93.8, 96.8, 99.3, 101.0, 101.0, 99.7, 98.0, 95.5, 91.8,
    86.8, 80.0, 70.0, 58.6, 48.5, 43.4, 42.25, 42.25,
]
pmt_length = pmt_outer_z[-1]
pmt_glass_thickness = 1  # TODO: not on the data sheet; assumption; but similar as in LEGEND-200; # this is only the glass in front of the cathode, the code adds little bit extra glass 
pmt_cathode_radius = 190 / 2  # "Ø190 min." effective photocathode
pmt_cathode_thickness = 0.1  # optically irrelevant (dielectric_metal surface); LEGEND-200 uses 0.16
pmt_cathode_epsilon = 0.01  # gap between cathode and vacuum, so their faces do not coincide
color_pmt_glass = (0.8, 0.9, 1, 0.3)
color_pmt_cathode = (0.8, 0.5, 0.1, 1)

# default placement in LAr coordinates: on axis, looking down, base 10 mm below the LAr surface
pmt_default_apex = (0, 0, lar_main_fill / 2 - 10 - pmt_length)

class PmtSolids(NamedTuple):
    glass: pg4.geant4.solid.GenericPolycone
    vacuum: pg4.geant4.solid.GenericPolycone
    cathode: pg4.geant4.solid.GenericPolycone


def _offset_profile(r, z, d):
    """Shift an (r, z) outline inwards by d along its local normals."""
    r, z = np.asarray(r, float), np.asarray(z, float)
    tr, tz = np.gradient(r), np.gradient(z)
    n = np.hypot(tr, tz)
    ri, zi = r - d * tz / n, z + d * tr / n
    ri[0], zi[0] = 0, d  # apex stays on the axis
    return np.clip(ri, 0, None), zi


def _front_up_to(r, z, z_cut):
    """Points of the front part of an (r, z) outline up to z_cut, ending exactly at z_cut."""
    keep = z < z_cut
    return list(r[keep]) + [np.interp(z_cut, z, r)], list(z[keep]) + [z_cut]


def construct_pmt_solids(reg):
    """Build the PMT solids once; share them between all placed PMTs.

    All three solids have the window apex at z = 0 and +z pointing from the window to the base.
    The cathode is a thin shell on the inside of the window glass (like in LEGEND-200),
    and the vacuum starts just behind it; both are daughters of the glass.
    """
    glass_s = pg4.geant4.solid.GenericPolycone(
        "Pmt_glass_s", 0, 2 * np.pi,
        pmt_outer_r + [0], pmt_outer_z + [pmt_length],
        reg, "mm", nslice=64,
    )

    d_cathode_front = pmt_glass_thickness
    d_cathode_back = pmt_glass_thickness + pmt_cathode_thickness
    d_vacuum = d_cathode_back + pmt_cathode_epsilon

    ri, zi = _offset_profile(pmt_outer_r[:-1], pmt_outer_z[:-1], d_vacuum)
    ri = np.append(ri, pmt_outer_r[-1] - d_vacuum)  # flat inner back face
    zi = np.append(zi, pmt_length - d_vacuum)
    vacuum_s = pg4.geant4.solid.GenericPolycone(
        "Pmt_vacuum_s", 0, 2 * np.pi,
        list(ri) + [0], list(zi) + [zi[-1]],
        reg, "mm", nslice=64,
    )

    # photocathode: shell between the two offset outlines, cut where the front one reaches the cathode radius
    r1, z1 = _offset_profile(pmt_outer_r[:-1], pmt_outer_z[:-1], d_cathode_front)
    r2, z2 = _offset_profile(pmt_outer_r[:-1], pmt_outer_z[:-1], d_cathode_back)
    front = slice(0, np.argmax(r1) + 1)
    z_cut = np.interp(pmt_cathode_radius, r1[front], z1[front])
    r_front, z_front = _front_up_to(r1[front], z1[front], z_cut)
    r_back, z_back = _front_up_to(r2[front], z2[front], z_cut)
    cathode_s = pg4.geant4.solid.GenericPolycone(
        "Pmt_cathode_s", 0, 2 * np.pi,
        r_front + r_back[::-1], z_front + z_back[::-1],
        reg, "mm", nslice=64,
    )
    return PmtSolids(glass_s, vacuum_s, cathode_s)


def construct_cathode_surface(reg):
    surf = pg4.geant4.solid.OpticalSurface(
        'Pmt_cathode_surface', finish='polished', model='unified',
        surf_type='dielectric_metal', value=0.01, registry=reg
    ) # same as what L200 uses; not clear what this does
    pygeomoptics.pmts.pyg4_pmt_attach_photocathode_reflectivity(surf, reg)
    pygeomoptics.pmts.pyg4_pmt_attach_photocathode_efficiency(surf, reg) # TODO: update this with the efficiency of the LARA PMT; this here assumes LEGEND PMT
    return surf

def place_pmt(
    reg,
    mats,
    mother_l,
    solids,
    cathode_surface,
    apex_position=pmt_default_apex,
    facing="down",
    name="Pmt",
    uid=100,
):
    """Place one R15424-41 into mother_l.

    solids: the PmtSolids from construct_pmt_solids(reg).
    apex_position: position (mm) of the window apex in mother_l's coordinates.
    facing: "down" (window towards -z) or "up" (window towards +z).
    name, uid: must be unique per PMT.

    The logical volumes are created per PMT, so that every cathode gets its own physical volume
    (and thus its own detector uid); only the solids are shared.
    """
    glass_l = pg4.geant4.LogicalVolume(solids.glass, mats.borosilicate, f"{name}_glass_l", reg)
    glass_l.pygeom_color_rgba = color_pmt_glass
    vacuum_l = pg4.geant4.LogicalVolume(solids.vacuum, "G4_Galactic", f"{name}_vacuum_l", reg) # keep galactic here instead of mats.vacuum to kill optical photons. this avoids the need to black-paint the PMT glass 
    vacuum_l.pygeom_color_rgba = False  # invisible
    cathode_l = pg4.geant4.LogicalVolume(solids.cathode, "G4_Al", f"{name}_cathode_l", reg) # material choice should not matter here since its functionality is constrained to detecting photons
    pg4.geant4.SkinSurface(f'{name}_cathode_skin', cathode_l, cathode_surface, reg) # add reflectivity and quantum efficiency
    cathode_l.pygeom_color_rgba = color_pmt_cathode

    # vacuum and cathode are both daughters of the glass, all sharing the apex as origin
    pg4.geant4.PhysicalVolume([0, 0, 0], [0, 0, 0], vacuum_l, f"{name}_vacuum_p", glass_l, reg)
    cathode_p = pg4.geant4.PhysicalVolume(
        [0, 0, 0], [0, 0, 0], cathode_l, f"{name}_cathode_p", glass_l, reg
    )
    cathode_p.set_pygeom_active_detector(pygeomtools.RemageDetectorInfo("optical", uid=uid))

    # the solids' +z points from the window to the base, i.e. "down" needs no rotation
    rotation = {"down": [0, 0, 0], "up": [np.pi, 0, 0]}[facing]
    return pg4.geant4.PhysicalVolume(
        rotation, list(apex_position), glass_l, f"{name}_glass_p", mother_l, reg
    )

def place_pmts(reg, mats, mother_l):
    """ Place all LARA PMTs (currently there is only one forseen) """
    pmt_solids = construct_pmt_solids(reg)
    cathode_surface = construct_cathode_surface(reg)
    place_pmt(reg, mats, mother_l, pmt_solids, cathode_surface)
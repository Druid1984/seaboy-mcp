"""Solvers. Closed-form, SI in, SI out, no magic numbers.

Each function states its model, its range, and what it does NOT cover. The
"does not cover" line is not decoration: a drag coefficient for a smooth
cylinder is wrong for a fouled one, and the code cannot know that unless
somebody wrote it down.
"""

import math

from . import seawater
from .units import G, ATM_PA


# --- hydrostatics ----------------------------------------------------------

def pressure_at_depth(depth_m: float, t_c: float = 10.0,
                      salinity_psu: float = 35.0,
                      include_atmosphere: bool = True) -> float:
    """Absolute (or gauge) pressure in Pa at a depth in metres.

    p = rho g h, with rho taken at the surface and the depth-averaged
    compressibility ignored (0.2% error at 100 m, 2% at 1000 m - acceptable
    for a wall check, not for a buoyancy budget at 1200 m).

    Does not cover: waves (a 2 m wave adds ~20 kPa peak at the surface),
    or dynamic surge from a moving body.
    """
    if depth_m < 0:
        raise ValueError("depth cannot be negative")
    rho = seawater.density(t_c, salinity_psu)
    p = rho * G * depth_m
    return p + ATM_PA if include_atmosphere else p


def displaced_volume(outer_d_m: float, length_m: float,
                     shape: str = "cylinder") -> float:
    """Enclosed outer volume in m3. This is what the water sees, not the bore."""
    if shape == "cylinder":
        return math.pi * (outer_d_m / 2) ** 2 * length_m
    if shape == "sphere":
        return 4.0 / 3.0 * math.pi * (outer_d_m / 2) ** 3
    raise ValueError(f"unknown shape {shape!r}")


def buoyancy(volume_m3: float, density: float = 1026.9) -> float:
    """Upthrust in newtons. Positive is up."""
    if volume_m3 < 0:
        raise ValueError("volume cannot be negative")
    return density * G * volume_m3


def buoyancy_budget(mass_kg: float, volume_m3: float,
                    density: float = 1026.9) -> dict:
    """Net force and reserve, the number that decides whether it floats.

    reserve_kg is the spare lift expressed as mass: positive means the body
    rises when released. A working pod wants 0.5-1.0 kg of positive reserve
    so that a fouled or slightly heavy build still surfaces.
    """
    up = buoyancy(volume_m3, density)
    down = mass_kg * G
    return {
        "up_n": up,
        "down_n": down,
        "net_n": up - down,
        "reserve_kg": (up - down) / G,
        "displaced_mass_kg": up / G,
        "buoyancy_ratio": up / down if down else float("inf"),
    }


# --- flow ------------------------------------------------------------------

def reynolds(velocity: float, length: float,
             t_c: float = 10.0, salinity_psu: float = 35.0) -> float:
    """Re = v L / nu, with nu from the seawater table."""
    return velocity * length / seawater.kinematic_viscosity(t_c, salinity_psu)


def drag(area_m2: float, velocity: float, cd: float = 1.0,
         density: float = 1026.9) -> float:
    """Drag force in N: F = 0.5 rho Cd A v^2.

    Cd = 1.0 is a blunt body, 1.2 a flat disc face-on, 0.3-0.6 a streamlined
    hull at the right Reynolds number. The default is deliberately pessimistic:
    it is better to over-state drag and buy a bigger thruster than the reverse.

    Does not cover: added mass, vortex-induced vibration, or a body that is
    pitching in a current. Those are bench measurements, not formulas.
    """
    if cd <= 0:
        raise ValueError("Cd must be positive")
    return 0.5 * density * cd * area_m2 * velocity ** 2


# terminal_velocity(): deliberately absent.
#
# A settling speed is only meaningful with the actual displacement volume and
# a Cd measured at the working velocity. A formula here would produce a
# confident wrong number and it would get used. Measure it in the test tank,
# or use drag() with a measured Cd. Absence is the safety feature.

# --- structure -------------------------------------------------------------

def hoop_stress(p_ext_pa: float, inner_d_m: float, wall_m: float) -> float:
    """Thin-wall hoop stress in Pa for a cylinder under external pressure.

    sigma = p d / (2 t), with d the INNER diameter. Valid for t/d < 0.1;
    above that, thin-wall theory is 5-10% optimistic and a thick-wall
    (Lame) treatment is required - this raises instead of guessing.
    """
    if wall_m <= 0:
        raise ValueError("wall must be positive")
    if inner_d_m <= 0:
        raise ValueError("diameter must be positive")
    ratio = wall_m / inner_d_m
    if ratio >= 0.1 - 1e-9:   # epsilon: 0.01/0.1 is 0.09999999999999999
        raise ValueError(
            f"t/d = {ratio:.3f} >= 0.1: thick-wall case, thin-wall formula is "
            "optimistic. Use a Lame solution or a test, not this function.")
    return p_ext_pa * inner_d_m / (2.0 * wall_m)


def longitudinal_stress(p_ext_pa: float, inner_d_m: float, wall_m: float) -> float:
    """Axial stress in a closed-end cylinder: p d / (4 t). Half the hoop."""
    return p_ext_pa * inner_d_m / (4.0 * wall_m)


def pressure_capacity(inner_d_m: float, wall_m: float, yield_pa: float,
                      safety_factor: float = 2.0) -> float:
    """External pressure the wall can take at a given safety factor, in Pa.

    Inverts the hoop equation. Compared against the depth the thing is rated
    for, not the depth it is deployed at.
    """
    return 2.0 * wall_m * yield_pa / (inner_d_m * safety_factor)


def external_pressure_buckling(outer_d_m: float, wall_m: float,
                               modulus_gpa: float = 3.0,
                               poisson: float = 0.40) -> float:
    """Critical external pressure for a LONG thin cylinder, in Pa.

    p_cr = 2E / (1 - nu^2) * (t/D)^3  - the standard long-tube result.
    "Long" means L/D is large; for a short tube the end caps help and this
    under-predicts, which is the safe direction.

    Reality check: this is an ideal-geometry result. Real printed cylinders
    buckle at 30-60% of it because of ovality and layer seams. Treat the
    output as an upper bound and never design past 1/3 of it.
    """
    if outer_d_m <= 0 or wall_m <= 0:
        raise ValueError("dimensions must be positive")
    e = modulus_gpa * 1e9
    return 2.0 * e / (1.0 - poisson ** 2) * (wall_m / outer_d_m) ** 3


# --- pipes -----------------------------------------------------------------

def pipe_area(inner_d_m: float) -> float:
    return math.pi * (inner_d_m / 2) ** 2


def pipe_velocity(flow_m3s: float, inner_d_m: float) -> float:
    """Mean velocity in m/s. 1-2 m/s is the comfortable band for small pipes:
    below 0.6 m/s particles settle, above 3 m/s the loss and noise bite."""
    if inner_d_m <= 0:
        raise ValueError("diameter must be positive")
    return flow_m3s / pipe_area(inner_d_m)


def friction_factor(re: float, roughness_m: float, inner_d_m: float) -> float:
    """Darcy friction factor, Swamee-Jain explicit approximation.

    Within 1% of Colebrook-White for 5e3 < Re < 1e8 and
    roughness/d in 1e-6..1e-2, which covers every pipe in this project.
    Laminar (Re < 2300) uses f = 64/Re.
    """
    if re <= 0:
        raise ValueError("Re must be positive")
    if re < 2300:
        return 64.0 / re
    term = roughness_m / (3.7 * inner_d_m) + 5.74 / re ** 0.9
    return 0.25 / (math.log10(term) ** 2)


def pipe_loss(flow_m3s: float, inner_d_m: float, length_m: float,
              roughness_m: float = 1.5e-6,
              t_c: float = 10.0, salinity_psu: float = 35.0,
              minor_k: float = 0.0) -> dict:
    """Pressure drop in Pa: Darcy-Weisbach plus minor losses.

    roughness 1.5e-6 m = smooth drawn tube; 4.5e-5 m = printed PETG (layer
    texture); 1.5e-4 m = fouled or barnacled. Choose deliberately.

    Returns velocity, Re, f, and the split between friction and fittings so
    that a surprising total can be traced to a cause.
    """
    if length_m < 0:
        raise ValueError("length cannot be negative")
    v = pipe_velocity(flow_m3s, inner_d_m)
    re = reynolds(v, inner_d_m, t_c, salinity_psu)
    f = friction_factor(re, roughness_m, inner_d_m)
    rho = seawater.density(t_c, salinity_psu)
    dyn = 0.5 * rho * v * v
    friction = f * (length_m / inner_d_m) * dyn
    minor = minor_k * dyn
    return {
        "velocity_m_s": v,
        "reynolds": re,
        "friction_factor": f,
        "friction_pa": friction,
        "minor_pa": minor,
        "total_pa": friction + minor,
        "head_m": (friction + minor) / (rho * G),
    }

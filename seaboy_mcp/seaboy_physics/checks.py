"""Physics gates.

These return the same Problem objects as the geometry validators, so a build
shows one list: geometry errors and physics errors together, and the build
tool refuses on any `error`.

This is the point of the whole module. A model can *discuss* whether a wall
is thick enough. A gate cannot. Nothing goes to the printer with a negative
buoyancy margin or a wall that fails at the rated depth, every time, with
the number shown.
"""

try:                                  # imported as part of the seaboy_mcp tree
    from seaboy_parts.spec import Problem
except ImportError:                   # imported as a package
    from ..seaboy_parts.spec import Problem
from . import materials, seawater, solvers
from .units import MM, G, BAR

# --- project defaults ------------------------------------------------------
# These are decisions, not defaults. Change one here and every gate moves.
SEAWATER_T_C = 10.0
SEAWATER_PSU = 35.0
MIN_RESERVE_KG = 0.5       # positive lift so a fouled build still surfaces
PRESSURE_SF = 2.0          # on yield, sealed housing
BUCKLE_SF = 3.0            # on the ideal-geometry buckling bound
MAX_PIPE_VELOCITY = 3.0    # m/s, above this loss and noise bite
MIN_PIPE_VELOCITY = 0.3    # m/s, below this particles settle


def check_buoyancy(mass_kg: float, volume_m3: float,
                   min_reserve_kg: float = MIN_RESERVE_KG,
                   label: str = "body") -> list[Problem]:
    """Refuse a body that cannot float, or barely can."""
    rho = seawater.density(SEAWATER_T_C, SEAWATER_PSU)
    b = solvers.buoyancy_budget(mass_kg, volume_m3, rho)
    out: list[Problem] = []
    if b["reserve_kg"] < 0:
        out.append(Problem(
            "error", "BUOY-01",
            f"{label} sinks: it is {abs(b['reserve_kg']):.2f} kg heavy. "
            "Add displacement or remove mass before this is built",
            measured=round(b["reserve_kg"], 2), limit=f">= {min_reserve_kg}", unit=" kg"))
    elif b["reserve_kg"] < min_reserve_kg:
        out.append(Problem(
            "warning", "BUOY-02",
            f"{label} floats with only {b['reserve_kg']:.2f} kg spare - "
            "any fouling or a slightly heavy print and it will not surface",
            measured=round(b["reserve_kg"], 2), limit=min_reserve_kg, unit=" kg"))
    else:
        out.append(Problem("note", "BUOY-OK",
                           f"{label} reserve {b['reserve_kg']:.2f} kg", unit=" kg"))
    return out


def check_drag(area_m2: float, velocity_m_s: float, thrust_n: float,
               cd: float = 1.0, label: str = "body") -> list[Problem]:
    """Refuse a body the thruster cannot hold station against."""
    f = solvers.drag(area_m2, velocity_m_s, cd)
    out = []
    if f > thrust_n:
        out.append(Problem(
            "error", "DRAG-01",
            f"drag at {velocity_m_s} m/s exceeds available thrust - the body "
            "will be swept downstream",
            measured=round(f, 1), limit=round(thrust_n, 1), unit=" N"))
    elif f > 0.7 * thrust_n:
        out.append(Problem(
            "warning", "DRAG-02",
            "drag uses over 70% of thrust: no margin for current, fouling or a "
            "degraded battery",
            measured=round(f, 1), limit=round(0.7 * thrust_n, 1), unit=" N"))
    else:
        out.append(Problem("note", "DRAG-OK", f"drag {f:.1f} N at {velocity_m_s} m/s", unit=" N"))
    return out


def check_pressure_wall(depth_m: float, inner_d_mm: float, wall_mm: float,
                        material: str = "PETG-CF", sealed: bool = True,
                        safety_factor: float = PRESSURE_SF) -> list[Problem]:
    """Wall thickness against the rated depth. Sealed case only.

    A flooded housing is not pressure-critical (water is inside), so this
    returns a note and no error for it - but the *seals* still have to hold,
    and that is the O-ring gate in the geometry validator, not this one.
    """
    mat = materials.get(material)
    out: list[Problem] = []
    if not mat.structural:
        out.append(Problem("error", "PRESS-00",
                           f"{material} cannot carry pressure: {mat.note}"))
        return out
    if not sealed:
        out.append(Problem("note", "PRESS-FLOODED",
                           "flooded case: shell is not pressure-critical, "
                           "seal integrity is the constraint"))
        return out

    d_m = inner_d_mm * MM
    t_m = wall_mm * MM
    p = solvers.pressure_at_depth(depth_m, SEAWATER_T_C, SEAWATER_PSU,
                                  include_atmosphere=False)
    try:
        sigma = solvers.hoop_stress(p, d_m, t_m)
    except ValueError as e:
        out.append(Problem("error", "PRESS-03", str(e)))
        return out
    allowed = mat.strength_mpa * 1e6 / safety_factor
    if sigma > allowed:
        # the wall thickness that would pass, so the fix is a number not a hunt
        need_m = p * d_m * safety_factor / (2.0 * mat.strength_mpa * 1e6)
        need_mm = need_m / MM
        out.append(Problem(
            "error", "PRESS-01",
            f"hoop stress at {depth_m:.0f} m exceeds {material} yield / SF "
            f"{safety_factor}. Needs about {need_mm:.1f} mm wall, not {wall_mm:.1f} mm",
            measured=round(sigma / 1e6, 1), limit=round(allowed / 1e6, 1), unit=" MPa"))
    elif sigma > 0.8 * allowed:
        out.append(Problem(
            "warning", "PRESS-02",
            "wall is within 20% of the allowable stress - no room for a hot "
            "print run or a deeper deployment",
            measured=round(sigma / 1e6, 1), limit=round(allowed / 1e6, 1), unit=" MPa"))
    else:
        out.append(Problem("note", "PRESS-OK",
                           f"hoop {sigma/1e6:.1f} MPa vs allowable {allowed/1e6:.1f} MPa",
                           unit=" MPa"))
    return out


def check_buckling(depth_m: float, outer_d_mm: float, wall_mm: float,
                   material: str = "PETG-CF",
                   safety_factor: float = BUCKLE_SF) -> list[Problem]:
    """Ideal-geometry buckling bound, de-rated 3x. Sealed case only.

    The 3x is not conservatism for its own sake: printed cylinders buckle at
    30-60% of the ideal result because of ovality and layer seams.
    """
    mat = materials.get(material)
    if not mat.structural:
        return [Problem("error", "BUCK-00", f"{material} cannot carry pressure")]
    p = solvers.pressure_at_depth(depth_m, SEAWATER_T_C, SEAWATER_PSU, False)
    p_cr = solvers.external_pressure_buckling(outer_d_mm * MM, wall_mm * MM,
                                              mat.modulus_gpa, mat.poisson)
    allowable = p_cr / safety_factor
    if p > allowable:
        return [Problem(
            "error", "BUCK-01",
            f"external pressure at {depth_m:.0f} m is above 1/{safety_factor:.0f} "
            "of the buckling bound - it will collapse, not leak",
            measured=round(p / BAR, 2), limit=round(allowable / BAR, 2), unit=" bar")]
    return [Problem("note", "BUCK-OK",
                    f"{p/BAR:.2f} bar vs {allowable/BAR:.2f} bar allowable", unit=" bar")]


def check_pipe(flow_m3s: float, inner_d_mm: float, length_m: float,
               available_pa: float | None = None,
               roughness_m: float = 4.5e-5) -> list[Problem]:
    """Velocity band and, if a pump figure is given, head available.

    Default roughness is printed PETG: layer texture is 30x smoother tube's
    friction and pretending otherwise under-sizes the pump.
    """
    out: list[Problem] = []
    r = solvers.pipe_loss(flow_m3s, inner_d_mm * MM, length_m,
                          roughness_m=roughness_m,
                          t_c=SEAWATER_T_C, salinity_psu=SEAWATER_PSU)
    v = r["velocity_m_s"]
    if v > MAX_PIPE_VELOCITY:
        out.append(Problem("error", "PIPE-01", "velocity above 3 m/s: loss and noise "
                           "rise with v^2 and the plume will not be gentle",
                           measured=round(v, 2), limit=MAX_PIPE_VELOCITY, unit=" m/s"))
    elif v < MIN_PIPE_VELOCITY:
        out.append(Problem("warning", "PIPE-02", "velocity below 0.3 m/s: fine solids "
                           "settle in the line and it silts up",
                           measured=round(v, 2), limit=MIN_PIPE_VELOCITY, unit=" m/s"))
    if available_pa is not None:
        if r["total_pa"] > available_pa:
            out.append(Problem(
                "error", "PIPE-03", "line loss exceeds pump head - the flow will "
                f"not be reached. Loss {r['total_pa']/BAR:.2f} bar",
                measured=round(r["total_pa"] / BAR, 2),
                limit=round(available_pa / BAR, 2), unit=" bar"))
    out.append(Problem("note", "PIPE-OK",
                       f"v {v:.2f} m/s, loss {r['total_pa']/1e3:.0f} kPa "
                       f"({r['head_m']*1000:.0f} mm head)", unit=""))
    return out


def gate(**kwargs) -> dict:
    """Run the whole physics gate over one component. Blocking if any error.

    Example:
        gate(mass_kg=3.0, volume_m3=0.0033, area_m2=0.02, velocity_m_s=0.8,
             thrust_n=12, depth_m=100, inner_d_mm=120, wall_mm=8,
             outer_d_mm=136, material="PETG-CF")
    """
    problems: list[Problem] = []
    if "mass_kg" in kwargs and "volume_m3" in kwargs:
        problems += check_buoyancy(kwargs["mass_kg"], kwargs["volume_m3"])
    if {"area_m2", "velocity_m_s", "thrust_n"} <= kwargs.keys():
        problems += check_drag(kwargs["area_m2"], kwargs["velocity_m_s"],
                               kwargs["thrust_n"], kwargs.get("cd", 1.0))
    if {"depth_m", "inner_d_mm", "wall_mm"} <= kwargs.keys():
        problems += check_pressure_wall(kwargs["depth_m"], kwargs["inner_d_mm"],
                                        kwargs["wall_mm"],
                                        kwargs.get("material", "PETG-CF"),
                                        kwargs.get("sealed", True))
        if kwargs.get("sealed", True) and "outer_d_mm" in kwargs:
            problems += check_buckling(kwargs["depth_m"], kwargs["outer_d_mm"],
                                       kwargs["wall_mm"],
                                       kwargs.get("material", "PETG-CF"))
    return {
        "problems": problems,
        "blocking": [p for p in problems if p.blocking],
        "passed": not any(p.blocking for p in problems),
    }

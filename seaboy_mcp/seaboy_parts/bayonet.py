"""Bayonet interlock: one head seats, two cannot.

The requirement is not "a bayonet". It is that a second head cannot be
stacked behind the first, and that the head cannot be inserted upside down
or in the wrong orientation. Three mechanisms enforce that:

1. ASYMMETRIC LUG SPACING. Lugs are not equally spaced. Equal spacing has a
   rotational symmetry of 360/N, so a head can seat in N orientations and,
   worse, two identical heads can nest. Unequal spacing removes that.
2. A SINGLE SEAT. The socket bore is shouldered to one lug-ring depth, so
   the second head has nowhere to go once the first is home.
3. A DETENT APERTURE. One slot is 2x long axially; the head must be pushed
   past it then rotated. A second head cannot pass the seated first.
"""

import math
from .spec import Problem, Spec
from . import dims
from .geo import polar


def _lug_angles(n: int) -> list[float]:
    """Asymmetric lug angles for n lugs.

    Derived from an equal split then perturbed by a fixed irregular offset,
    so the pattern is unique but stays close to balanced for load. Returned
    sorted, degrees, first lug at 0.
    """
    base = [360.0 * i / n for i in range(n)]
    # deterministic, non-symmetric perturbation (deg)
    offsets = [0.0, 7.0, -11.0, 5.0, -3.0, 9.0]
    return sorted((b + offsets[i % len(offsets)]) % 360.0 for i, b in enumerate(base))


def bayonet_head(
    od_mm: float = 44.0,
    id_mm: float = 38.0,
    lugs: int = dims.BAYONET_LUG_COUNT,
    lug_height_mm: float = 6.0,
    lug_arc_deg: float = 22.0,
    engagement_mm: float = 6.0,
    name: str = "bayonet_head",
) -> Spec:
    """Male head: cylindrical body with outward lugs on the outer face."""
    wall = (od_mm - id_mm) / 2.0
    angles = _lug_angles(lugs)
    spec = Spec(
        kind="bayonet_head",
        params=dict(
            od_mm=od_mm, id_mm=id_mm, lugs=lugs, lug_height_mm=lug_height_mm,
            lug_arc_deg=lug_arc_deg, engagement_mm=engagement_mm, name=name,
        ),
        derived=dict(wall_mm=wall, lug_angles_deg=angles, lug_root_radius_mm=od_mm / 2.0),
        meta=dict(part_number="SB-BAY-H", revision="A", material="PETG-CF"),
    )
    spec.add("cylinder", role="body", od=od_mm, id=id_mm, height=engagement_mm + lug_height_mm)
    for i, a in enumerate(angles):
        spec.add(
            "lug", index=i, angle_deg=a, arc_deg=lug_arc_deg,
            root_r=od_mm / 2.0, height=lug_height_mm, depth_mm=engagement_mm,
            centre=polar(od_mm / 2.0, a),
        )
    return spec


def bayonet_socket(
    od_mm: float = 64.0,
    id_mm: float = 44.4,
    lugs: int = dims.BAYONET_LUG_COUNT,
    slot_depth_mm: float = 6.5,
    seat_depth_mm: float = 12.0,
    detent_slot_extra_mm: float = 8.0,
    name: str = "bayonet_socket",
) -> Spec:
    """Female socket: ring with inward slots at the head's lug angles.

    `id_mm` is the bore the head enters; clear it by 0.2-0.4mm on the head od.
    `seat_depth_mm` is the shoulder that stops a second head.
    """
    wall = (od_mm - id_mm) / 2.0
    angles = _lug_angles(lugs)
    spec = Spec(
        kind="bayonet_socket",
        params=dict(
            od_mm=od_mm, id_mm=id_mm, lugs=lugs, slot_depth_mm=slot_depth_mm,
            seat_depth_mm=seat_depth_mm, detent_slot_extra_mm=detent_slot_extra_mm, name=name,
        ),
        derived=dict(
            wall_mm=wall, slot_angles_deg=angles,
            slot_root_radius_mm=id_mm / 2.0, slot_outer_radius_mm=id_mm / 2.0 + slot_depth_mm,
            detent_index=0,
        ),
        meta=dict(part_number="SB-BAY-S", revision="A", material="PETG-CF"),
    )
    spec.add("cylinder", role="body", od=od_mm, id=id_mm, height=seat_depth_mm)
    for i, a in enumerate(angles):
        spec.add(
            "slot", index=i, angle_deg=a,
            depth_mm=slot_depth_mm,
            axial_mm=seat_depth_mm + (detent_slot_extra_mm if i == 0 else 0.0),
            is_detent=(i == 0),
        )
    spec.add("shoulder", role="anti_double", z=seat_depth_mm, against_role="head")
    return spec


def validate_bayonet_pair(head: Spec, socket: Spec) -> list[Problem]:
    """All the reasons this pair will or won't work. No bpy, no rendering."""
    p: list[Problem] = []
    hp, sp = head.params, socket.params

    if hp["lugs"] != sp["lugs"]:
        p.append(Problem("error", "BAY-COUNT",
                         f"lug count differs: head {hp['lugs']}, socket {sp['lugs']}"))

    ha = head.derived["lug_angles_deg"]
    sa = socket.derived["slot_angles_deg"]
    if ha != sa:
        p.append(Problem("error", "BAY-PHASE",
                         f"lug angles do not match slot angles: {ha} vs {sa}"))

    # symmetry check: equal spacing means a second head can nest
    gaps = [round((ha[(i + 1) % len(ha)] - ha[i]) % 360.0, 3) for i in range(len(ha))]
    if len(set(gaps)) == 1:
        p.append(Problem("error", "BAY-SYMMETRIC",
                         "lug spacing is uniform - a second head can seat behind the first",
                         measured=gaps[0], limit="at least one differing gap", unit=" deg"))

    # bore clearance
    clearance = sp["id_mm"] - hp["od_mm"]
    if clearance < 0.2:
        p.append(Problem("error", "BAY-CLEAR", "socket bore too tight to assemble",
                         measured=round(clearance, 3), limit=0.2, unit=" mm"))
    elif clearance > 1.0:
        p.append(Problem("warning", "BAY-SLOPPY", "socket bore loose - head will rattle",
                         measured=round(clearance, 3), limit=1.0, unit=" mm"))

    # engagement
    if hp["engagement_mm"] < dims.BAYONET_MIN_ENGAGEMENT_MM:
        p.append(Problem("error", "BAY-ENGAGE", "lug engagement less than minimum",
                         measured=hp["engagement_mm"], limit=dims.BAYONET_MIN_ENGAGEMENT_MM, unit=" mm"))

    # slot must be deep enough for the lug and leave wall behind it
    over_depth = sp["slot_depth_mm"] - hp["lug_height_mm"]
    if over_depth < 0.2:
        p.append(Problem("error", "BAY-SLOT-DEPTH", "slot shallower than lug height",
                         measured=sp["slot_depth_mm"], limit=hp["lug_height_mm"] + 0.2, unit=" mm"))
    remaining = socket.derived["wall_mm"] - sp["slot_depth_mm"]
    if remaining < dims.BAYONET_MIN_WALL_MM:
        p.append(Problem("error", "BAY-SLOT-WALL", "too little material outboard of the slot",
                         measured=round(remaining, 2), limit=dims.BAYONET_MIN_WALL_MM, unit=" mm"))

    # anti-double: the shoulder has to be above the first head's lug ring
    if sp["seat_depth_mm"] > hp["engagement_mm"] + hp["lug_height_mm"]:
        p.append(Problem(
            "warning", "BAY-DOUBLE",
            "seat depth exceeds one head height - a second head could begin to enter; "
            "confirm the shoulder, not the depth, is what stops it",
            measured=sp["seat_depth_mm"], limit=hp["engagement_mm"] + hp["lug_height_mm"], unit=" mm"))

    if not any(s.get("is_detent") for s in socket.primitives):
        p.append(Problem("error", "BAY-DETENT", "no detent slot: a second head can pass the seated one"))

    # printability
    if hp["lug_height_mm"] < dims.MIN_FEATURE_MM:
        p.append(Problem("error", "PRINT-LUG", "lug thinner than 2 nozzle widths",
                         measured=hp["lug_height_mm"], limit=dims.MIN_FEATURE_MM, unit=" mm"))
    min_arc = math.radians(hp["lug_arc_deg"]) * hp["od_mm"] / 2.0
    if min_arc < dims.MIN_FEATURE_MM * 2:
        p.append(Problem("warning", "PRINT-ARC", "lug arc shorter than 4 nozzle widths, will print rough",
                         measured=round(min_arc, 2), limit=dims.MIN_FEATURE_MM * 2, unit=" mm"))
    return p

"""Pressure housing, flooded or sealed.

Two design cases that must never be confused:
  flooded - shell resists handling and current load only; water is inside
  sealed  - shell resists pressure; O-ring face seal; 15 bar rig test at 100 m
The 25 Nov basalt finding is enforced here: a printed powder-filled filament
is not structural (dims.BASALT_FIBRE_IS_STRUCTURAL). Only laminated fibre is.
"""

from .spec import Problem, Spec
from . import dims

STRUCTURAL_MATERIALS = {"PETG-CF", "PETG", "PA-CF", "laminated-basalt-fibre", "6061-T6", "316L"}


def pressure_housing(
    id_mm: float = 120.0,
    wall_mm: float = 8.0,
    length_mm: float = 300.0,
    sealed: bool = True,
    oring_cord_mm: float = 3.53,
    material: str = "PETG-CF",
    name: str = "pressure_housing",
) -> Spec:
    od = id_mm + 2 * wall_mm
    groove_d = dims.ORING_GROOVE_DEPTH_MM.get(oring_cord_mm)
    groove_w = dims.ORING_GROOVE_WIDTH_MM.get(oring_cord_mm)
    spec = Spec(
        kind="pressure_housing",
        params=dict(id_mm=id_mm, wall_mm=wall_mm, length_mm=length_mm, sealed=sealed,
                    oring_cord_mm=oring_cord_mm, material=material, name=name),
        derived=dict(od_mm=od, groove_depth_mm=groove_d, groove_width_mm=groove_w,
                     squeeze_pct=None if groove_d is None
                     else round(100 * (oring_cord_mm - groove_d) / oring_cord_mm, 1)),
        meta=dict(part_number="SB-HSG-01", revision="A", material=material,
                  design_case="sealed" if sealed else "flooded"),
    )
    spec.add("cylinder", role="body", od=od, id=id_mm, height=length_mm)
    if sealed:
        spec.add("oring_groove", role="top_face", cord=oring_cord_mm,
                 depth=groove_d, width=groove_w)
        spec.add("oring_groove", role="bottom_face", cord=oring_cord_mm,
                 depth=groove_d, width=groove_w)
    return spec


def validate_housing(spec: Spec) -> list[Problem]:
    p: list[Problem] = []
    q, d = spec.params, spec.derived
    if q["material"] not in STRUCTURAL_MATERIALS:
        p.append(Problem("error", "HSG-MAT",
                         f"{q['material']} is not a structural material for a housing"))
    if "filamet" in q["material"].lower() or "basalt" in q["material"].lower() and q["material"] != "laminated-basalt-fibre":
        p.append(Problem(
            "error", "HSG-BASALT",
            "printed basalt powder filament is not a load-bearing material - "
            "restate the hull as PETG-CF and keep basalt for wound/laid fibre. "
            "See /space/task/txnxupqx725z.json"))
    if q["sealed"]:
        if q["wall_mm"] < dims.WALL_SEALED_MIN_MM:
            p.append(Problem("error", "HSG-WALL",
                             "sealed housing wall below minimum for the 15 bar test",
                             measured=q["wall_mm"], limit=dims.WALL_SEALED_MIN_MM, unit=" mm"))
        elif q["wall_mm"] < dims.WALL_SEALED_RECOMMENDED_MM:
            p.append(Problem("note", "HSG-WALL-OK", "wall is workable but below the recommended value",
                             measured=q["wall_mm"], limit=dims.WALL_SEALED_RECOMMENDED_MM, unit=" mm"))
        if d["groove_depth_mm"] is None:
            p.append(Problem("error", "HSG-ORING", f"no groove table for cord {q['oring_cord_mm']} mm"))
        else:
            sq = d["squeeze_pct"]
            if not (15.0 <= sq <= 30.0):
                p.append(Problem("error", "HSG-SQUEEZE",
                                 "O-ring squeeze outside 15-30% for a static face seal",
                                 measured=sq, limit="15-30", unit=" %"))
        l_over_d = q["length_mm"] / q["id_mm"]
        if l_over_d > 3:
            p.append(Problem("warning", "HSG-SLENDER",
                             "long thin sealed housing - check buckling at the test pressure",
                             measured=round(l_over_d, 2), limit=3, unit=" L/D"))
    else:
        if q["wall_mm"] < dims.WALL_FLOODED_MIN_MM:
            p.append(Problem("error", "HSG-WALL",
                             "flooded housing wall below minimum",
                             measured=q["wall_mm"], limit=dims.WALL_FLOODED_MIN_MM, unit=" mm"))
        if q["sealed"] is False and d["groove_depth_mm"] is not None:
            p.append(Problem("note", "HSG-NOGROOVE", "flooded case: no O-ring groove generated"))
    return p

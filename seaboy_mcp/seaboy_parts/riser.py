"""Strip-to-tube riser segment.

The riser is the plume delivery tube on the bench rig and on the pod. Its
constraint is not strength, it is that the feed line has to be able to fill
it without the discharge velocity collapsing the plume.
"""

from .spec import Problem, Spec
from . import dims


def riser_segment(
    id_mm: float = 40.0,
    wall_mm: float = 3.0,
    length_mm: float = 250.0,
    feed_id_mm: float = 24.0,
    bayonet: bool = True,
    name: str = "riser_segment",
) -> Spec:
    od = id_mm + 2 * wall_mm
    spec = Spec(
        kind="riser_segment",
        params=dict(id_mm=id_mm, wall_mm=wall_mm, length_mm=length_mm,
                    feed_id_mm=feed_id_mm, bayonet=bayonet, name=name),
        derived=dict(od_mm=od, feed_ratio=feed_id_mm / id_mm,
                     cross_section_mm2=3.141592653589793 * (id_mm / 2) ** 2),
        meta=dict(part_number="SB-RIS-A", revision="A", material="PETG"),
    )
    spec.add("tube", role="body", od_mm=od, id_mm=id_mm, length_mm=length_mm)
    if bayonet:
        spec.add("bayonet_interface", role="top", od_hint=od)
        spec.add("bayonet_interface", role="bottom", od_hint=od)
    return spec


def validate_riser(spec: Spec) -> list[Problem]:
    p: list[Problem] = []
    q = spec.params
    if not (dims.RISER_MIN_ID_MM <= q["id_mm"] <= dims.RISER_MAX_ID_MM):
        p.append(Problem("warning", "RIS-BORE", "riser bore outside the tested range",
                         measured=q["id_mm"],
                         limit=f"{dims.RISER_MIN_ID_MM}-{dims.RISER_MAX_ID_MM}", unit=" mm"))
    fr = spec.derived["feed_ratio"]
    if fr < dims.RISER_MIN_FEED_RATIO:
        p.append(Problem("error", "RIS-FEED",
                         "feed line too small for the riser: the tube will not fill, "
                         "and a starved riser discharges in slugs rather than a plume",
                         measured=round(fr, 3), limit=dims.RISER_MIN_FEED_RATIO, unit=" ratio"))
    if q["wall_mm"] < dims.WALL_FLOODED_MIN_MM:
        p.append(Problem("error", "RIS-WALL", "wall below flooded-housing minimum",
                         measured=q["wall_mm"], limit=dims.WALL_FLOODED_MIN_MM, unit=" mm"))
    aspect = q["length_mm"] / spec.derived["od_mm"]
    if aspect > 12:
        p.append(Problem("warning", "RIS-ASPECT", "slender riser: check print orientation and whip",
                         measured=round(aspect, 1), limit=12, unit=" L/D"))
    return p

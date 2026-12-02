"""Material properties, print-conservative.

Every strength here is a *design* value, not a datasheet headline: printed
parts are weaker than the filament they came from, and the weak direction is
across the layer lines. Where a printed value is given it is already reduced.

Sources: manufacturer TDS ranges (Bambu/Prusament/eSUN) de-rated to the lower
quartile; ASM for metals. Each entry carries a note. If a test piece beats
the number, raise it with the test result in the comment - that is how this
file is meant to be corrected.

`strength_mpa` is tensile yield (or 0.2% proof for metals).
`structural` says whether the material may carry load at all.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Material:
    name: str
    density: float          # kg/m3
    strength_mpa: float     # yield, design value
    modulus_gpa: float      # for buckling
    poisson: float
    structural: bool
    note: str = ""


MATERIALS = {
    # --- printed plastics -------------------------------------------------
    "PETG": Material(
        "PETG", 1270, 40.0, 2.0, 0.40, True,
        "bulk PETG yields ~50 MPa; printed XY ~45, Z (layer bond) ~25-30. "
        "40 is a floor that holds for a well-tuned profile."),
    "PETG-CF": Material(
        "PETG-CF", 1250, 45.0, 3.0, 0.40, True,
        "CF fill stiffens, does not much strengthen; Z is the limit. "
        "Do not use above 60 C service."),
    "PA-CF": Material(
        "PA-CF", 1180, 60.0, 4.5, 0.39, True,
        "drier and stronger than PETG-CF, absorbs water - dry before printing."),
    # --- metals -----------------------------------------------------------
    "6061-T6": Material(
        "6061-T6", 2700, 240.0, 69.0, 0.33, True,
        "minimum specified yield is 276 MPa; 240 allows for weld HAZ and "
        "anodising losses on a small part."),
    "316L": Material(
        "316L", 8000, 170.0, 193.0, 0.30, True,
        "annealed 0.2% proof 170-205 MPa depending on form; use 170."),
    # --- explicitly NOT structural ---------------------------------------
    "basalt-filament-printed": Material(
        "basalt-filament-printed", 1350, 0.0, 0.0, 0.40, False,
        "powder/milled basalt in a polymer matrix is a filled plastic, not a "
        "fibre composite. The 25 Nov finding: it prints a stiffer-looking part "
        "with no useful load path. This entry exists so the validator can "
        "refuse it, by name, with a reason."),
}

# Special-case name used for laminated basalt: strong *along the fibre only*.
LAMINATED_BASALT = Material(
    "laminated-basalt-fibre", 1900, 600.0, 45.0, 0.28, True,
    "wound/laid continuous fibre in epoxy: 600 MPa along fibre, ~40 across. "
    "Only valid where the layup direction is known and modelled.")


def get(name: str) -> Material:
    if name == "laminated-basalt-fibre":
        return LAMINATED_BASALT
    try:
        return MATERIALS[name]
    except KeyError:
        raise ValueError(
            f"unknown material {name!r}. Known: {sorted(MATERIALS)} + laminated-basalt-fibre. "
            "Adding one means adding a source, in this file, not in a prompt.")


def structural_or_raise(name: str) -> Material:
    m = get(name)
    if not m.structural:
        raise ValueError(f"{name} is not a structural material: {m.note}")
    return m

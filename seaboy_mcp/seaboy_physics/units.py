"""SI is the law.

Every public function takes SI (metres, kilograms, seconds, pascals, kelvin
where it matters) and returns SI. The only place millimetres are allowed is at
the boundary, in `mm_to_m` / `m_to_mm`, so a stray 40 is a visible 0.040.

Units errors are the most common way engineering code kills a project
quietly: a 40 interpreted as metres instead of millimetres is a factor of
1000 on every dimension and no exception is raised. Hence this file exists.
"""

G = 9.80665        # standard gravity, m/s^2 (CGPM 1901)
ATM_PA = 101_325.0 # standard atmosphere, Pa
MM = 1e-3
BAR = 1e5


def mm_to_m(x: float) -> float:
    return x * MM


def m_to_mm(x: float) -> float:
    return x / MM


def bar_to_pa(x: float) -> float:
    return x * BAR


def pa_to_bar(x: float) -> float:
    return x / BAR


def pa_to_m_head(x: float, density: float) -> float:
    """Pressure to metres of water column, for pump curves."""
    return x / (density * G)


def litres_per_min_to_m3s(q: float) -> float:
    return q * 1e-3 / 60.0

"""Seawater properties, with the range of validity written down.

Source for density and viscosity: EOS-80 (UNESCO 1983) first-order terms
and the standard seawater viscosity correlation (Sharqawy et al. 2010).
Values are only valid in the ranges stated in each docstring. Outside them
this module raises rather than extrapolating, because a plausible number
outside its range is worse than an exception.

These are the weakest link in the whole library: an error of 2 kg/m3 in
density is a real mass error on a 200 kg pod. If a bench measurement
disagrees with these numbers, the bench wins and this table gets corrected.
"""

from .units import G

# --- density ---------------------------------------------------------------

def density(t_c: float = 10.0, salinity_psu: float = 35.0) -> float:
    """Density in kg/m3 at 1 atm.

    EOS-80 first-order sigma-t, valid 0 <= t <= 40 C, 0 <= S <= 42 psu.
    1028.1 kg/m3 at 0 C / 35 psu; 1026.9 at 10 C; 1023.3 at 25 C.
    """
    if not (0.0 <= t_c <= 40.0):
        raise ValueError(f"temperature {t_c} C outside EOS-80 range 0-40 C")
    if not (0.0 <= salinity_psu <= 42.0):
        raise ValueError(f"salinity {salinity_psu} psu outside EOS-80 range 0-42 psu")
    # sigma_t at S=35, 1 atm (EOS-80 first-order fit); salinity term at 0.8/psu
    sigma_35 = 28.106 - 0.0735 * t_c - 0.00469 * t_c * t_c
    return 1000.0 + sigma_35 + 0.8 * (salinity_psu - 35.0)


def density_at_pressure(t_c: float = 10.0, salinity_psu: float = 35.0,
                        depth_m: float = 0.0) -> float:
    """Density including the isothermal compressibility term.

    Compressibility 4.5e-10 /Pa: about 0.5% at 100 m, 5% at 1000 m. Worth
    including for a 1200 m design case, negligible for the bench rig.
    """
    rho0 = density(t_c, salinity_psu)
    p = G * rho0 * depth_m
    return rho0 * (1.0 + 4.5e-10 * p)


# --- viscosity -------------------------------------------------------------

def dynamic_viscosity(t_c: float = 10.0, salinity_psu: float = 35.0) -> float:
    """Absolute viscosity in Pa.s, valid 0-180 C.

    ~1.35e-3 Pa.s at 10 C / 35 psu against 1.31e-3 for fresh water: the
    salinity effect is small, the temperature effect is not (halves by 30 C).
    """
    if not (0.0 <= t_c <= 180.0):
        raise ValueError(f"temperature {t_c} C outside 0-180 C range")
    s = salinity_psu / 1000.0
    mu_w = 4.2844e-5 + 1.0 / (0.157 * (t_c + 64.993) ** 2 - 91.296)
    a = 1.541 + 1.998e-2 * t_c - 9.52e-5 * t_c * t_c
    b = 7.974 - 7.561e-2 * t_c + 4.724e-4 * t_c * t_c
    return mu_w * (1.0 + a * s + b * s * s)


def kinematic_viscosity(t_c: float = 10.0, salinity_psu: float = 35.0) -> float:
    """Kinematic viscosity in m2/s. ~1.31e-6 at 10 C - used for Reynolds."""
    return dynamic_viscosity(t_c, salinity_psu) / density(t_c, salinity_psu)


# --- oxygen (needed by the sorbent and algae work) -------------------------

def oxygen_saturation_mg_l(t_c: float = 10.0, salinity_psu: float = 35.0) -> float:
    """Dissolved oxygen at air saturation, mg/L (Benson & Krause 1984 fit).

    ~9.4 mg/L at 10 C / 35 psu. Supersaturation is not modelled; if a site
    reads above this, the sensor is the suspect, not the water.
    """
    if not (0.0 <= t_c <= 40.0):
        raise ValueError(f"temperature {t_c} C outside 0-40 C range")
    t = t_c
    ln_c = (-139.34411 + 1.575701e5 / (t + 273.15)
            - 6.642308e7 / (t + 273.15) ** 2
            + 1.243800e10 / (t + 273.15) ** 3
            - 8.621949e11 / (t + 273.15) ** 4)
    import math
    c_fresh = math.exp(ln_c)                 # 11.3 mg/L at 10 C, fresh
    # linear salinity correction, ~20% loss at 35 psu (Weiss 1970, first order)
    return c_fresh * (1.0 - 5.8e-3 * salinity_psu)

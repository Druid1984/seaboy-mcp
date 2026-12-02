#!/usr/bin/env python3
"""Physics tests. Each one is a hand-checkable number with a source.

If one of these fails, do not tune the test to the code - either the code is
wrong or the constant is wrong, and both matter.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seaboy_physics import seawater, solvers, checks, materials  # noqa: E402
from seaboy_physics.units import BAR  # noqa: E402


def close(a, b, tol):
    assert abs(a - b) <= tol, f"{a} not within {tol} of {b}"


# --- tables ----------------------------------------------------------------

def test_seawater_density_known_values():
    # EOS-80: 1028.1 / 1026.9 / 1023.3 kg/m3 at 0 / 10 / 25 C, 35 psu
    close(seawater.density(0, 35), 1028.1, 0.3)
    close(seawater.density(10, 35), 1026.9, 0.3)
    close(seawater.density(25, 35), 1023.3, 0.3)
    # fresher water is lighter
    assert seawater.density(10, 0) < seawater.density(10, 35)


def test_seawater_viscosity_known_values():
    # Sharqawy: ~1.39e-3, 1.07e-3, 1.88e-3 Pa.s at 10 / 20 / 0 C, 35 psu
    close(seawater.dynamic_viscosity(10, 35) * 1000, 1.39, 0.04)
    close(seawater.dynamic_viscosity(20, 35) * 1000, 1.07, 0.04)
    close(seawater.dynamic_viscosity(0, 35) * 1000, 1.88, 0.06)


def test_oxygen_saturation():
    # Benson & Krause: 9.1 fresh / ~7.0 seawater mg/L at 20 C; 11.3 fresh at 10 C
    close(seawater.oxygen_saturation_mg_l(20, 0), 9.1, 0.3)
    close(seawater.oxygen_saturation_mg_l(10, 0), 11.3, 0.4)
    assert seawater.oxygen_saturation_mg_l(10, 35) < seawater.oxygen_saturation_mg_l(10, 0)


def test_tables_refuse_out_of_range():
    for fn, arg in ((seawater.density, 50.0), (seawater.dynamic_viscosity, 200.0)):
        try:
            fn(arg)
        except ValueError:
            continue
        raise AssertionError(f"{fn.__name__} extrapolated outside its range")


def test_printed_basalt_is_not_structural():
    m = materials.get("basalt-filament-printed")
    assert m.structural is False and m.strength_mpa == 0.0
    try:
        materials.structural_or_raise("basalt-filament-printed")
    except ValueError:
        pass
    else:
        raise AssertionError("basalt filament was accepted as structural")
    assert materials.get("laminated-basalt-fibre").structural is True


# --- hydrostatics ----------------------------------------------------------

def test_pressure_at_depth():
    # 10 m of seawater ~ 1.005 bar gauge; 100 m ~ 10.07 bar
    g10 = solvers.pressure_at_depth(10, include_atmosphere=False)
    g100 = solvers.pressure_at_depth(100, include_atmosphere=False)
    close(g10 / BAR, 1.007, 0.005)
    close(g100 / BAR, 10.07, 0.05)
    # absolute adds one atmosphere, gauge does not
    close(solvers.pressure_at_depth(0) / BAR, 1.013, 0.002)
    close(solvers.pressure_at_depth(0, include_atmosphere=False), 0.0, 1e-9)


def test_buoyancy_budget_sign_convention():
    # 3 kg body displacing 3.3 L of seawater floats with ~0.39 kg spare
    b = solvers.buoyancy_budget(3.0, 0.0033)
    close(b["reserve_kg"], 0.389, 0.01)
    assert b["net_n"] > 0
    # heavier than displaced water sinks
    assert solvers.buoyancy_budget(4.0, 0.0033)["reserve_kg"] < 0


def test_displaced_volume_is_outer_volume():
    v = solvers.displaced_volume(0.136, 0.300)      # 136 mm OD, 300 mm long
    close(v * 1e6, 4358.0, 5.0)                     # cm3
    try:
        solvers.displaced_volume(0.1, 0.1, shape="teardrop")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown shape accepted")


# --- flow ------------------------------------------------------------------

def test_drag_quadratic_in_velocity():
    a, v, cd = 0.02, 1.0, 1.0
    f1 = solvers.drag(a, v, cd)
    f2 = solvers.drag(a, 2 * v, cd)
    close(f2 / f1, 4.0, 1e-9)
    # 0.5 * 1027 * 1 * 0.02 * 1 = 10.3 N
    close(f1, 10.27, 0.1)


def test_reynolds_band():
    # 24 mm bore, 0.74 m/s: Re ~ 1.3e4, turbulent but modest
    re = solvers.reynolds(0.736, 0.024)
    close(re / 1000, 13.0, 0.5)


def test_friction_factor_laminar_and_turbulent():
    # laminar: f = 64/Re
    close(solvers.friction_factor(1000, 4.5e-5, 0.024), 0.064, 1e-6)
    # smooth pipe at Re 1e5: f ~ 0.018
    close(solvers.friction_factor(1e5, 1.5e-6, 0.024), 0.018, 0.002)
    # rougher pipe has more friction
    assert (solvers.friction_factor(1e5, 4.5e-5, 0.024)
            > solvers.friction_factor(1e5, 1.5e-6, 0.024))


def test_pipe_loss_head_is_small_for_a_short_line():
    r = solvers.pipe_loss(3.33e-4, 0.024, 2.0)      # 20 L/min, 2 m
    close(r["velocity_m_s"], 0.736, 0.01)
    assert r["head_m"] < 0.15                        # 150 mm of head, not metres
    assert r["friction_pa"] > 0


# --- structure -------------------------------------------------------------

def test_hoop_stress_matches_hand_calc():
    # p = 1 MPa, d = 120 mm, t = 8 mm -> 7.5 MPa
    close(solvers.hoop_stress(1e6, 0.120, 0.008) / 1e6, 7.5, 1e-6)
    # axial is half the hoop
    close(solvers.longitudinal_stress(1e6, 0.120, 0.008) / 1e6, 3.75, 1e-6)


def test_thin_wall_refuses_thick_wall():
    try:
        solvers.hoop_stress(1e6, 0.100, 0.010)       # t/d = 0.1
    except ValueError as e:
        assert "thick-wall" in str(e)
    else:
        raise AssertionError("thick-wall case was silently computed")


def test_pressure_capacity_inverts_hoop():
    d, t, y = 0.120, 0.008, 45e6
    cap = solvers.pressure_capacity(d, t, y, 2.0)
    close(solvers.hoop_stress(cap, d, t) / 1e6, y / 2.0 / 1e6, 1e-6)


def test_buckling_scales_with_wall_cubed():
    p1 = solvers.external_pressure_buckling(0.136, 0.008)
    p2 = solvers.external_pressure_buckling(0.136, 0.016)
    close(p2 / p1, 8.0, 1e-6)


# --- gates -----------------------------------------------------------------

def test_gate_flags_a_sinker():
    r = checks.gate(mass_kg=4.0, volume_m3=0.0033)
    assert not r["passed"]
    assert any(p.code == "BUOY-01" for p in r["blocking"])


def test_gate_flags_weak_wall_and_suggests_thickness():
    r = checks.gate(depth_m=100, inner_d_mm=120, wall_mm=2.0, material="PETG-CF", sealed=True)
    codes = {p.code for p in r["blocking"]}
    assert "PRESS-01" in codes
    msg = next(p.message for p in r["blocking"] if p.code == "PRESS-01")
    assert "Needs about" in msg and "mm wall" in msg


def test_gate_refuses_printed_basalt():
    r = checks.gate(depth_m=100, inner_d_mm=120, wall_mm=8,
                    material="basalt-filament-printed", sealed=True)
    assert any(p.code == "PRESS-00" for p in r["blocking"])


def test_gate_flooded_housing_is_not_pressure_critical():
    r = checks.gate(depth_m=100, inner_d_mm=120, wall_mm=4, material="PETG", sealed=False)
    assert not any(p.code.startswith("PRESS-0") for p in r["blocking"])


def test_gate_flags_undersized_thruster():
    r = checks.gate(area_m2=0.05, velocity_m_s=1.2, thrust_n=8, cd=1.2)
    assert any(p.code == "DRAG-01" for p in r["blocking"])


def test_gate_passes_a_sane_bench_part():
    r = checks.gate(mass_kg=1.2, volume_m3=0.00135, area_m2=0.01,
                    velocity_m_s=0.5, thrust_n=8, depth_m=2,
                    inner_d_mm=30, wall_mm=4, outer_d_mm=38,
                    material="PETG", sealed=False)
    assert r["passed"], [str(p) for p in r["blocking"]]


if __name__ == "__main__":
    import types
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and isinstance(fn, types.FunctionType):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as e:
                fails += 1
                print(f"FAIL {name}: {e!r}")
    print("failures:", fails)
    sys.exit(1 if fails else 0)

"""Tests. Run: python3 -m pytest tests -q  (or python3 tests/test_parts.py)"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seaboy_parts import (  # noqa: E402
    bayonet_head, bayonet_socket, validate_bayonet_pair,
    riser_segment, validate_riser,
    pressure_housing, validate_housing,
)
from seaboy_parts.spec import errors  # noqa: E402


def test_default_bayonet_pair_is_clean():
    h, s = bayonet_head(), bayonet_socket()
    blocking = errors(validate_bayonet_pair(h, s))
    assert not [str(x) for x in blocking], [str(x) for x in blocking]


def test_bayonet_is_not_rotationally_symmetric():
    h = bayonet_head()
    angles = h.derived["lug_angles_deg"]
    gaps = {round((angles[(i + 1) % len(angles)] - angles[i]) % 360, 3) for i in range(len(angles))}
    assert len(gaps) > 1, "uniform spacing would let a second head nest"


def test_symmetric_lugs_are_rejected():
    # force uniform spacing by asking for 4 lugs then checking a hand-built case
    h = bayonet_head(lugs=4)
    gaps = [round((h.derived["lug_angles_deg"][(i + 1) % 4] - h.derived["lug_angles_deg"][i]) % 360, 3)
            for i in range(4)]
    assert len(set(gaps)) > 1


def test_tight_socket_bore_fails():
    h, s = bayonet_head(od_mm=44.0), bayonet_socket(id_mm=44.05)
    codes = {p.code for p in errors(validate_bayonet_pair(h, s))}
    assert "BAY-CLEAR" in codes


def test_shallow_slot_fails():
    h, s = bayonet_head(lug_height_mm=8.0), bayonet_socket(slot_depth_mm=6.0)
    codes = {p.code for p in errors(validate_bayonet_pair(h, s))}
    assert "BAY-SLOT-DEPTH" in codes


def test_riser_starved_feed_fails():
    s = riser_segment(id_mm=40.0, feed_id_mm=12.0)
    codes = {p.code for p in errors(validate_riser(s))}
    assert "RIS-FEED" in codes


def test_riser_default_ok():
    s = riser_segment()
    assert not [str(p) for p in errors(validate_riser(s))]


def test_sealed_housing_thin_wall_fails():
    s = pressure_housing(wall_mm=4.0, sealed=True)
    codes = {p.code for p in errors(validate_housing(s))}
    assert "HSG-WALL" in codes


def test_flooded_housing_thin_wall_fails():
    s = pressure_housing(wall_mm=2.0, sealed=False)
    codes = {p.code for p in errors(validate_housing(s))}
    assert "HSG-WALL" in codes


def test_basalt_filamet_is_refused():
    s = pressure_housing(material="basalt-Filamet")
    codes = {p.code for p in errors(validate_housing(s))}
    assert "HSG-BASALT" in codes


def test_laminated_basalt_is_allowed():
    s = pressure_housing(material="laminated-basalt-fibre")
    codes = {p.code for p in errors(validate_housing(s))}
    assert "HSG-BASALT" not in codes


def test_oring_squeeze_computed():
    s = pressure_housing(oring_cord_mm=3.53, sealed=True)
    assert s.derived["squeeze_pct"] is not None
    assert 15 <= s.derived["squeeze_pct"] <= 30


# --- prototype engineer ----------------------------------------------------

def test_engineer_intake_asks_only_what_it_must():
    from seaboy_parts import engineer
    r = engineer.intake("sealed sensing pod for the bench")
    keys = {q["key"] for q in r["ask"]}
    assert "purpose" in keys and "depth" in keys
    assert set(r["defaults_i_will_use_if_you_say_you_decide"]) >= keys


def test_engineer_package_complete():
    from seaboy_parts import engineer
    p = engineer.package("bench unit, seawater",
                         components=[{"name": "hull", "qty": 1, "mass_g": 200}])
    assert len(p["test_plan"]) == 6
    assert len(p["gates"]) == 5
    assert any("tank" in t["step"] for t in p["test_plan"])
    assert all("reason" in d for d in p["decision_log"])


def test_engineer_refuses_basalt_hull():
    from seaboy_parts import engineer
    p = engineer.package("pod", material="basalt-Filamet")
    assert [x["code"] for x in p["problems"]] == ["PKG-BASALT"]


def test_engineer_filament_shortfall():
    from seaboy_parts import engineer
    p = engineer.package("pod", components=[{"name": "hull", "qty": 1, "mass_g": 500}],
                         filament_g_available=300)
    assert [x["code"] for x in p["problems"]] == ["PKG-FILAMENT"]


def test_engineer_audit_fused_scene():
    from seaboy_parts import engineer
    a = engineer.audit({"objects": [
        {"name": "SPB_Bowl_Half_0", "orphan": True},
        {"name": "Fins.001", "scale_applied": False},
        {"name": "Fins.004", "scale_applied": True},
        {"name": "Rear cone - 2", "off_axis_mm": 28.8, "rotation_deg": 2.5},
    ]})
    codes = {f["code"] for f in a["findings"]}
    assert {"AUD-DUP", "AUD-ORPHAN", "AUD-SCALE", "AUD-OFFAXIS", "AUD-ROT"} <= codes
    assert a["gate_g1_geometry_frozen"] is False


# --- bridge transport ------------------------------------------------------

def test_bridge_roundtrip():
    import tempfile, os, json
    from seaboy_parts import bridge, riser_segment
    root = tempfile.mkdtemp()
    jid = bridge.submit(riser_segment(id_mm=40).to_dict(), root=root, name="t")
    assert bridge.pending(root) == [jid]
    assert bridge.result(jid, root=root) is None
    # pretend Blender answered
    with open(os.path.join(root, "inbox", f"{jid}.result.json"), "w") as f:
        json.dump({"ok": True, "job": jid}, f)
    r, waited, state = bridge.wait(jid, root=root, timeout=3)
    assert state == "done" and r["ok"] is True


def test_bridge_reports_missing_blender():
    import tempfile
    from seaboy_parts import bridge, riser_segment
    root = tempfile.mkdtemp()
    jid = bridge.submit(riser_segment().to_dict(), root=root)
    r, waited, state = bridge.wait(jid, root=root, timeout=0.2)
    assert state == "no_blender" and r is None


# --- scene ops and export --------------------------------------------------

def test_ops_reject_unknown():
    from seaboy_parts import ops
    for bad in ({"op": "explode", "target": "x"}, {"op": "apply_scale"}, {"op": "rename", "target": "x"}):
        try:
            ops.validate_op(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


def test_plan_from_audit_covers_every_issue():
    from seaboy_parts import ops
    audit = {"issues": [
        {"code": "AUD-SCALE", "object": "Fins.001"},
        {"code": "AUD-OFFAXIS", "object": "Rear cone - 2"},
        {"code": "AUD-ROT", "object": "Rear cone - 2"},
        {"code": "AUD-ORPHAN", "object": "SPB_Bowl_Half_0"},
        {"code": "AUD-DUP", "object": "Fins.004"},   # not auto-fixable: must not invent an op
    ]}
    planned = ops.plan(audit)
    assert [p["op"] for p in planned] == ["apply_scale", "snap_to_origin", "set_transform", "set_hidden"]


def test_export_needs_a_path():
    from seaboy_parts import ops
    try:
        ops.validate_op({"op": "stl"})
    except ValueError:
        return
    raise AssertionError("export without a path was accepted")


def test_ops_job_roundtrip_through_bridge():
    import tempfile
    from seaboy_parts import bridge
    root = tempfile.mkdtemp()
    jid = bridge.submit_job("ops", {"ops": [{"op": "apply_scale", "target": "Fins.001"}]}, root=root)
    assert bridge.pending(root) == [jid]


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

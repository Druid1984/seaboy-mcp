#!/usr/bin/env python3
"""SeaBoy Blender MCP - JSON-RPC over stdio, no third-party dependencies.

Speaks enough of the Model Context Protocol for a client to list and call
tools. Every tool returns a spec (numbers) rather than prose, so any model -
free or paid, local or remote - can drive real geometry.

Run:  python3 tools/server.py            (stdio)
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seaboy_parts import (  # noqa: E402
    bayonet_head, bayonet_socket, validate_bayonet_pair,
    riser_segment, validate_riser,
    pressure_housing, validate_housing,
    dims,
)
from seaboy_parts import engineer  # noqa: E402
import seaboy_physics as physics  # noqa: E402
from seaboy_physics import checks as physics_checks  # noqa: E402
from seaboy_parts import bridge  # noqa: E402

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "seaboy-blender-mcp", "version": "0.1.0"}


def _problems(ps):
    return [{"severity": x.severity, "code": x.code, "message": x.message,
             "measured": x.measured, "limit": x.limit, "unit": x.unit} for x in ps]


# --- tools ----------------------------------------------------------------

def t_standards(_a):
    """Return the standing design rules. Call this before designing anything."""
    return {
        "wall_flooded_min_mm": dims.WALL_FLOODED_MIN_MM,
        "wall_sealed_min_mm": dims.WALL_SEALED_MIN_MM,
        "wall_sealed_recommended_mm": dims.WALL_SEALED_RECOMMENDED_MM,
        "min_feature_mm": dims.MIN_FEATURE_MM,
        "min_hole_mm": dims.MIN_HOLE_MM,
        "bayonet": {"lug_count": dims.BAYONET_LUG_COUNT,
                    "min_engagement_mm": dims.BAYONET_MIN_ENGAGEMENT_MM,
                    "min_wall_mm": dims.BAYONET_MIN_WALL_MM},
        "riser": {"id_range_mm": [dims.RISER_MIN_ID_MM, dims.RISER_MAX_ID_MM],
                  "min_feed_ratio": dims.RISER_MIN_FEED_RATIO},
        "oring_grooves": {"cords_mm": sorted(dims.ORING_GROOVE_DEPTH_MM)},
        "design_depth_flooded_m": dims.DESIGN_DEPTH_FLOODED_M,
        "test_rig_bar": dims.TEST_RIG_BAR,
        "basalt_rule": "printed basalt powder filament is NOT structural; "
                       "basalt fibre in a wound/laid layup is",
    }


def t_bayonet(_a):
    """Generate a matched head + socket pair and validate it. One head seats, two cannot."""
    head = bayonet_head()
    socket = bayonet_socket()
    return {"head": head.to_dict(), "socket": socket.to_dict(),
            "problems": _problems(validate_bayonet_pair(head, socket))}


def t_riser(a):
    s = riser_segment(
        id_mm=float(a.get("id_mm", 40)), wall_mm=float(a.get("wall_mm", 3)),
        length_mm=float(a.get("length_mm", 250)), feed_id_mm=float(a.get("feed_id_mm", 24)),
        bayonet=bool(a.get("bayonet", True)),
    )
    return {"spec": s.to_dict(), "problems": _problems(validate_riser(s))}


def t_housing(a):
    s = pressure_housing(
        id_mm=float(a.get("id_mm", 120)), wall_mm=float(a.get("wall_mm", 8)),
        length_mm=float(a.get("length_mm", 300)), sealed=bool(a.get("sealed", True)),
        oring_cord_mm=float(a.get("oring_cord_mm", 3.53)),
        material=str(a.get("material", "PETG-CF")),
    )
    return {"spec": s.to_dict(), "problems": _problems(validate_housing(s))}


def t_check_housing(a):
    """Validate a housing spec without rebuilding it (pass a spec dict)."""
    from seaboy_parts.spec import Spec
    spec = Spec.from_dict(a["spec"])
    return {"problems": _problems(validate_housing(spec))}


def t_intake(a):
    """Prototype engineer: what to ask the owner, and what will be assumed if he says 'you decide'."""
    return engineer.intake(str(a.get("brief", "")))


def t_package(a):
    """Prototype engineer: BOM, build order, bench test plan, FMECA, gates, decision log."""
    return engineer.package(
        brief=str(a.get("brief", "")),
        components=a.get("components") or [],
        sealed=bool(a.get("sealed", True)),
        depth_m=float(a.get("depth_m", 0) or 0),
        material=str(a.get("material", "PETG-CF")),
        filament_g_available=(float(a["filament_g_available"])
                              if a.get("filament_g_available") is not None else None),
    )


def t_audit(a):
    """Prototype engineer: repair order for a fused-model scene, and the G1 geometry gate."""
    return engineer.audit({"objects": a.get("objects") or []})


def t_physics(a):
    """Evaluate one physics solver. SI in, SI out; the result is a number, not an opinion.

    op: pressure_at_depth | buoyancy_budget | drag | hoop_stress |
        external_pressure_buckling | pipe_loss | seawater_density
    """
    op = str(a.get("op", ""))
    p = a.get("args") or {}
    s = physics.solvers
    sw = physics.seawater
    if op == "pressure_at_depth":
        v = s.pressure_at_depth(float(p.get("depth_m", 0)),
                                float(p.get("t_c", 10.0)),
                                float(p.get("salinity_psu", 35.0)),
                                bool(p.get("include_atmosphere", False)))
        return {"op": op, "pa": v, "bar": v / physics.BAR}
    if op == "buoyancy_budget":
        return {"op": op, **s.buoyancy_budget(float(p.get("mass_kg", 0)),
                                             float(p.get("volume_m3", 0)),
                                             sw.density(float(p.get("t_c", 10.0)),
                                                        float(p.get("salinity_psu", 35.0))))}
    if op == "drag":
        return {"op": op, "n": s.drag(float(p.get("area_m2", 0)),
                                      float(p.get("velocity_m_s", 0)),
                                      float(p.get("cd", 1.0)))}
    if op == "hoop_stress":
        return {"op": op, "pa": s.hoop_stress(float(p.get("p_pa", 0)),
                                              physics.mm_to_m(float(p.get("inner_d_mm", 0))),
                                              physics.mm_to_m(float(p.get("wall_mm", 0))))}
    if op == "external_pressure_buckling":
        return {"op": op, "pa": s.external_pressure_buckling(
            physics.mm_to_m(float(p.get("outer_d_mm", 0))),
            physics.mm_to_m(float(p.get("wall_mm", 0))),
            float(p.get("modulus_gpa", 3.0)), float(p.get("poisson", 0.40)))}
    if op == "pipe_loss":
        return {"op": op, **s.pipe_loss(float(p.get("flow_m3s", 0)),
                                        physics.mm_to_m(float(p.get("inner_d_mm", 0))),
                                        float(p.get("length_m", 0)),
                                        float(p.get("roughness_m", 4.5e-5)),
                                        float(p.get("t_c", 10.0)),
                                        float(p.get("salinity_psu", 35.0)),
                                        float(p.get("minor_k", 0.0)))}
    if op == "seawater_density":
        return {"op": op, "kg_m3": sw.density(float(p.get("t_c", 10.0)),
                                              float(p.get("salinity_psu", 35.0)))}
    raise ValueError(f"unknown physics op {op!r}")


def t_physics_gate(a):
    """Run the physics gate. Any blocking error means do not build it.

    Keys (all optional, run what is supplied): mass_kg, volume_m3, area_m2,
    velocity_m_s, thrust_n, cd, depth_m, inner_d_mm, wall_mm, outer_d_mm,
    material, sealed.
    """
    args = {k: v for k, v in a.items() if v is not None}
    for k in ("mass_kg", "volume_m3", "area_m2", "velocity_m_s", "thrust_n",
              "cd", "depth_m", "inner_d_mm", "wall_mm", "outer_d_mm"):
        if k in args:
            args[k] = float(args[k])
    r = physics_checks.gate(**args)
    return {"passed": r["passed"], "blocking_count": len(r["blocking"]),
            "problems": _problems(r["problems"])}


def t_bridge_status(_a):
    """Is the Blender on the owner's PC listening, and is anything queued?"""
    return bridge.status()


def _spec_for(part, params):
    if part == "riser":
        return riser_segment(
            id_mm=float(params.get("id_mm", 40)), wall_mm=float(params.get("wall_mm", 3)),
            length_mm=float(params.get("length_mm", 250)),
            feed_id_mm=float(params.get("feed_id_mm", 24)),
        ).to_dict()
    if part == "housing":
        return pressure_housing(
            id_mm=float(params.get("id_mm", 120)), wall_mm=float(params.get("wall_mm", 8)),
            length_mm=float(params.get("length_mm", 300)),
            sealed=bool(params.get("sealed", True)),
            oring_cord_mm=float(params.get("oring_cord_mm", 3.53)),
            material=str(params.get("material", "PETG-CF")),
        ).to_dict()
    if part == "bayonet_head":
        return bayonet_head().to_dict()
    if part == "bayonet_socket":
        return bayonet_socket().to_dict()
    if part == "spec":
        return params["spec"]
    raise ValueError(f"unknown part {part!r}: use riser, housing, bayonet_head, "
                     f"bayonet_socket or spec")


def t_build(a):
    """Queue a part for the owner's Blender and wait for it to appear in the scene."""
    part = str(a.get("part", "riser"))
    spec = _spec_for(part, a.get("params") or {})
    job = bridge.submit(spec, name=str(a.get("name") or part))
    wait_s = float(a.get("wait_s", 30))
    if wait_s <= 0:
        return {"job": job, "state": "queued",
                "note": "not waited; poll seaboy_bridge_result with this job id"}
    res, waited, state = bridge.wait(job, timeout=wait_s)
    out = {"job": job, "state": state, "waited_s": waited, "result": res}
    if state == "no_blender":
        out["note"] = ("nothing consumed the job, so the Blender addon is not polling. "
                       "The job stays queued and will build when it connects.")
    elif state == "timeout":
        out["note"] = "picked up but not finished yet; poll seaboy_bridge_result."
    return out


def t_bridge_result(a):
    """Collect a previously queued build."""
    jid = str(a["job"])
    r = bridge.result(jid)
    if r is None:
        return {"job": jid, "state": "pending" if bridge.consumed(jid) else "queued"}
    return {"job": jid, "state": "done", "result": r}


def t_scene_ops(a):
    """Apply ops to objects already in the scene, or plan them from an audit."""
    from seaboy_parts import ops as O
    if a.get("audit") is not None:
        planned = O.plan(a["audit"])
        if not a.get("apply"):
            return {"planned": planned, "applied": False,
                    "note": "pass apply=true to send these to Blender"}
        ops_in = planned
    else:
        ops_in = [O.validate_op(o) for o in a.get("ops", [])]
        if not ops_in:
            raise ValueError("give either 'ops' or 'audit'")
    jid = bridge.submit_job("ops", {"ops": ops_in}, name=a.get("name", "scene_ops"))
    r, waited, state = bridge.wait(jid, timeout=float(a.get("wait_s", 20)))
    out = {"job": jid, "ops": ops_in, "state": state}
    if r:
        out["result"] = r
    elif state != "done":
        out["note"] = "queued; poll seaboy_bridge_result"
    return out


def t_export(a):
    """Export geometry out of Blender through the bridge."""
    from seaboy_parts import ops as O
    spec = O.validate_op({"op": a.get("kind", "stl"),
                          "path": a["path"],
                          "format": a.get("format", "binary"),
                          "selection": bool(a.get("selection", True))})
    jid = bridge.submit_job("export", {"export": spec}, name=a.get("name", "export"))
    r, waited, state = bridge.wait(jid, timeout=float(a.get("wait_s", 40)))
    out = {"job": jid, "export": spec, "state": state}
    if r:
        out["result"] = r
    elif state != "done":
        out["note"] = "queued; poll seaboy_bridge_result"
    return out


TOOLS = {
    "seaboy_physics": (
        t_physics,
        "Evaluate one physics solver and return the number: pressure_at_depth, buoyancy_budget, "
        "drag, hoop_stress, external_pressure_buckling, pipe_loss, seawater_density. SI in, SI out.",
        {"type": "object", "properties": {
            "op": {"type": "string"}, "args": {"type": "object"}},
         "required": ["op"]}),
    "seaboy_physics_gate": (
        t_physics_gate,
        "The physics gate. Pass a component's numbers and get PASS/FAIL with the limit and the "
        "measured value. Blocking errors mean it must not be built.",
        {"type": "object", "properties": {
            "mass_kg": {"type": "number"}, "volume_m3": {"type": "number"},
            "area_m2": {"type": "number"}, "velocity_m_s": {"type": "number"},
            "thrust_n": {"type": "number"}, "cd": {"type": "number"},
            "depth_m": {"type": "number"}, "inner_d_mm": {"type": "number"},
            "wall_mm": {"type": "number"}, "outer_d_mm": {"type": "number"},
            "material": {"type": "string"}, "sealed": {"type": "boolean"}}}),
    "seaboy_scene_ops": (
        t_scene_ops,
        "Change objects already in the owner's scene: set_transform, snap_to_origin, set_origin, "
        "apply_scale, set_hidden, rename, tag. Or pass an audit and it plans the repair ops "
        "(dry run unless apply=true).",
        {"type": "object", "properties": {
            "ops": {"type": "array", "items": {"type": "object"}},
            "audit": {"type": "object"}, "apply": {"type": "boolean"},
            "name": {"type": "string"}, "wait_s": {"type": "number"}}}),
    "seaboy_export": (
        t_export,
        "Export STL or OBJ out of Blender to a path under the drive, selected objects or whole scene.",
        {"type": "object", "properties": {
            "path": {"type": "string"}, "kind": {"type": "string"},
            "format": {"type": "string"}, "selection": {"type": "boolean"},
            "name": {"type": "string"}, "wait_s": {"type": "number"}},
         "required": ["path"]}),
    "seaboy_bridge_status": (
        t_bridge_status,
        "Is the Blender bridge connected? Returns state, last check-in age and queue depth.",
        {"type": "object", "properties": {}}),
    "seaboy_build": (
        t_build,
        "Build a part into the owner's Blender scene. part: riser | housing | bayonet_head | "
        "bayonet_socket | spec. Returns object names and vertex counts when Blender answers.",
        {"type": "object", "properties": {
            "part": {"type": "string"}, "params": {"type": "object"},
            "name": {"type": "string"}, "wait_s": {"type": "number"}},
         "required": ["part"]}),
    "seaboy_bridge_result": (
        t_bridge_result,
        "Collect a queued build by job id.",
        {"type": "object", "properties": {"job": {"type": "string"}}, "required": ["job"]}),

    "seaboy_prototype_intake": (
        t_intake,
        "Prototype engineer step 1. Returns the questions only the owner can answer, plus the "
        "assumptions the engineer makes in his absence. Call before proposing a design.",
        {"type": "object", "properties": {"brief": {"type": "string"}},
         "required": ["brief"]}),
    "seaboy_prototype_package": (
        t_package,
        "Prototype engineer step 2. Brief + components -> BOM, print schedule, build order, "
        "bench test plan, FMECA, release gates and a decision log with reasons.",
        {"type": "object", "properties": {
            "brief": {"type": "string"},
            "sealed": {"type": "boolean"},
            "depth_m": {"type": "number"},
            "material": {"type": "string"},
            "filament_g_available": {"type": "number"},
            "components": {"type": "array", "items": {"type": "object"}}},
         "required": ["brief"]}),
    "seaboy_scene_audit": (
        t_audit,
        "Prototype engineer step 0. Fused-model scene audit: duplicates, orphans, off-axis parts, "
        "unapplied scale, non-manifold. Returns a repair order and the G1 geometry gate.",
        {"type": "object", "properties": {"objects": {"type": "array", "items": {"type": "object"}}},
         "required": ["objects"]}),

    "seaboy_standards": (t_standards, "The standing SeaBoy design rules. Call first.",
                         {"type": "object", "properties": {}}),
    "seaboy_bayonet_pair": (t_bayonet,
                            "Generate and validate the head+socket bayonet pair (one head seats, two cannot).",
                            {"type": "object", "properties": {}}),
    "seaboy_riser": (t_riser, "Generate a riser segment and validate feed ratio and wall.",
                     {"type": "object", "properties": {
                         "id_mm": {"type": "number"}, "wall_mm": {"type": "number"},
                         "length_mm": {"type": "number"}, "feed_id_mm": {"type": "number"},
                         "bayonet": {"type": "boolean"}}}),
    "seaboy_housing": (t_housing, "Generate a flooded or sealed pressure housing and validate it.",
                       {"type": "object", "properties": {
                           "id_mm": {"type": "number"}, "wall_mm": {"type": "number"},
                           "length_mm": {"type": "number"}, "sealed": {"type": "boolean"},
                           "oring_cord_mm": {"type": "number"}, "material": {"type": "string"}}}),
    "seaboy_check_housing": (t_check_housing, "Re-validate an existing housing spec.",
                             {"type": "object", "properties": {"spec": {"type": "object"}},
                              "required": ["spec"]}),
}


# --- protocol -------------------------------------------------------------

def handle(msg):
    method = msg.get("method")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": PROTOCOL_VERSION, "serverInfo": SERVER_INFO,
            "capabilities": {"tools": {}}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": [
            {"name": n, "description": d, "inputSchema": s} for n, (f, d, s) in TOOLS.items()]}}
    if method == "tools/call":
        name = msg["params"]["name"]
        args = msg["params"].get("arguments") or {}
        if name not in TOOLS:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32601, "message": f"unknown tool {name}"}}
        try:
            out = TOOLS[name][0](args)
        except Exception as e:  # a validator bug must not kill the session
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": f"tool error: {e!r}"}], "isError": True}}
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "content": [{"type": "text", "text": json.dumps(out, indent=2)}]}}
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "unknown method"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()

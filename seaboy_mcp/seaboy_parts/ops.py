"""Operations the bridge can run in Blender beyond making new parts.

Two kinds:
  * object ops   - act on what is already in the scene (transform, hide, tag)
  * export ops   - write geometry out of Blender (STL, and a scene audit)

An op is a plain dict so it survives JSON unchanged:
    {"op": "set_transform", "target": "Rear cone - 2", "location": [0,0,0]}
"""
from __future__ import annotations

ALLOWED = {
    "set_transform",   # location / rotation_degrees / scale
    "snap_to_origin",  # clear object rotation+scale, zero location, keep mesh
    "set_origin",      # move the object origin to geometry / cursor / world origin
    "apply_scale",     # make scale 1 and bake it into the mesh
    "set_hidden",      # viewport + render visibility
    "rename",          # one object
    "tag",             # custom property, so parts can be found later
}

EXPORTS = {
    "stl",   # binary or ascii, selected or whole scene
    "obj",
}

def validate_op(op: dict) -> dict:
    """Refuse anything the addon cannot safely do, before it reaches Blender."""
    if not isinstance(op, dict):
        raise ValueError("op must be an object")
    kind = op.get("op")
    if kind in EXPORTS:
        fmt = op.get("format", "binary")
        if fmt not in ("binary", "ascii"):
            raise ValueError(f"export format must be binary or ascii, not {fmt!r}")
        if not op.get("path"):
            raise ValueError("export needs a path under the drive")
        return dict(op)
    if kind not in ALLOWED:
        raise ValueError(f"unknown op {kind!r}; allowed: {sorted(ALLOWED)}")
    if not op.get("target"):
        raise ValueError(f"op {kind!r} needs a target object name")
    if kind == "set_transform":
        for k in ("location", "rotation_degrees", "scale"):
            v = op.get(k)
            if v is not None and (not isinstance(v, list) or len(v) != 3):
                raise ValueError(f"{k} must be [x, y, z]")
    if kind == "rename" and not op.get("to"):
        raise ValueError("rename needs 'to'")
    return dict(op)

def plan(audit: dict) -> list:
    """Turn an audit into the op list that clears it. Deterministic.

    Mirrors the repair order in seaboy_scene_audit so the two agree.
    """
    ops = []
    for issue in audit.get("issues", []):
        code, obj = issue.get("code"), issue.get("object")
        if not obj:
            continue
        if code == "AUD-SCALE":
            ops.append(validate_op({"op": "apply_scale", "target": obj}))
        elif code == "AUD-OFFAXIS":
            ops.append(validate_op({"op": "snap_to_origin", "target": obj}))
        elif code == "AUD-ROT":
            ops.append(validate_op({"op": "set_transform", "target": obj,
                                    "rotation_degrees": [0.0, 0.0, 0.0]}))
        elif code == "AUD-ORPHAN":
            ops.append(validate_op({"op": "set_hidden", "target": obj, "hidden": True}))
    return ops

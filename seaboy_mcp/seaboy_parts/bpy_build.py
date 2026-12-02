"""Spec -> Blender. The only file that imports bpy.

Runs inside Blender (or via the MCP bridge inside Blender). The rest of the
library is pure Python and testable anywhere, which is the point: you can
verify a part's numbers on the machine before any of it reaches a viewport.

Usage in Blender's Python console:
    import sys; sys.path.insert(0, "/path/to/seaboy_mcp")
    from seaboy_parts.bpy_build import build
    from seaboy_parts import bayonet_head
    build(bayonet_head(), name="bayonet_head")
"""

import math


def _mesh_from_ring(outer, inner, z0, z1, name):
    """An annulus extruded between two z planes. outer/inner are [(x,y), ...]."""
    import bpy

    n = len(outer)
    verts = [(x, y, z0) for x, y in outer] + [(x, y, z0) for x, y in inner]
    verts += [(x, y, z1) for x, y in outer] + [(x, y, z1) for x, y in inner]

    faces = []
    for i in range(n):
        j = (i + 1) % n
        o0, o1 = i, j
        i0, i1 = n + i, n + j
        O0, O1 = 2 * n + i, 2 * n + j
        I0, I1 = 3 * n + i, 3 * n + j
        faces.append((O0, O1, I1, I0))    # top
        faces.append((i0, i1, o1, o0))    # bottom
        faces.append((o0, o1, O1, O0))    # outer wall
        faces.append((i1, i0, I0, I1))    # inner wall

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def build(spec, name=None, collection=None):
    """Build one spec. Returns the created list of objects."""
    import bpy
    from math import cos, sin, pi

    name = name or spec.params.get("name") or spec.kind
    made = []

    for pr in spec.primitives:
        op = pr["op"]
        if op == "cylinder":
            n = 96
            ro = pr["od"] / 2.0
            ri = pr["id"] / 2.0
            outer = [(ro * cos(2 * pi * i / n), ro * sin(2 * pi * i / n)) for i in range(n)]
            inner = [(ri * cos(2 * pi * i / n), ri * sin(2 * pi * i / n)) for i in range(n)]
            made.append(_mesh_from_ring(outer, inner, 0.0, pr["height"], f"{name}_{pr.get('role','body')}"))

        elif op == "tube":
            n = 96
            ro = pr["od_mm"] / 2.0
            ri = pr["id_mm"] / 2.0
            outer = [(ro * cos(2 * pi * i / n), ro * sin(2 * pi * i / n)) for i in range(n)]
            inner = [(ri * cos(2 * pi * i / n), ri * sin(2 * pi * i / n)) for i in range(n)]
            made.append(_mesh_from_ring(outer, inner, 0.0, pr["length_mm"], name))

        elif op == "lug":
            bpy.ops.mesh.primitive_cube_add(
                size=1.0, location=(pr["centre"][0] * 1.0, pr["centre"][1] * 1.0, pr["height"] / 2.0))
            ob = bpy.context.object
            ob.name = f"{name}_lug{pr['index']}"
            ob.scale = (pr["depth_mm"], pr["arc_deg"] / 90.0 * 4.0, pr["height"])
            ob.rotation_euler[2] = math.radians(pr["angle_deg"])
            made.append(ob)

        elif op == "oring_groove":
            # groove is a torus cutter; keep it as a separate object so the
            # boolean is explicit and survivable, rather than baked in
            bpy.ops.mesh.primitive_torus_add(
                major_radius=spec.derived["od_mm"] / 2.0 - pr["depth"] / 2.0,
                minor_radius=pr["depth"] / 2.0)
            ob = bpy.context.object
            ob.name = f"{name}_oring_groove_{pr['role']}"
            made.append(ob)

        elif op in ("slot", "bayonet_interface", "shoulder"):
            # geometry deferred to the boolean stage; recorded, not built blind
            continue

    if collection:
        for ob in made:
            for c in ob.users_collection:
                c.objects.unlink(ob)
            collection.objects.link(ob)
    return made

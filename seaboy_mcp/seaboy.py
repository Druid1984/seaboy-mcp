#!/usr/bin/env python3
"""SeaBoy command line - the same tools as the MCP server, typed by hand.

    python seaboy.py rules
    python seaboy.py riser --id 40 --wall 3 --length 250
    python seaboy.py housing --id 120 --wall 11 --sealed --depth 100
    python seaboy.py phys pressure --depth 40
    python seaboy.py gate --depth 100 --id 120 --wall 8 --sealed
    python seaboy.py build riser --id 40 --wall 3        (needs the Blender bridge)
    python seaboy.py status
    python seaboy.py tools

No model runs here. It is the library talking, which is why it costs nothing
and cannot invent a number.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools.server import TOOLS, _spec_for, t_standards  # noqa: E402
import seaboy_physics as physics  # noqa: E402


def _kv(argv):
    out = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            k = a[2:]
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                v = argv[i + 1]
                i += 2
            else:
                v = "true"
                i += 1
            out[k.replace("-", "_")] = _coerce(v)
        else:
            i += 1
    return out


def _coerce(v):
    if v.lower() in ("true", "yes", "on"):
        return True
    if v.lower() in ("false", "no", "off"):
        return False
    if v.lower() == "null":
        return None
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def _show(x):
    if isinstance(x, (dict, list)):
        print(json.dumps(x, indent=2))
    else:
        print(x)


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    rest = argv[1:]

    if cmd == "tools":
        for n, (_f, d, _s) in TOOLS.items():
            print(f"{n:26} {d.splitlines()[0][:90]}")
        return 0

    if cmd == "rules":
        _show(t_standards({}))
        return 0

    if cmd == "phys":
        names = sorted(n for n in dir(physics.solvers) if not n.startswith("_"))
        if not rest:
            print("solvers:\n  " + "\n  ".join(names))
            return 0
        fn = getattr(physics.solvers, rest[0], None)
        if fn is None:
            print(f"no solver {rest[0]!r}. try: python seaboy.py phys")
            return 2
        print(fn(**_kv(rest[1:])))
        return 0

    if cmd == "gate":
        kw = _kv(rest)
        depth = kw.pop("depth", 0)
        _show(physics.checks.gate(depth_m=float(depth), **kw))
        return 0

    # anything else is an MCP tool by name
    aliases = {"build": "seaboy_build", "status": "seaboy_bridge_status",
               "riser": "seaboy_riser", "housing": "seaboy_housing",
               "bayonet": "seaboy_bayonet_pair", "standards": "seaboy_standards",
               "check": "seaboy_check_housing", "audit": "seaboy_scene_audit",
               "package": "seaboy_prototype_package", "intake": "seaboy_prototype_intake",
               "export": "seaboy_export"}
    name = aliases.get(cmd, cmd)
    if name not in TOOLS:
        print(f"unknown command {cmd!r}. try: python seaboy.py tools")
        return 2
    args = _kv(rest)
    if name in ("seaboy_build", "seaboy_riser", "seaboy_housing",
                "seaboy_prototype_package", "seaboy_bayonet_pair"):
        p = dict(args)
        p.pop("part", None)
        if name == "seaboy_build":
            args["params"] = p
            args["part"] = rest[0] if rest and not rest[0].startswith("--") else "riser"
        elif name != "seaboy_prototype_package" and name != "seaboy_bayonet_pair":
            args = p
    _show(TOOLS[name][0](args))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

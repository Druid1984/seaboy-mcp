# SeaBoy Blender MCP

A thin MCP adapter over a **fat geometry library**. The point is not to beat a
frontier model at freehand mesh code — it can't be beaten that way. The point is
to stop asking a model to invent geometry at all: it calls `bayonet_head()` and
`bayonet_pair()`, and the numbers are checked by code.

Any client can drive it: Claude, Gemini (free tier), a local model, a script.

## Why this is more reliable than "just ask Claude"

| | Model writes bpy code | Model calls this library |
|---|---|---|
| Same part twice | Different mesh | Identical |
| Does it fit? | "Yes" | Measured clearance, slot depth, wall |
| Basalt as hull | Will happily do it | Refused (`HSG-BASALT`) |
| Free model usable | Poorly | Yes — it only picks a function |

## Layout

```
seaboy_mcp/
  seaboy_parts/
    dims.py        standing design rules - every number is a decision
    spec.py        Spec / Problem
    geo.py         helpers
    bayonet.py     head + socket + validate_bayonet_pair
    riser.py       riser segment + validate_riser
    housing.py     flooded/sealed housing + validate_housing
    bpy_build.py   the only file that imports bpy
  tools/server.py  MCP server, JSON-RPC over stdio, no dependencies
  tests/           pure-python tests, no Blender needed
```

## Test

```bash
python3 tests/test_parts.py
```

12 tests, no Blender, no network. Run them before you trust a part.

## Wire it into a client

The server is `python3 tools/server.py`, stdio, no arguments.

**Claude Desktop / Claude Code** — `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "seaboy-blender": {
      "command": "python3",
      "args": ["/rool-drive/Seaboy MCP/seaboy_mcp/tools/server.py"]
    }
  }
}
```

**Gemini / any other client** — same command and args. Because the tools return
numbers rather than prose, a free Flash model can use them; it doesn't need
frontier reasoning to call `seaboy_housing(sealed=false, wall_mm=3)`.

## Tools

- `seaboy_standards` — the rules. Call first.
- `seaboy_bayonet_pair` — head + socket + validation ("one head seats, two cannot")
- `seaboy_riser` — riser segment, checks feed ratio
- `seaboy_housing` — flooded/sealed, checks wall, O-ring squeeze, material
- `seaboy_check_housing` — re-validate an existing spec

**Prototype engineer**

- `seaboy_scene_audit` — fused-model repair order, G1 geometry gate
- `seaboy_prototype_intake` — questions only the owner can answer + stated defaults
- `seaboy_prototype_package` — BOM, print schedule, build order, bench test plan, FMECA, gates

The behaviour rules for the engineer role are in `Prototype Engineer.md`.

**Bridge (Blender on the owner's PC)**

- `seaboy_bridge_status` — is Blender listening, and what's queued
- `seaboy_build` — queue a part and wait for it to appear in the scene
- `seaboy_bridge_result` — collect a build that took longer than the wait
- `seaboy_scene_ops` — move, straighten, scale-apply, hide or rename objects already in the scene;
  give it an audit and it plans the repair ops (dry run unless `apply=true`)
- `seaboy_export` — write STL or OBJ out of Blender to a path under the drive

`seaboy_bridge.py` is the Blender addon. `bridge/` is the queue. Setup in
`Install and Wire.md`.
Packages are filed in `/space/build_package/`; the bench unit is there now.

## The anti-double requirement

Three mechanisms, all validated in `validate_bayonet_pair`:

1. **Asymmetric lug spacing** — uniform spacing has rotational symmetry, so a
   second head nests. The validator rejects uniform spacing (`BAY-SYMMETRIC`).
2. **A single shouldered seat** — one lug-ring depth, no second position.
3. **A detent aperture** — one slot longer axially; the head must pass it then
   rotate. A second head cannot pass a seated first.

## The basalt rule, encoded

The 25 Nov finding is a validator, not a note in a document:

```
HSG-BASALT: printed basalt powder filament is not a load-bearing material -
restate the hull as PETG-CF and keep basalt for wound/laid fibre.
```

`laminated-basalt-fibre` passes. `basalt-Filamet` does not. That is the whole
reason to keep design rules in code.

## Physics: the second gate

`seaboy_mcp/seaboy_physics/` holds the numbers. Seven solvers, two property
tables, six gates. Nothing here is a guess: every constant has a source and
a stated range, and the functions raise rather than extrapolate.

Gates return the same `Problem` objects as the geometry validators, so a
build shows one list:

```
ERROR   BUOY-01   body sinks: it is 0.01 kg heavy
WARNING BUOY-02   only 0.39 kg spare - fouling and it will not surface
NOTE    PRESS-OK  hoop 7.6 MPa vs allowable 22.5 MPa
ERROR   BUCK-01   external pressure at 100 m is above 1/3 of the buckling bound
```

Full detail, and what each gate does not cover: **Physics.md**.

## What this deliberately does not do

Novel shapes nobody has parametrised. For those, use a good model — then
parametrise what it produced, add a validator, and it's covered next time.

## Requirements

Python 3.10+. No third-party packages — the server, the parts library and the
tests are pure standard library. Blender is only needed if you want to build
meshes with `bpy_build.py`.

## License

No license is granted at present: all rights reserved. The code is public so it
can be read and reviewed. If you want to use it, ask.

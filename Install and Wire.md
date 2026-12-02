# Install and Wire

Two pieces, one on each machine. No tunnel, no open ports, no router changes.

## A. This machine (already done)

`/rool-drive/Seaboy MCP/` holds the MCP server and the parts library.

```bash
cd "/rool-drive/Seaboy MCP/seaboy_mcp"
python3 tests/test_parts.py          # 21 tests, failures: 0
```

The queue the two sides talk through is `/rool-drive/Seaboy MCP/bridge/`:
`outbox/` (Rool to Blender), `inbox/` (Blender to Rool), `archive/` (consumed).

## B. Your PC

### 1. Copy the library over

Copy the folder `seaboy_mcp/` from the drive to somewhere permanent on the PC,
e.g. `C:\Seaboy\seaboy_mcp`. Plain Python, no pip installs.

### 2. Install the addon

`seaboy_bridge.py` is in `/rool-drive/Seaboy MCP/`.
Blender > Edit > Preferences > Add-ons > Install from Disk > pick the file.
Then open its preferences:

- **Transport** — leave WebDAV
- **WebDAV URL** — defaults to `https://htstrl.files.rool.cloud/Seaboy%20MCP/bridge`
- **User / Password** — machine settings > File Access, create a WebDAV credential
- **seaboy_parts path** — the folder from step 1, e.g. `C:\Seaboy\seaboy_mcp`
- **Poll seconds** — 5 is fine

### 3. Connect

3D Viewport > N-panel > **SeaBoy** tab > Connect.
It should say Connected, and the badge updates as it polls.

## C. Use it

In any MCP client wired to this machine's server, ask for a part. The chain is:

```
chat -> seaboy_build -> bridge/outbox/<id>.json
                              |  (addon polls over WebDAV)
                              v
                    Blender main thread: build(spec)
                              |
                              v
                     bridge/inbox/<id>.result.json -> object names, verts
```

Ask "is the bridge up?" and the server answers with a real check-in age rather
than a guess.

## D. If WebDAV is awkward

Set Transport = **Local folder** and point it at a synced folder instead
(Dropbox, OneDrive, a network share). Same queue, same code — only the store
changes.

## E. Checking the physics without Blender

The physics module needs no Blender and no Blender connection — run it any
time, from PowerShell:

```powershell
cd C:\Seaboy\seaboy_mcp
python tests\test_physics.py      # expect: failures: 0
```

Twenty-two checks against hand-calculated values: seawater density,
viscosity, pressure at depth, drag, friction factor, hoop stress, buckling,
and every gate. If any fail, the constant is wrong or the code is — do not
proceed to a print.

## F. What it cannot do yet

It builds the parts that are parametrised: housings, risers, bayonet heads and
sockets, and any raw spec produced by the package tools. It does not modify
existing objects in your scene, and it does not export or slice. Those are the
next two tools, and neither needs new plumbing — the queue is already there.

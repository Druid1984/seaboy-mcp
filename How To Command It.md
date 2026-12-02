# How to command it

Four doors. The first three need no model and cost nothing. The fourth is a
model, and it is optional.

---

## Door 1 - type it (no model, free, always works)

From PowerShell:

```powershell
cd C:\Seaboy\seaboy_mcp
python seaboy.py tools                     # list every command
python seaboy.py rules                     # the standing design rules
python seaboy.py riser --id_mm 40 --wall_mm 3 --length_mm 250
python seaboy.py housing --id_mm 120 --wall_mm 11 --sealed true
python seaboy.py gate --depth 100 --id_mm 120 --wall_mm 11 --sealed true
python seaboy.py phys                      # list the physics solvers
python seaboy.py phys pressure_at_depth --depth_m 40
python seaboy.py status                    # is Blender connected?
python seaboy.py build riser --id_mm 40 --wall_mm 3     # needs the bridge
```

`build` is the only one that needs Blender open and connected. Everything
else runs offline, in a second, and cannot invent a number.

---

## Door 2 - talk to the machine (this chat)

Ask in plain words: *"build me a 40 mm riser with a 4 mm wall"*. The machine
picks the tool, runs the gate, and queues the geometry. You get specs and
failures, not prose.

This is the door that costs credits, because a model is doing the reading.

---

## Door 3 - any MCP client on your PC

The server is a standard MCP server over stdio. Point a client at it:

```json
{
  "mcpServers": {
    "seaboy": {
      "command": "python",
      "args": ["C:\\Seaboy\\seaboy_mcp\\tools\\server.py"]
    }
  }
}
```

Claude Desktop: paste that into
`%APPDATA%\Claude\claude_desktop_config.json` and restart. Any other MCP
client takes the same shape. This works with whatever model the client uses.

---

## Door 4 - a local model, offline, free after install

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:7b
```

Then a small loop that hands the tool list to the model and runs whatever it
asks for. Nothing leaves your PC and there is no bill. Quality is below a
frontier model; the library and the gate carry the accuracy, so it mostly has
to pick a tool and pass numbers through.

---

## The order to try them

1. Door 1 until you know the commands by heart - a day.
2. Door 2 for anything fiddly, and to turn a fix into a new rule.
3. Door 4 when you want offline.

## The one rule

A model may choose a function and pass numbers. A model may never invent a
dimension. If a number is not in the library or typed by you, it does not go
into geometry.

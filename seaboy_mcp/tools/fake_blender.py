#!/usr/bin/env python3
"""A stand-in for Blender: consumes the queue exactly as the addon does.

Used to prove the transport without a viewport. If this works over the real
WebDAV folder, the only remaining variable is bpy itself.
"""
import json, os, sys, time

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ROOT = args[0] if args else "/rool-drive/Seaboy MCP/bridge"
ONCE = "--once" in sys.argv

def w(sub, name, obj):
    d = os.path.join(ROOT, sub); os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, name + ".tmp")
    json.dump(obj, open(tmp, "w"), indent=1); os.replace(tmp, os.path.join(d, name))

def ls(sub):
    d = os.path.join(ROOT, sub)
    return sorted(f for f in os.listdir(d) if f.endswith(".json")) if os.path.isdir(d) else []

os.makedirs(os.path.join(ROOT, "archive"), exist_ok=True)
while True:
    w("", "heartbeat.json", {"epoch": time.time(), "host": "fake-blender"})
    for f in ls("outbox"):
        job = json.load(open(os.path.join(ROOT, "outbox", f)))
        op = job.get("op", "build")
        if op == "ops":
            res = {"ok": True, "job": job["id"], "simulated": True,
                   "results": [{"op": o["op"], "target": o.get("target"), "ok": True}
                               for o in job.get("ops", [])]}
            w("inbox", f"{job['id']}.result.json", res)
            os.replace(os.path.join(ROOT, "outbox", f), os.path.join(ROOT, "archive", f))
            print("ops", job["id"], len(job.get("ops", [])))
            continue
        if op == "export":
            path = job["export"]["path"]
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            open(path, "wb").write(b"solid fake\nendsolid fake\n")
            res = {"ok": True, "job": job["id"], "simulated": True, "files": [path]}
            w("inbox", f"{job['id']}.result.json", res)
            os.replace(os.path.join(ROOT, "outbox", f), os.path.join(ROOT, "archive", f))
            print("export", job["id"], path)
            continue
        spec = job["spec"]
        prims = spec.get("primitives", [])
        res = {"ok": True, "job": job["id"], "simulated": True,
               "objects": [{"object": f"{job['name']}_{p.get('role','body')}",
                            "verts": 384, "location": [0.0, 0.0, 0.0]} for p in prims],
               "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        w("inbox", f"{job['id']}.result.json", res)
        os.replace(os.path.join(ROOT, "outbox", f), os.path.join(ROOT, "archive", f))
        print("built", job["id"], len(prims), "primitives")
    if ONCE:
        break
    time.sleep(1)

"""Transport between this machine and a Blender session on the owner's PC.

No tunnel, no open ports, no session that dies when the browser closes.

The drive is the wire. `/rool-drive` is already reachable from the desktop over
WebDAV, so a job queue there gives both directions with zero networking:

    Rool writes    bridge/outbox/<id>.json     spec + operation
    Blender reads  bridge/outbox/<id>.json     executes build() inside bpy
    Blender writes bridge/inbox/<id>.result.json   objects, verts, warnings
    Rool reads     bridge/inbox/<id>.result.json   and reports back

It is slower than a socket (a poll interval, not a round trip) and it survives
everything: sleep, reboot, a closed laptop, a lost wifi connection mid-build.
For design work that is the right trade.
"""

import json
import os
import time
import uuid

DEFAULT_ROOT = "/rool-drive/Seaboy MCP/bridge"


def _p(root, *parts):
    path = os.path.join(root, *parts)
    os.makedirs(path, exist_ok=True)
    return path


def submit(spec, root=DEFAULT_ROOT, name=None, op="build"):
    """Queue a job for the Blender side. Returns the job id."""
    job_id = uuid.uuid4().hex[:12]
    job = {
        "id": job_id,
        "op": op,
        "name": name or spec.get("params", {}).get("name", "part"),
        "submitted": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "spec": spec,
    }
    _p(root, "inbox")
    path = os.path.join(_p(root, "outbox"), f"{job_id}.json")
    _write_atomic(path, job)
    return job_id


def submit_job(op, payload, root=DEFAULT_ROOT, name=None):
    """Queue a non-build job (ops, export). payload is stored under the op name."""
    job_id = uuid.uuid4().hex[:12]
    job = {
        "id": job_id,
        "op": op,
        "name": name or op,
        "submitted": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    job.update(payload)
    _p(root, "inbox")
    path = os.path.join(_p(root, "outbox"), f"{job_id}.json")
    _write_atomic(path, job)
    return job_id


def _write_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


def result(job_id, root=DEFAULT_ROOT):
    """Return the result dict, or None if Blender hasn't answered yet."""
    path = os.path.join(root, "inbox", f"{job_id}.result.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def wait(job_id, root=DEFAULT_ROOT, timeout=45.0, interval=1.0):
    """Poll for a result. Returns (result_or_None, waited_seconds, state).

    state is one of: done, timeout, no_blender (nothing has ever been consumed)
    """
    start = time.time()
    while time.time() - start < timeout:
        r = result(job_id, root)
        if r is not None:
            return r, round(time.time() - start, 1), "done"
        time.sleep(interval)
    if consumed(job_id, root):
        return None, round(time.time() - start, 1), "timeout"
    return None, round(time.time() - start, 1), "no_blender"


def consumed(job_id, root=DEFAULT_ROOT):
    """True if a Blender session picked the job up (it moves it to archive/)."""
    return os.path.exists(os.path.join(root, "archive", f"{job_id}.json"))


def pending(root=DEFAULT_ROOT):
    d = _p(root, "outbox")
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json") and not f.endswith(".tmp"))


def status(root=DEFAULT_ROOT):
    """Bridge health, phrased for a person rather than a log."""
    out = pending(root)
    inbox = [f for f in os.listdir(_p(root, "inbox")) if f.endswith(".result.json")]
    beats = os.path.join(root, "heartbeat.json")
    beat = None
    age = None
    if os.path.exists(beats):
        with open(beats) as f:
            beat = json.load(f)
        try:
            age = round(time.time() - float(beat.get("epoch", 0)), 1)
        except (TypeError, ValueError):
            age = None
    if age is None:
        state = "unknown - Blender addon has never checked in"
    elif age < 30:
        state = "connected"
    elif age < 300:
        state = f"idle - last check-in {age:.0f}s ago"
    else:
        state = "not connected - Blender addon is not running"
    return {"state": state, "seconds_since_checkin": age,
            "queued": len(out), "queued_ids": out[:10], "results_waiting": len(inbox)}

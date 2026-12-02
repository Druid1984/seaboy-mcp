"""The prototype engineer.

Not a chatbot with a title. A deterministic pipeline that takes a brief and
returns the artefact a prototype engineer would actually hand over:

    intake  -> questions ONLY the owner can answer, plus the assumptions
               the engineer will make in their absence
    package -> BOM, build order, bench test plan, FMECA, print schedule, gates
    audit   -> repair order for a fused-model scene

The division of labour is the point (see /space/core/hardware-build-workflow):
the engineer makes dimensional and material decisions and states the reason.
The owner supplies what only he can supply: which option he wants, and what
he can see with his own eyes.

No LLM in this file. Every output is reproducible.
"""

from . import dims

# --- intake ---------------------------------------------------------------

# Questions worth asking. Each has an option list, because "what do you want?"
# is not a question anyone can answer.
QUESTIONS = {
    "purpose": {
        "ask": "What must this do that the rest of the machine cannot?",
        "options": ["sense", "pump", "contain", "locate/attach", "collect", "protect"],
    },
    "media": {
        "ask": "What is it touching all day?",
        "options": ["seawater", "freshwater/brackish", "air+splash", "sediment/seabed", "sample only"],
    },
    "depth": {
        "ask": "Working depth, not eventual depth?",
        "options": ["bench/tank (0 m)", "shallow <10 m", "shelf 10-50 m", "deep >50 m"],
    },
    "service": {
        "ask": "Does it open in the field, or is it sealed for life?",
        "options": ["opens every deployment", "opens seasonally", "sealed, discard on fail"],
    },
    "deadline": {
        "ask": "When must it be on the assembled machine?",
        "options": ["this bench unit", "next bench unit", "no date yet"],
    },
}


def intake(brief):
    """Return what to ask, and what will be assumed if the answer is 'you decide'."""
    text = (brief or "").lower()
    answered, ask = {}, []
    for k, q in QUESTIONS.items():
        hit = [o for o in q["options"] if o.split(" ")[0].lower() in text]
        if hit:
            answered[k] = hit[0]
        else:
            ask.append({"key": k, "question": q["ask"], "options": q["options"]})

    # The engineer's default position when nobody answers. Stated, not hidden.
    assumptions = {
        "purpose": "contain + protect, because every bench failure so far has been water ingress",
        "media": "seawater, because the bench unit must prove itself in the medium it will work in",
        "depth": "bench/tank only until the tank test passes twice",
        "service": "opens every deployment until the seal has a track record",
        "deadline": "this bench unit - one working machine, not a scatter of parts",
    }
    return {
        "answered": answered,
        "ask": ask,
        "defaults_i_will_use_if_you_say_you_decide": assumptions,
        "rule": "I decide dimensions and materials and give the reason. "
                "You decide which option, and verify what you can see on screen.",
    }


# --- package --------------------------------------------------------------

# Standard bench test sequence. Order is deliberate: cheap and decisive first,
# and every test fails in the tank rather than in the loch.
TEST_SEQUENCE = [
    ("dry fit", "all joints assembled, no sealant",
     "every fastener starts by hand; no force, no reaming", 10),
    ("dimensional", "measure against the drawing at 3 points per feature",
     "within +/-0.4 mm on printed features, +/-0.1 on machined", 15),
    ("air pressure", "0.3 bar into sealed volume, soapy water on every joint",
     "no bubble for 60 s", 20),
    ("overnight tank", "assembled unit submerged, lid interior lined with dry tissue",
     "tissue bone dry and no fogging on lid interior at 12 h", 720),
    ("operational soak", "powered, pumping/sensing, submerged",
     "output within 10% of dry-bench value for 2 h", 120),
    ("depth proxy", "pressure vessel to 2x working depth in a test rig",
     "no deformation, seal intact on strip-down", 60),
]


def package(brief, components=None, sealed=True, depth_m=0.0, material="PETG-CF",
            filament_g_available=None):
    """Compose a build package. components: list of dicts with name/qty/role/mass_g."""
    Q = intake(brief)
    components = components or []
    problems = []

    if material.lower().startswith("basalt"):
        problems.append({"severity": "error", "code": "PKG-BASALT",
                         "message": "printed basalt powder filament is not load-bearing; "
                                    "hull is PETG-CF, basalt only as wound/laid fibre"})

    bom = []
    for c in components:
        bom.append({
            "part": c.get("name", "unnamed"),
            "qty": int(c.get("qty", 1)),
            "role": c.get("role", "structure"),
            "material": c.get("material", material),
            "print_g": c.get("mass_g"),
            "source": c.get("source", "print in-house"),
        })

    # Print schedule: longest print first, because that is the schedule risk.
    prints = [b for b in bom if b["source"] == "print in-house" and b["print_g"]]
    prints.sort(key=lambda b: -b["print_g"] * b["qty"])
    total_g = sum(b["print_g"] * b["qty"] for b in prints)

    if filament_g_available is not None and total_g > filament_g_available:
        problems.append({"severity": "error", "code": "PKG-FILAMENT",
                         "message": f"needs {total_g:.0f} g, {filament_g_available:.0f} g on hand",
                         "measured": total_g, "limit": filament_g_available, "unit": "g"})

    # Build order: seal-critical path first, cosmetics last. Never the reverse.
    order = [
        "1. Hull halves + gasket channel (print, then dry-fit - the seal governs everything)",
        "2. Bulkhead / internal mount (must not preload the hull when bolted)",
        "3. Cable glands + boot pass-throughs (seal every wire before it enters)",
        "4. Electronics tray populated and powered on the bench, dry",
        "5. Assembled dry unit through air pressure test",
        "6. Overnight tank test - the gate. Nothing else proceeds until it passes",
        "7. Wet electronics, then operational soak",
        "8. Fit to the machine; re-run soak in situ",
    ]

    # FMECA: the failures this design actually has, not a generic list.
    fmeca = [
        {"failure": "gasket not compressed", "effect": "flood at depth",
         "detect": "tissue test at 12 h", "severity": "high",
         "control": "channel depth set to 25% squeeze; lid standoffs prevent over-clamp"},
        {"failure": "cable gland leaks under flex", "effect": "flood at gland",
         "detect": "soapy water at 0.3 bar while flexing the cable", "severity": "high",
         "control": "gland seals, boot flexes - seal never fatigues"},
        {"failure": "PETG creep under bolt preload", "effect": "gasket relaxes over weeks",
         "detect": "re-torque witness marks drift", "severity": "medium",
         "control": "wide washers, 6+ fasteners, re-check before each deployment"},
        {"failure": "print porosity on a wall", "effect": "slow ingress, no single leak",
         "detect": "weight gain after soak", "severity": "medium",
         "control": "4+ perimeters, 40%+ infill on wetted walls, post-soak weighing"},
        {"failure": "fused-model origin error", "effect": "part misaligned in assembly",
         "detect": "scene audit before slicing", "severity": "medium",
         "control": "run seaboy_scene_audit; fix off-axis and unapplied scale first"},
    ]

    gates = [
        {"gate": "G1 geometry frozen", "passes_when": "scene audit clean, no errors"},
        {"gate": "G2 prints in tolerance", "passes_when": "dimensional test within spec"},
        {"gate": "G3 watertight", "passes_when": "air pressure + overnight tank both pass"},
        {"gate": "G4 works wet", "passes_when": "operational soak within 10% of dry"},
        {"gate": "G5 on the machine", "passes_when": "in-situ soak, assembled unit shown working"},
    ]

    return {
        "brief": brief,
        "intake": Q,
        "problems": problems,
        "bom": bom,
        "print_schedule": [{"part": b["part"], "qty": b["qty"], "g_each": b["print_g"]}
                           for b in prints],
        "filament_total_g": total_g,
        "build_order": order,
        "test_plan": [{"step": s, "method": m, "failure_criterion": f, "minutes": mins}
                      for s, m, f, mins in TEST_SEQUENCE],
        "fmeca": fmeca,
        "gates": gates,
        "decision_log": [
            {"decision": "sealed" if sealed else "flooded",
             "reason": ("seal is proven by test, not by hope; openable service costs one gasket"
                        if sealed else "no seal to fail; electronics pressure-tolerant and potted")},
            {"decision": f"material {material}",
             "reason": "PETG family prints reliably, machines and glues; CF grade for stiffness "
                       "where a wall would otherwise deflect"},
            {"decision": "tank test before anything else",
             "reason": "fail in the tank, not in the loch"},
        ],
    }


# --- audit ----------------------------------------------------------------

def audit(scene):
    """Repair order for a fused-model scene.

    scene: {"objects": [{"name","verts","off_axis_mm","rotation_deg",
                          "scale_applied","orphan","material","non_manifold"}]}
    """
    objs = scene.get("objects", [])
    findings, order = [], []

    dup = {}
    for o in objs:
        stem = o["name"].split(".")[0].strip().lower()
        dup.setdefault(stem, []).append(o["name"])
    for stem, names in dup.items():
        if len(names) > 1:
            findings.append({"severity": "warn", "code": "AUD-DUP", "objects": names,
                             "message": f"{len(names)} copies of '{stem}' - fuse or delete, don't leave both"})

    for o in objs:
        if o.get("orphan"):
            findings.append({"severity": "warn", "code": "AUD-ORPHAN", "object": o["name"],
                             "message": "mesh linked to nothing - either it is the part you need "
                                        "and it has no parent, or it is leftover. Decide, don't keep."})
        if abs(o.get("off_axis_mm", 0)) > 0.5:
            findings.append({"severity": "error", "code": "AUD-OFFAXIS", "object": o["name"],
                             "measured": o["off_axis_mm"], "limit": 0.5, "unit": "mm",
                             "message": "off the axis after a rescale - a 3D print of this is scrap"})
        if abs(o.get("rotation_deg", 0)) > 0.2:
            findings.append({"severity": "error", "code": "AUD-ROT", "object": o["name"],
                             "measured": o["rotation_deg"], "limit": 0.2, "unit": "deg",
                             "message": "sitting off vertical"})
        if not o.get("scale_applied", True):
            findings.append({"severity": "warn", "code": "AUD-SCALE", "object": o["name"],
                             "message": "unapplied scale - what is on screen is not the mesh; "
                                        "apply before measuring or slicing"})
        if o.get("non_manifold"):
            findings.append({"severity": "error", "code": "AUD-NONMANIFOLD", "object": o["name"],
                             "message": "non-manifold - slicer will guess. Fix before printing"})

    order = [
        "1. Apply all scales (Ctrl+A > Scale). Nothing can be measured before this.",
        "2. Delete orphan data blocks (Outliner > Orphan Data > Purge).",
        "3. Merge duplicate copies of the same part; keep the one with the better mesh.",
        "4. Re-origin: set each part's origin to geometry, then snap to world axis.",
        "5. Check Z readings in the N-panel against the drawing; anything over 0.5 mm is rebuilt, not nudged.",
        "6. Recalculate normals outside, then check non-manifold with the MeshLint add-on.",
        "7. Freeze the scene, then run seaboy_scene_audit again. G1 passes on a clean audit.",
    ]
    ok = not [f for f in findings if f["severity"] == "error"]
    return {"findings": findings, "repair_order": order,
            "gate_g1_geometry_frozen": ok,
            "owner_can_verify": ["N-panel Z readings", "Outliner orphan purge count",
                                 "wireframe view before slicing"]}

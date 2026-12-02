# Physics

The numbers behind the parts, in one place, with sources.

`seaboy_mcp/seaboy_physics/`. Pure Python, no dependencies, no Blender. It
imports anywhere, tests in a second, and gives the same answer every time.

The point is not that it is clever. The point is that it is a **gate**. A model
can discuss whether a wall is thick enough, fluently, and sometimes wrongly.
A gate cannot. Nothing goes to the printer with a negative buoyancy margin,
ever, and when it refuses it shows the number.

## What is in it

### Two property tables

**Seawater** — density, viscosity, dissolved oxygen. Density from EOS-80
first-order terms, valid 0 to 40 C and 0 to 42 psu; viscosity from the
Sharqawy correlation; oxygen from Benson and Krause. At 10 C and 35 psu:
1026.9 kg/m3, 1.40 mPa.s, 9.0 mg/L.

Every function **raises** outside its valid range rather than extrapolating.
A plausible number outside its range is worse than an exception, because an
exception stops the build and a plausible number does not.

**Materials** — PETG, PETG-CF, PA-CF, 6061-T6, 316L, laminated basalt fibre,
and one entry that exists only so it can be refused: `basalt-filament-printed`,
strength zero, `structural: false`. The 25 November finding, as data.

Strengths are design values, not datasheet headlines. Printed parts are
weaker than the filament they came from, and the weak direction is across the
layer lines. Where a printed value is given it has already been reduced.

### Seven solvers

| Solver | Model | What it does not cover |
|---|---|---|
| `pressure_at_depth` | rho g h | waves, dynamic surge, depth-averaged compressibility |
| `buoyancy_budget` | Archimedes, in mass terms | fouling, trapped air, water in the bore |
| `drag` | 0.5 rho Cd A v^2 | added mass, vortex-induced vibration, pitching |
| `hoop_stress` | p d / 2t, thin wall | t/d above 0.1 — it raises instead |
| `pressure_capacity` | inverse of hoop | the same, plus creep over years |
| `external_pressure_buckling` | 2E/(1-nu^2) (t/D)^3 | ovality, layer seams, short tubes |
| `pipe_loss` | Darcy-Weisbach, Swamee-Jain | two-phase flow, air slugs, settling |

`terminal_velocity` is deliberately **absent**. A settling speed is only
meaningful with the real displacement volume and a drag coefficient measured
at the working velocity. A formula there would produce a confident wrong
number, and it would get used. Absence is the safety feature.

### Six gates

`check_buoyancy`, `check_drag`, `check_pressure_wall`, `check_buckling`,
`check_pipe`, and `gate()` which runs whichever of them the supplied numbers
allow.

Each returns the same `Problem` objects as the geometry validators, so a build
reports one list:

```
ERROR   BUOY-01   body sinks: it is 0.01 kg heavy
WARNING BUOY-02   only 0.39 kg spare - fouling and it will not surface
NOTE    PRESS-OK  hoop 7.6 MPa vs allowable 22.5 MPa
ERROR   BUCK-01   external pressure at 100 m is above 1/3 of the buckling bound
```

## The one that matters

`BUCK-01`. Run it on the current sealed housing — 120 mm bore, 136 mm OD,
8 mm wall, PETG-CF — and it fails at 100 m:

```
external pressure at 100 m is above 1/3 of the buckling bound
(measured 10.07 bar, limit 4.85 bar)
```

The arithmetic is not subtle. For a long cylinder under external pressure,
`p_cr = 2E/(1-nu^2) (t/D)^3` gives 14.5 bar for that geometry, and printed
cylinders buckle at 30 to 60 percent of the ideal figure because of ovality
and layer seams. At a safety factor of three the allowable is 4.85 bar. The
Rated depth fails.

Three ways to respond, and only one of them is right:

1. **Ignore it** because the housing is flooded and water is inside anyway.
   Correct for the flooded case, and the gate says so: `PRESS-FLOODED`, note,
   not an error. But then do not describe the same part as a sealed housing.
2. **Thicken** to 11 mm and re-run. That is the number the gate needs at this
   diameter: 10 mm still fails at 100 m and passes at 40 m. Go to 12 mm and a
   different guard fires — t/d reaches 0.1, where thin-wall theory is optimistic,
   so the library refuses to compute rather than guess. That is a real gap in the
   library and it is honest about it: beyond 11 mm on this bore you need a Lame
   solution, which is the next function to add, not a constant to fudge.
3. **Change the design case.** 100 m sealed in PETG-CF is a hard ask at this
   diameter. A smaller bore, a shorter body, or an aluminium tube solves it.

What is not available is the option of not knowing. That is the whole return
on putting it in code.

## How the numbers are kept honest

Twenty-two tests, each a hand-checkable value with a source. Seawater density
against the EOS-80 table. Viscosity at three temperatures. Hoop stress against
arithmetic done on paper. Buckling scaling with the cube of the wall. Drag
scaling with the square of velocity. Every gate against a case it must reject
and one it must pass.

If a test fails, either the constant is wrong or the code is. Neither is
fixed by adjusting the test.

## Where it is weak

Being straight about this is worth more than another solver.

**Property tables are the weakest link.** A density error of 2 kg/m3 is a real
mass error on a 200 kg pod, and density depends on temperature and salinity in
ways that vary by site. If a bench measurement disagrees with the table, the
bench wins and the table gets corrected with a comment saying why.

**Every correlation has a range.** A drag coefficient for a smooth cylinder is
wrong for a fouled one, and the code cannot know that unless somebody writes
it down. That is what the bench tests are for: they do not only prove the
product, they calibrate the library.

**Nothing here reasons.** These are solved equations. They will not tell you
that a design is wrong in a way nobody anticipated. That is still the model's
job, and it is still fallible.

**Units.** The most common way engineering code kills a project quietly. Every
public function takes and returns SI; millimetres are converted at the
boundary, visibly, in `units.py`.

## How to add to it

Same mechanism as the rules. Something fails, you work out why, and it becomes
a function with a name, a source, a range, and a test. Then it can never be
forgotten in a session reset.

That is how the library gets better than any model: not by being cleverer, but
by never being surprised twice.

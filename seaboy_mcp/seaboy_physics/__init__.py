"""SeaBoy physics: the numbers behind the parts.

Pure Python, SI at the boundary, no bpy, no dependencies. Import it, test it,
and let the gates refuse bad builds.

What it is for: turning "I think a 6 mm wall is enough at 40 m" into a
number with a safety factor attached, so that judgement lives in the library
rather than in whoever happens to be in the workshop that day.

What it is not: a substitute for a bench test. Every correlation here has a
range, and the ones that matter are written in the docstrings.
"""

from . import materials, seawater, solvers, checks
from .units import G, ATM_PA, BAR, MM, mm_to_m, m_to_mm, bar_to_pa, pa_to_bar

__all__ = [
    "materials", "seawater", "solvers", "checks",
    "G", "ATM_PA", "BAR", "MM",
    "mm_to_m", "m_to_mm", "bar_to_pa", "pa_to_bar",
]

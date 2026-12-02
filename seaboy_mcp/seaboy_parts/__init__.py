"""SeaBoy parametric parts library.

Pure-Python. No bpy required to import, validate or test.
A separate adapter (seaboy_parts.bpy_build) turns a spec into a Blender object.

Design rule: every generator returns a plain dict (a "spec"), and every
generator has a matching validate_* function that returns a list of
Problem objects. Geometry is decided in numbers, not in prose.
"""

from .spec import Problem, Spec
from . import dims
from .bayonet import bayonet_head, bayonet_socket, validate_bayonet_pair
from .riser import riser_segment, validate_riser
from .housing import pressure_housing, validate_housing

__all__ = [
    "Problem", "Spec", "dims",
    "bayonet_head", "bayonet_socket", "validate_bayonet_pair",
    "riser_segment", "validate_riser",
    "pressure_housing", "validate_housing",
]

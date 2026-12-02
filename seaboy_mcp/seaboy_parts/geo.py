"""Small geometry helpers. Pure python, no bpy."""

import math


def circle_points(r: float, n: int = 64, phase: float = 0.0) -> list[tuple[float, float]]:
    return [
        (r * math.cos(phase + 2 * math.pi * i / n), r * math.sin(phase + 2 * math.pi * i / n))
        for i in range(n)
    ]


def arc_points(r: float, a0_deg: float, a1_deg: float, n: int = 24) -> list[tuple[float, float]]:
    a0 = math.radians(a0_deg)
    a1 = math.radians(a1_deg)
    return [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def annular_area(ro: float, ri: float) -> float:
    return math.pi * (ro ** 2 - ri ** 2)


def polar(r: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a))

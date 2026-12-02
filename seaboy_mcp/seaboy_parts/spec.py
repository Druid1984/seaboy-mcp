"""Spec and Problem: the two types everything else speaks in."""

from dataclasses import dataclass, field
from typing import Any, Literal

Severity = Literal["error", "warning", "note"]


@dataclass(frozen=True)
class Problem:
    """One finding from a validator. `error` means it will not work."""

    severity: Severity
    code: str
    message: str
    measured: Any = None
    limit: Any = None
    unit: str = ""

    def __str__(self) -> str:
        head = f"[{self.severity.upper():7}] {self.code}: {self.message}"
        if self.measured is not None and self.limit is not None:
            head += f" (measured {self.measured}{self.unit}, limit {self.limit}{self.unit})"
        return head

    @property
    def blocking(self) -> bool:
        return self.severity == "error"


@dataclass
class Spec:
    """A parametric part description.

    `kind` names the generator that produced it, `params` are the inputs,
    `derived` is what the generator computed, `primitives` is the build list
    for the Blender adapter.
    """

    kind: str
    params: dict[str, Any] = field(default_factory=dict)
    derived: dict[str, Any] = field(default_factory=dict)
    primitives: list[dict[str, Any]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    def add(self, op: str, **kwargs: Any) -> None:
        self.primitives.append({"op": op, **kwargs})

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "params": self.params,
            "derived": self.derived,
            "primitives": self.primitives,
            "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Spec":
        return cls(
            kind=d["kind"],
            params=d.get("params", {}),
            derived=d.get("derived", {}),
            primitives=d.get("primitives", []),
            meta=d.get("meta", {}),
        )


def errors(problems: list[Problem]) -> list[Problem]:
    return [p for p in problems if p.blocking]

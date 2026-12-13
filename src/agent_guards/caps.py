"""Guard 2: loop caps that park a run instead of aborting it.

An agent loop needs limits on steps, tokens and money. When one is reached, throwing away the
run wastes everything it did and hides why it stopped. Parking keeps the state, names the cap
that was met, and lets a person raise the limit or stop for good.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Generic, TypeVar

S = TypeVar("S")


@dataclass(frozen=True)
class Caps:
    steps: int | None = None
    tokens: int | None = None
    cost: float | None = None


@dataclass(frozen=True)
class Usage:
    steps: int = 0
    tokens: int = 0
    cost: float = 0.0

    def add(self, *, tokens: int = 0, cost: float = 0.0) -> "Usage":
        return replace(self, steps=self.steps + 1, tokens=self.tokens + tokens, cost=self.cost + cost)

    def met(self, caps: Caps) -> list[str]:
        """The caps this usage has reached, by name."""
        hit = []
        if caps.steps is not None and self.steps >= caps.steps:
            hit.append(f"steps {self.steps}/{caps.steps}")
        if caps.tokens is not None and self.tokens >= caps.tokens:
            hit.append(f"tokens {self.tokens}/{caps.tokens}")
        if caps.cost is not None and self.cost >= caps.cost:
            hit.append(f"cost {self.cost:.2f}/{caps.cost:.2f}")
        return hit


@dataclass(frozen=True)
class Completed(Generic[S]):
    state: S
    usage: Usage


@dataclass(frozen=True)
class Parked(Generic[S]):
    """Stopped at a cap with its state intact. Resume with higher caps, or close it."""

    state: S
    usage: Usage
    reasons: tuple[str, ...]


def step(state: S, usage: Usage, caps: Caps, *, done: bool) -> Completed[S] | Parked[S] | None:
    """Call once after each loop iteration. Returns None to keep going, Completed when done,
    and Parked when a cap is met before the work is done. Admission is checked before the next
    call, so the cap is never overshot by more than the step that crossed it."""
    if done:
        return Completed(state, usage)
    if reasons := usage.met(caps):
        return Parked(state, usage, tuple(reasons))
    return None

"""Guard 4: a rule is marked enforced only when code enforces it.

Agent setups collect rules: "never push to main", "run tests before committing". Most live in
prose that a model may or may not follow. A rule book that reports every rule as active lies.
Here a rule counts as enforced only if an enforcer is registered for it; everything else is
reported as advisory, so the gap between policy and practice stays visible.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

Enforcer = Callable[[dict[str, Any]], str | None]  # returns a refusal, or None to allow


@dataclass(frozen=True)
class Rule:
    id: str
    text: str
    claims_enforced: bool = False


@dataclass
class RuleBook:
    rules: dict[str, Rule] = field(default_factory=dict)
    enforcers: dict[str, Enforcer] = field(default_factory=dict)

    def add(self, rule: Rule, enforcer: Enforcer | None = None) -> None:
        self.rules[rule.id] = rule
        if enforcer is not None:
            self.enforcers[rule.id] = enforcer

    def status(self) -> dict[str, str]:
        """'enforced' only where code enforces the rule; otherwise 'advisory'."""
        return {rid: "enforced" if rid in self.enforcers else "advisory" for rid in self.rules}

    def overclaims(self) -> list[str]:
        """Rules whose own text or config says enforced, with no code behind them."""
        return sorted(r.id for r in self.rules.values() if r.claims_enforced and r.id not in self.enforcers)

    def check(self, action: dict[str, Any]) -> list[str]:
        """Run every enforcer against a proposed action; return the refusals."""
        return [f"{rid}: {why}" for rid, fn in self.enforcers.items() if (why := fn(action))]

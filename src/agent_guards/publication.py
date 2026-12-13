"""Guard 1: refuse to publish unless the green evidence is for the exact tree being shipped.

A passing check proves something only about the tree it ran on. Each verifier records the tree
it started and ended on, measured by the harness. Publishing a commit is allowed only when every
verifier started and ended on that commit's tree, the worktree still holds it, and every parent
the work was built on is still where it was when the work started. A model's own claim that
"tests pass" is never an input.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class Evidence:
    """The trees a verifier started and ended on, as the harness measured them."""

    tree_before: str
    tree_after: str


@dataclass(frozen=True)
class Check:
    """A test or build run."""

    passed: bool
    exit_code: int
    timed_out: bool
    evidence: Evidence


@dataclass(frozen=True)
class CriterionResult:
    criterion: str
    result: Literal["pass", "fail", "not_run"]


@dataclass(frozen=True)
class Review:
    """A reviewer's verdict against the task's own acceptance criteria."""

    verdict: Literal["pass", "fail"]
    criteria: tuple[CriterionResult, ...]
    evidence: Evidence


@dataclass(frozen=True)
class Frozen:
    """What was fixed when the work started, never read from a model's output: the task's
    criterion ids and the heads of the parents it was built on."""

    criteria: tuple[str, ...]
    parents: Mapping[str, str] = field(default_factory=dict)


def findings(
    frozen: Frozen,
    check: Check,
    review: Review,
    *,
    commit_tree: str,
    worktree_tree: str | None,
    observed_parents: Mapping[str, str],
) -> list[str]:
    """Every reason not to publish `commit_tree`, one sentence each. Empty means publish."""
    found: list[str] = []
    if not (check.passed and check.exit_code == 0 and not check.timed_out):
        found.append(f"the check did not pass: exit {check.exit_code}, timed out {check.timed_out}")
    if review.verdict != "pass":
        found.append(f"the review's verdict is {review.verdict}")

    ids = [c.criterion for c in review.criteria]
    if not frozen.criteria:
        found.append("the task has no criterion to verify")
    if twice := sorted({i for i in ids if ids.count(i) > 1}):
        found.append(f"criteria reported twice: {twice}")
    if missing := sorted(set(frozen.criteria) - set(ids)):
        found.append(f"criteria not reported: {missing}")
    if unknown := sorted(set(ids) - set(frozen.criteria)):
        found.append(f"criteria the task does not have: {unknown}")
    found += [f"criterion {c.criterion} is {c.result}" for c in review.criteria if c.result != "pass"]

    for name, ev in (("check", check.evidence), ("review", review.evidence)):
        if ev.tree_before != ev.tree_after:
            found.append(f"the {name} changed the tree it verified, so it certifies none")
        elif ev.tree_after != commit_tree:
            found.append(f"the {name} verified {ev.tree_after}, not the commit's {commit_tree}")
    if worktree_tree != commit_tree:
        found.append(f"the worktree's tree is {worktree_tree or 'unmeasurable'}, not the commit's")
    for parent, head in frozen.parents.items():
        if (seen := observed_parents.get(parent)) != head:
            found.append(f"parent {parent} was bound at {head}, observed at {seen}")
    return found

"""Guard 3: a write is allowed only if the instructions that govern its target were in the
context of the very model call that asked for the write.

Repositories carry instructions for agents in CLAUDE.md and AGENTS.md files, at the root and in
subdirectories. Rules apply from the root down to the target's directory, outer first; a sibling
directory's rules never apply. Within one directory CLAUDE.md comes before AGENTS.md, and a
CLAUDE.md whose whole content is "@AGENTS.md" is an alias. Having read a file earlier, or in
another call, does not count: what matters is the context of the call that issued the write.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

NAMES = ("CLAUDE.md", "AGENTS.md")
ALIAS = "@AGENTS.md"


@dataclass(frozen=True)
class Source:
    path: str  # repository-relative POSIX path
    directory: str  # "" for the root
    sha256: str
    alias_of: str | None = None


@dataclass(frozen=True)
class InstructionView:
    sources: tuple[Source, ...]
    findings: tuple[str, ...] = ()
    texts: dict[str, str] = field(default_factory=dict, compare=False)

    def applicable(self, target: str) -> list[Source]:
        """Root through the target's directory, outer first, never a sibling's."""
        parts = PurePosixPath(target.strip("/")).parts[:-1]
        chain = {"/".join(parts[:i]) for i in range(len(parts) + 1)}
        return [s for s in self.sources if s.directory in chain]

    def required(self, target: str) -> list[str]:
        """The source ids (path@sha) a call must have consumed before writing `target`."""
        return [f"{s.path}@{s.sha256}" for s in self.applicable(target)]

    def context(self, target: str) -> str:
        """The instructions to put in front of the model for work on `target`."""
        lines = []
        for s in self.applicable(target):
            if s.alias_of is None:
                lines += [f"### {s.path}", self.texts.get(s.path, "")]
        return "\n".join(lines)


class InstructionScopeUnseen(PermissionError):
    def __init__(self, target: str, missing: list[str]) -> None:
        self.target, self.missing = target, missing
        super().__init__(f"{target} is governed by instructions not in this call's context: {missing}")


def _order(path: str) -> tuple[int, str, int]:
    p = PurePosixPath(path)
    return (len(p.parts), str(p.parent), NAMES.index(p.name))


def derive(root: str | os.PathLike[str]) -> InstructionView:
    """Read every CLAUDE.md and AGENTS.md under `root`, skipping .git and refusing symlinks
    that leave the repository or files that are not valid UTF-8 (they become findings)."""
    root = Path(root).resolve()
    sources, texts, found = [], {}, []
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in NAMES:
            if name not in files:
                continue
            path = Path(directory) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() and not path.resolve().is_relative_to(root):
                found.append(f"symlink_escape at {rel}")
                continue
            data = path.read_bytes()
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                found.append(f"invalid_utf8 at {rel}")
                continue
            folder = PurePosixPath(rel).parent.as_posix()
            folder = "" if folder == "." else folder
            alias = "AGENTS.md" if name == "CLAUDE.md" and text.strip() == ALIAS else None
            sources.append(Source(rel, folder, hashlib.sha256(data).hexdigest(), alias))
            texts[rel] = text
    sources.sort(key=lambda s: _order(s.path))
    return InstructionView(tuple(sources), tuple(found), texts)


def authorize_mutation(view: InstructionView, target: str, consumed: set[str]) -> None:
    """Raise unless every governing source was consumed by the call that issued this write.
    A blocking finding (an instruction file that could not be loaded) refuses every write."""
    if view.findings:
        raise InstructionScopeUnseen(target, list(view.findings))
    if missing := [r for r in view.required(target) if r not in consumed]:
        raise InstructionScopeUnseen(target, missing)

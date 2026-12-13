# agent-guards

Four small guards for coding agents, kept from a project that otherwise failed.

For 24 days I let six agent roles build a software-delivery tool called Kanvas. It produced 2,566 green tests and no working product. The write-up is [I computed everything except the answer](https://lazyeval.ai/writing/kanvas-post-mortem/). Almost all of it was process. These four pieces were the exception: nothing I compared Kanvas with had them, and each one acts on what the harness observed, never on what a model says happened.

This is a clean rewrite of those four ideas with no dependencies, not the original code.

| Guard | Module | What it stops |
|---|---|---|
| Evidence fence | `publication.py` | Opening a pull request on tests that ran against a different tree |
| Caps that park | `caps.py` | Throwing away a run because it hit a step, token or cost limit |
| Instructions in context | `instructions.py` | Writing a file whose `CLAUDE.md`/`AGENTS.md` rules the issuing call never saw |
| Enforced means code | `enforcement.py` | Reporting a rule as active when nothing enforces it |

## Use

```bash
pip install -e ".[test]"
pytest
```

```python
from agent_guards.publication import Check, CriterionResult, Evidence, Frozen, Review, findings

reasons = findings(
    Frozen(criteria=("c1",), parents={"main": base_head}),
    check, review,
    commit_tree=commit_tree, worktree_tree=worktree_tree,
    observed_parents={"main": current_main_head},
)
if reasons:
    raise SystemExit("not publishing: " + "; ".join(reasons))
```

Each module's docstring explains the rule it enforces and why.

## Licence

MIT

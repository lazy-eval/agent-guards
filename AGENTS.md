# Agent instructions

This file is a routing table, not a knowledge base.

| Read | When |
|---|---|
| `README.md` | First: what the four guards are and what each one stops. |
| The module's docstring | Before changing a guard: it states the rule the guard enforces and why. |
| `tests/test_<module>.py` | Before changing behaviour: the tests are the rule written as cases. |

## Commands

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test]"
pytest -q          # 15 tests, under a second
```

## Rules for changes

- Python 3.11 or later, standard library only. Do not add a runtime dependency.
- A guard acts on what the harness observed, never on what a model says happened. Keep it that way.
- Change a guard's rule only together with its docstring and its tests, in the same change.
- Run `pytest -q` before opening a pull request and paste the last line of its output.

from agent_guards.enforcement import Rule, RuleBook


def no_main(action):
    return "pushes to main are refused" if action.get("branch") == "main" else None


def test_only_code_backed_rules_report_enforced():
    book = RuleBook()
    book.add(Rule("no-main", "never push to main", claims_enforced=True), no_main)
    book.add(Rule("tests-first", "run tests before committing", claims_enforced=True))
    assert book.status() == {"no-main": "enforced", "tests-first": "advisory"}
    assert book.overclaims() == ["tests-first"]


def test_check_runs_enforcers():
    book = RuleBook()
    book.add(Rule("no-main", "never push to main"), no_main)
    assert book.check({"branch": "main"}) == ["no-main: pushes to main are refused"]
    assert book.check({"branch": "feature"}) == []

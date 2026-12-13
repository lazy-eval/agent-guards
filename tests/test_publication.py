from agent_guards.publication import Check, CriterionResult, Evidence, Frozen, Review, findings

T = "tree-a"
FROZEN = Frozen(criteria=("c1", "c2"), parents={"base": "h1"})


def ok_check(before=T, after=T):
    return Check(passed=True, exit_code=0, timed_out=False, evidence=Evidence(before, after))


def ok_review(tree=T, criteria=("c1", "c2")):
    return Review("pass", tuple(CriterionResult(c, "pass") for c in criteria), Evidence(tree, tree))


def run(check=None, review=None, commit=T, worktree=T, parents=None):
    return findings(FROZEN, check or ok_check(), review or ok_review(), commit_tree=commit,
                    worktree_tree=worktree, observed_parents=parents or {"base": "h1"})


def test_all_green_on_the_shipped_tree_publishes():
    assert run() == []


def test_green_on_another_tree_refuses():
    assert any("not the commit's" in f for f in run(commit="tree-b"))


def test_a_check_that_changed_the_tree_certifies_nothing():
    assert any("changed the tree" in f for f in run(check=ok_check(after="tree-b")))


def test_missing_and_unknown_criteria_refuse():
    out = run(review=ok_review(criteria=("c1", "c9")))
    assert any("not reported" in f for f in out) and any("does not have" in f for f in out)


def test_a_moved_parent_refuses():
    assert any("parent base" in f for f in run(parents={"base": "h2"}))


def test_a_dirty_worktree_refuses():
    assert any("worktree" in f for f in run(worktree=None))

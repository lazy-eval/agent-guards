import pytest

from agent_guards.instructions import InstructionScopeUnseen, authorize_mutation, derive


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "AGENTS.md").write_text("root rules")
    (tmp_path / "CLAUDE.md").write_text("@AGENTS.md")
    (tmp_path / "api").mkdir()
    (tmp_path / "api" / "AGENTS.md").write_text("api rules")
    (tmp_path / "ui").mkdir()
    (tmp_path / "ui" / "AGENTS.md").write_text("ui rules")
    return tmp_path


def test_rules_apply_root_to_target_and_never_from_a_sibling(repo):
    view = derive(repo)
    paths = [s.path for s in view.applicable("api/routes.py")]
    assert paths == ["CLAUDE.md", "AGENTS.md", "api/AGENTS.md"]
    assert "ui rules" not in view.context("api/routes.py")


def test_alias_is_not_injected_twice(repo):
    assert derive(repo).context("x.py").count("root rules") == 1


def test_write_refused_until_this_call_consumed_the_rules(repo):
    view = derive(repo)
    with pytest.raises(InstructionScopeUnseen):
        authorize_mutation(view, "api/routes.py", consumed=set(view.required("x.py")))
    authorize_mutation(view, "api/routes.py", consumed=set(view.required("api/routes.py")))


def test_an_unreadable_instruction_file_blocks_writes(repo):
    (repo / "api" / "CLAUDE.md").write_bytes(b"\xff\xfe")
    view = derive(repo)
    with pytest.raises(InstructionScopeUnseen):
        authorize_mutation(view, "api/routes.py", consumed=set(view.required("api/routes.py")))

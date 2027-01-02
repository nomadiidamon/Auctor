import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def tasks(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import tasks

    return tasks


@pytest.fixture
def repo(tasks, tmp_path, monkeypatch):
    """An empty Git repository that the hook commands treat as the project."""
    # Git exports these while running hooks; they would redirect commands to the real repository.
    for variable in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(variable, raising=False)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    monkeypatch.setattr(tasks, "ROOT", tmp_path)
    return tmp_path


def stage(repo, name, text):
    (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", name], cwd=repo, check=True)


def test_versions_rejects_a_tag_that_does_not_match(tasks, capsys):
    assert tasks.main(["versions", "--tag", "v0.0.0"]) == 1
    assert "Version mismatch" in capsys.readouterr().out


def test_versions_writes_workflow_outputs_for_a_matching_tag(tasks, tmp_path, monkeypatch):
    from Auctor import __version__

    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    assert tasks.main(["versions", "--tag", f"v{__version__}", "--github-output"]) == 0
    assert f"pdf_name=Auctor-v{__version__}.pdf" in output.read_text(encoding="utf-8").splitlines()


def test_merge_conflicts_checks_staged_lines(tasks, repo):
    stage(repo, "notes.txt", "fine\n")
    assert tasks.main(["merge-conflicts"]) == 0

    stage(repo, "notes.txt", "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> other\n")
    assert tasks.main(["merge-conflicts"]) == 1


@pytest.mark.parametrize("command", ["lint", "test"])
def test_hook_checks_skip_unrelated_staged_files(tasks, repo, monkeypatch, command):
    stage(repo, "LICENSE", "text\n")
    monkeypatch.setattr(tasks, "_run", lambda *args, **kwargs: pytest.fail("nothing should run"))

    assert tasks.main([command, "--if-staged"]) == 0


@pytest.mark.parametrize(("command", "name"), [("lint", "module.py"), ("test", "project.ini")])
def test_hook_checks_run_for_relevant_files_and_report_failure(tasks, repo, monkeypatch, command, name):
    stage(repo, name, "x = 1\n")
    monkeypatch.delenv("SKIP_LINT", raising=False)
    monkeypatch.delenv("SKIP_TESTS", raising=False)
    monkeypatch.setattr(tasks, "_run", lambda *args, **kwargs: 1)

    assert tasks.main([command, "--if-staged"]) == 1


def test_lint_check_reports_without_changing_and_fix_repairs(tmp_path):
    pytest.importorskip("ruff")
    source = tmp_path / "messy.py"
    source.write_text("import sys\nimport os\nvalue=os.sep+sys.prefix\n", encoding="utf-8")
    before = source.read_bytes()

    def lint(mode):
        command = [sys.executable, str(ROOT / "tools" / "lint.py"), mode, str(source)]
        return subprocess.run(command, capture_output=True, text=True)

    checked = lint("--check")
    assert checked.returncode == 1
    assert "messy.py" in checked.stdout
    assert source.read_bytes() == before

    fixed = lint("--fix")
    assert fixed.returncode == 0, fixed.stdout + fixed.stderr
    assert "value = os.sep + sys.prefix" in source.read_text(encoding="utf-8")

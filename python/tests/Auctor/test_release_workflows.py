from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
WORKFLOWS = Path(__file__).resolve().parents[3] / ".github" / "workflows"


def load_workflow(name):
    return yaml.load((WORKFLOWS / name).read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def test_release_publish_requires_both_reusable_workflows():
    workflow = load_workflow("build.yml")
    jobs = workflow["jobs"]

    assert jobs["tests"]["uses"] == "./.github/workflows/tests.yml"
    assert jobs["documentation"]["uses"] == "./.github/workflows/documentation.yml"
    assert jobs["documentation"]["with"]["verify_only"] == "true"
    assert set(jobs["publish"]["needs"]) == {"build", "tests", "documentation"}
    assert jobs["publish"]["if"] == "github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v')"


def test_called_documentation_workflow_cannot_deploy_pages():
    workflow = load_workflow("documentation.yml")
    assert workflow["on"]["workflow_call"]["inputs"]["verify_only"]["default"] == "true"
    assert workflow["jobs"]["deploy"]["if"] == "${{ !inputs.verify_only }}"
    assert workflow["jobs"]["deploy"]["needs"] == "verify"
    assert "environment" not in workflow["jobs"]["verify"]
    assert "workflow_call" in load_workflow("tests.yml")["on"]

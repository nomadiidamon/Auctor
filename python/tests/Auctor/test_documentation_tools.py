import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def tools(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    generate = importlib.import_module("GenerateDocumentation")
    remove = importlib.import_module("RemoveGeneratedDocumentation")
    root = tmp_path / "project"
    root.mkdir()
    (root / "Doxyfile").write_text("PROJECT_NAME = Auctor\n", encoding="utf-8")
    output = root / "docs" / "generated"
    monkeypatch.setattr(generate, "ROOT", root)
    monkeypatch.setattr(generate, "OUTPUT", output)
    monkeypatch.setattr(generate.shutil, "which", lambda _: "doxygen")

    def run_doxygen(args, *, input, text, cwd, check):
        assert "PROJECT_NAME = Auctor" in input
        assert "INPUT = README.md python/README.md CONTRIBUTING.md CODE_OF_CONDUCT.md docs python/src" in input
        assert "EXCLUDE += docs/generated" in input
        staging = Path(
            next(
                line.split("=", 1)[1].strip().strip('"')
                for line in input.splitlines()
                if line.startswith("OUTPUT_DIRECTORY =")
            )
        )
        (staging / "html").mkdir()
        (staging / "html" / "index.html").write_text("generated", encoding="utf-8")
        (staging / "latex").mkdir()
        (staging / "latex" / "refman.tex").write_text("generated", encoding="utf-8")

    monkeypatch.setattr(generate.subprocess, "run", run_doxygen)
    return generate, remove, root, output


def test_generate_and_remove_preserve_unmanaged_files_and_templates(tools):
    generate, remove, root, output = tools
    templates = root / "docs" / "html"
    templates.mkdir(parents=True)
    for name in ("header.html", "footer.html", "stylesheet.css"):
        (templates / name).write_text("template", encoding="utf-8")

    generate.generate()
    extra = output / "html" / "notes.txt"
    extra.write_text("keep", encoding="utf-8")
    generate.generate()
    assert (output / "html" / "index.html").read_text(encoding="utf-8") == "generated"

    remove.remove_generated(output)

    assert extra.read_text(encoding="utf-8") == "keep"
    assert not (output / "html" / "index.html").exists()
    assert not (output / "latex" / "refman.tex").exists()
    assert all(
        (templates / name).read_text(encoding="utf-8") == "template"
        for name in ("header.html", "footer.html", "stylesheet.css")
    )


def test_modified_generated_file_blocks_generation_and_removal(tools):
    generate, remove, _, output = tools
    generate.generate()
    index = output / "html" / "index.html"
    index.write_text("my edits", encoding="utf-8")

    with pytest.raises(ValueError, match="modified"):
        generate.generate()
    with pytest.raises(ValueError, match="modified"):
        remove.remove_generated(output)
    assert index.read_text(encoding="utf-8") == "my edits"
    assert (output / "latex" / "refman.tex").exists()


def test_regeneration_removes_only_obsolete_generated_files(tools, monkeypatch):
    generate, _, _, output = tools
    original = generate.subprocess.run

    def first_build(*args, **kwargs):
        original(*args, **kwargs)
        staging = Path(
            next(
                line.split("=", 1)[1].strip().strip('"')
                for line in kwargs["input"].splitlines()
                if line.startswith("OUTPUT_DIRECTORY =")
            )
        )
        (staging / "html" / "obsolete.html").write_text("old", encoding="utf-8")

    monkeypatch.setattr(generate.subprocess, "run", first_build)
    generate.generate()
    extra = output / "html" / "notes.txt"
    extra.write_text("keep", encoding="utf-8")

    monkeypatch.setattr(generate.subprocess, "run", original)
    generate.generate()

    assert not (output / "html" / "obsolete.html").exists()
    assert extra.read_text(encoding="utf-8") == "keep"
    assert (output / "html" / "index.html").exists()


def test_unmanaged_collision_is_not_overwritten(tools):
    generate, _, _, output = tools
    index = output / "html" / "index.html"
    index.parent.mkdir(parents=True)
    index.write_text("my file", encoding="utf-8")

    with pytest.raises(FileExistsError, match="unmanaged"):
        generate.generate()
    assert index.read_text(encoding="utf-8") == "my file"


def test_preexisting_empty_directories_are_preserved(tools):
    generate, remove, _, output = tools
    html = output / "html"
    html.mkdir(parents=True)
    generate.generate()

    remove.remove_generated(output)

    assert html.is_dir()
    assert not (output / "latex").exists()


def test_latex_anchor_cleanup_keeps_one_target_and_other_labels(tools, tmp_path):
    generate = tools[0]
    anchor = "\\Hypertarget{group__a_doc-func-members}"
    page = tmp_path / "group__a.tex"
    page.write_text(f"\\label{{doc-func-members}}\n{anchor}\n" * 2 + "\\label{group__a_1ga}\n", encoding="utf-8")

    generate.fix_latex_anchors(tmp_path)

    text = page.read_text(encoding="utf-8")
    assert "\\label{doc-func-members}" not in text
    assert text.count(anchor) == 1
    assert "\\label{group__a_1ga}" in text


def test_published_links_with_local_pages_become_relative(tools, tmp_path):
    generate = tools[0]
    site = "https://nomadiidamon.github.io/Auctor/"
    (tmp_path / "index.html").write_text("", encoding="utf-8")
    (tmp_path / "carmen.html").write_text("", encoding="utf-8")
    page = tmp_path / "page.html"
    page.write_text(
        f'<a href="{site}carmen.html#history"></a><a href="{site}"></a><a href="{site}Auctor.pdf"></a>',
        encoding="utf-8",
    )

    generate.localize_links(tmp_path)

    assert page.read_text(encoding="utf-8") == (
        f'<a href="carmen.html#history"></a><a href="index.html"></a><a href="{site}Auctor.pdf"></a>'
    )


def test_missing_manifest_preserves_unmanaged_output(tools):
    _, remove, _, output = tools
    output.mkdir(parents=True)
    user_file = output / "notes.txt"
    user_file.write_text("keep", encoding="utf-8")

    with pytest.raises(ValueError, match="manifest"):
        remove.remove_generated(output)
    assert user_file.read_text(encoding="utf-8") == "keep"


def test_invalid_manifest_path_cannot_remove_other_files(tools):
    generate, remove, root, output = tools
    output.mkdir(parents=True)
    protected = root / "docs" / "protected.txt"
    protected.write_text("keep", encoding="utf-8")
    (output / generate.MANIFEST).write_text(
        '{"files": {"../protected.txt": "' + "0" * 64 + '"}, "directories": []}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid generated file path"):
        remove.remove_generated(output)
    assert protected.read_text(encoding="utf-8") == "keep"

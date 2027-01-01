import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
GROUPS = {
    "python_api": {
        "python_auctor",
        "python_environment",
        "python_carmen",
        "python_scriptor",
        "python_stylus",
        "python_livy",
        "python_runtime",
    },
    "python_auctor": set(),
    "python_environment": set(),
    "python_carmen": {"python_carmen_contract", "python_cicero", "python_ovid", "python_herodotus"},
    "python_scriptor": {
        "python_scriptor_contract",
        "python_scriptor_config",
        "python_scriptor_cpp",
        "python_scriptor_fences",
        "python_scriptor_json",
        "python_scriptor_lines",
        "python_scriptor_lua",
        "python_scriptor_parsing",
        "python_scriptor_python",
        "python_scriptor_xml",
        "python_scriptor_yaml",
    },
    "python_carmen_contract": set(),
    "python_cicero": set(),
    "python_ovid": set(),
    "python_herodotus": set(),
    "python_scriptor_contract": set(),
    "python_scriptor_config": set(),
    "python_scriptor_cpp": set(),
    "python_scriptor_fences": set(),
    "python_scriptor_json": set(),
    "python_scriptor_lines": set(),
    "python_scriptor_lua": set(),
    "python_scriptor_parsing": set(),
    "python_scriptor_python": set(),
    "python_scriptor_xml": set(),
    "python_scriptor_yaml": set(),
    "python_stylus": {"python_stylus_colors", "python_stylus_prompt", "python_stylus_spinner", "python_stylus_tty"},
    "python_stylus_colors": set(),
    "python_stylus_prompt": set(),
    "python_stylus_spinner": set(),
    "python_stylus_tty": set(),
    "python_livy": {"python_livy_category", "python_livy_failure"},
    "python_livy_category": set(),
    "python_livy_failure": set(),
    "python_runtime": set(),
}
PAGES = {
    "python_api": ("python_readme", "Auctor Python README"),
    "python_carmen": ("carmen", "Carmen"),
    "python_cicero": ("cicero", "Cicero"),
    "python_herodotus": ("herodotus", "Herodotus"),
    "python_ovid": ("ovid", "Ovid"),
    "python_scriptor": ("scriptor", "Scriptor"),
    "python_stylus": ("stylus", "Stylus"),
    "python_livy": ("livy", "Livy"),
    "python_runtime": ("runtime", "Runtime"),
}
EMBEDDED_TEXT = {
    "python_readme": "Auctor Utilities is a standalone Python library",
    "carmen": "filesystem and memory",
    "cicero": "reads files",
    "herodotus": "discovers and changes the filesystem",
    "livy": "logging and diagnostics context",
    "ovid": "writes and edits files",
    "runtime": "coordinates Auctor-wide settings",
    "scriptor": "interprets and transforms content in memory",
    "stylus": "terminal-facing utility group",
}
NAME_ORIGINS = {
    "python_carmen": "song",
    "python_cicero": "Marcus Tullius Cicero",
    "python_herodotus": "Greek historian",
    "python_livy": "Titus Livius",
    "python_ovid": "Publius Ovidius Naso",
    "python_scriptor": "scribe",
    "python_stylus": "writing instrument",
}
PACKAGE_READMES = {
    "python_carmen": ("carmen_readme", "Expected failures return"),
    "python_livy": ("livy_readme", "Livy explains what went wrong"),
    "python_runtime": ("runtime_readme", "Runtime aggregates package environment defaults"),
    "python_stylus": ("stylus_readme", "Each subsection is its own subpackage"),
}
STYLUS_TEXT = {
    "python_stylus_colors": "Colors provides the ANSI escape sequences",
    "python_stylus_prompt": "Prompt asks questions on the terminal",
    "python_stylus_spinner": "animates a progress indicator on a background thread",
    "python_stylus_tty": "reports whether a stream is attached to a terminal",
}
SCRIPTOR_TEXT = {
    "python_scriptor_contract": ("package-level Scriptor contract defines",),
    "python_scriptor_json": ("helps applications work with JSON data in memory", "strict=True"),
    "python_scriptor_fences": ("finds backtick and tilde fenced blocks in text",),
    "python_scriptor_lines": ("reads the lines of a string one at a time",),
}
GUIDE_EXAMPLES = (
    "guide_read_write.py",
    "guide_edit_config.py",
    "guide_diagnose_failure.py",
    "guide_shared_history.py",
    "guide_file_locking.py",
    "guide_larger_application.py",
)
GUIDE_REDIRECTS = {
    "edit_config_guide": "guide_edit_config",
    "diagnose_guide": "guide_diagnose",
    "shared_history_guide": "guide_shared_history",
    "file_locking_guide": "guide_file_locking",
    "larger_application_guide": "guide_larger_application",
}


def expected_group(path: Path) -> str:
    parts = path.relative_to(ROOT / "python" / "src" / "Auctor").parts
    if parts[0] == "Carmen":
        return {
            "_contract.py": "python_carmen_contract",
            "Cicero": "python_cicero",
            "Ovid": "python_ovid",
            "Herodotus": "python_herodotus",
        }.get(parts[1], "python_carmen")
    if parts[0] == "Scriptor":
        return {
            "_contract.py": "python_scriptor_contract",
            "Config": "python_scriptor_config",
            "CPP": "python_scriptor_cpp",
            "Fences": "python_scriptor_fences",
            "JSON": "python_scriptor_json",
            "Lines": "python_scriptor_lines",
            "Lua": "python_scriptor_lua",
            "Parsing": "python_scriptor_parsing",
            "Python": "python_scriptor_python",
            "XML": "python_scriptor_xml",
            "YAML": "python_scriptor_yaml",
        }.get(parts[1], "python_scriptor")
    if parts[0] == "Stylus":
        return {
            "Colors": "python_stylus_colors",
            "Prompt": "python_stylus_prompt",
            "Spinner": "python_stylus_spinner",
            "TTY": "python_stylus_tty",
        }.get(parts[1], "python_stylus")
    if parts[0] == "Livy":
        return {
            "category.py": "python_livy_category",
            "failure.py": "python_livy_failure",
        }.get(parts[1], "python_livy")
    return {
        "auctor.py": "python_auctor",
        "environment.py": "python_environment",
        "Runtime": "python_runtime",
    }.get(parts[0], "python_api")


@pytest.mark.skipif(shutil.which("doxygen") is None, reason="Doxygen is not installed")
def test_python_doxygen_groups_include_each_component(tmp_path):
    config = (ROOT / "Doxyfile").read_text(encoding="utf-8")
    config += (
        f'\nOUTPUT_DIRECTORY = "{tmp_path}"\n'
        "EXCLUDE += docs/generated\n"
        "GENERATE_HTML = YES\nGENERATE_LATEX = NO\nGENERATE_XML = YES\nQUIET = YES\n"
    )
    subprocess.run(["doxygen", "-"], input=config, text=True, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    xml = tmp_path / "xml"
    index = ET.parse(xml / "index.xml").getroot()
    assert not any(
        node.get("refid") in EMBEDDED_TEXT or (node.findtext("name") or "").lower() in EMBEDDED_TEXT
        for node in index.findall("./compound[@kind='page']")
    )
    page_ids = {node.get("refid") for node in index.findall("./compound[@kind='page']")}
    assert not page_ids.intersection(page_id for page_id, _ in PACKAGE_READMES.values())
    assert "read_write_guide" in page_ids
    assert not page_ids.intersection(GUIDE_REDIRECTS)
    assert ET.parse(xml / "read_write_guide.xml").findtext("./compounddef/title") == "Auctor Guides"
    assert ET.parse(xml / "glossary.xml").findtext("./compounddef/title") == "Auctor Glossary"
    guide_html = (tmp_path / "html" / "read_write_guide.html").read_text(encoding="utf-8")
    for example in GUIDE_EXAMPLES:
        match = re.search(r'href="([^"]+)"[^>]*>' + re.escape(example) + r"</a>", guide_html)
        assert match is not None
        assert (tmp_path / "html" / match.group(1).split("#", 1)[0]).is_file()
    for page_id, anchor in GUIDE_REDIRECTS.items():
        assert f'id="{anchor}"' in guide_html
        redirect = (tmp_path / "html" / f"{page_id}.html").read_text(encoding="utf-8")
        assert (
            f'location.replace("read_write_guide.html" + location.search + (location.hash || "#{anchor}"))' in redirect
        )
    observed_files = {}
    observed_classes = set()
    observed_functions = set()
    observed_variables = set()
    for group, children in GROUPS.items():
        group_id = "group__" + group.replace("_", "__")
        compound = ET.parse(xml / f"{group_id}.xml").getroot().find("compounddef")
        assert compound is not None
        assert {node.get("refid") for node in compound.findall("innergroup")} == {
            "group__" + child.replace("_", "__") for child in children
        }
        if group in STYLUS_TEXT:
            assert STYLUS_TEXT[group] in " ".join("".join(compound.itertext()).split())
        if group in SCRIPTOR_TEXT:
            text = " ".join("".join(compound.itertext()).split())
            assert all(excerpt in text for excerpt in SCRIPTOR_TEXT[group])
        if group == "python_livy_failure":
            assert "Failure is a frozen dataclass" in " ".join("".join(compound.itertext()).split())
        if group == "python_livy_category":
            assert "create_category with the same name returns the same Category" in " ".join(
                "".join(compound.itertext()).split()
            )
        if group == "python_scriptor":
            text = " ".join("".join(compound.itertext()).split())
            assert "reads and edits top-level entries in standard JSON object content" in text
            assert "exposes get_value, set_value, add_entry, and remove_entry" in text
            assert not any(excerpt in text for excerpts in SCRIPTOR_TEXT.values() for excerpt in excerpts)
        if group == "python_stylus":
            text = " ".join("".join(compound.itertext()).split())
            assert not any(excerpt in text for excerpt in STYLUS_TEXT.values())
            group_html = (tmp_path / "html" / f"{group_id}.html").read_text(encoding="utf-8")
            for child in children:
                child_id = "group__" + child.replace("_", "__")
                assert group_html.count(f'href="{child_id}.html"') >= 2
        if group in PAGES:
            page_id, title = PAGES[group]
            pages = {(node.get("refid"), node.text) for node in compound.findall("innerpage")}
            assert (f"{group_id}_{page_id}", title) not in pages
            assert EMBEDDED_TEXT[page_id] in " ".join("".join(compound.itertext()).split())
            if group in NAME_ORIGINS:
                assert NAME_ORIGINS[group] in " ".join("".join(compound.itertext()).split())
            html = tmp_path / "html"
            group_html = (html / f"{group_id}.html").read_text(encoding="utf-8")
            assert f'id="{page_id}"' in group_html
            redirect = (html / f"{page_id}.html").read_text(encoding="utf-8")
            assert redirect == (ROOT / "docs" / "redirects" / f"{page_id}.html").read_text(encoding="utf-8")
            assert (
                f'location.replace("{group_id}.html" + location.search + (location.hash || "#{page_id}"))' in redirect
            )
        if group in PACKAGE_READMES:
            page_id, excerpt = PACKAGE_READMES[group]
            assert excerpt in " ".join("".join(compound.itertext()).split())
            group_html = (tmp_path / "html" / f"{group_id}.html").read_text(encoding="utf-8")
            assert f'id="{page_id}"' in group_html
            redirect = (tmp_path / "html" / f"{page_id}.html").read_text(encoding="utf-8")
            assert (
                f'location.replace("{group_id}.html" + location.search + (location.hash || "#{page_id}"))' in redirect
            )
        for node in compound.findall("innerfile"):
            file_xml = ET.parse(xml / f"{node.get('refid')}.xml")
            location = file_xml.find("./compounddef/location")
            assert location is not None
            path = (ROOT / location.get("file")).resolve()
            assert path not in observed_files
            observed_files[path] = group
        for node in compound.findall("innerclass"):
            observed_classes.add((group, node.text))
        for node in compound.findall(".//memberdef[@kind='variable']"):
            observed_variables.add((group, node.findtext("qualifiedname")))
        for node in compound.findall(".//memberdef[@kind='function']"):
            name = node.findtext("name")
            assert name is not None
            assert not name.startswith("_") or name in {"__init__", "__new__"}
            location = node.find("location")
            assert location is not None
            path = (ROOT / location.get("file")).resolve()
            assert group == expected_group(path)
            observed_functions.add((group, node.findtext("qualifiedname")))

    sources = set((ROOT / "python" / "src" / "Auctor").rglob("*.py"))
    assert set(observed_files) == sources
    assert all(group == expected_group(path) for path, group in observed_files.items())
    assert ("python_auctor", "Auctor::auctor::Auctor") in observed_classes
    assert ("python_auctor", "Auctor.auctor.Auctor.start") in observed_functions
    assert ("python_auctor", "Auctor.auctor.Auctor.__init__") in observed_functions
    assert ("python_environment", "Auctor::environment::EnvironmentDefaults") in observed_classes
    assert ("python_environment", "Auctor.environment.EnvironmentDefaults.aggregate") in observed_functions
    assert ("python_cicero", "Auctor::Carmen::Cicero::cicero::Cicero") in observed_classes
    assert ("python_ovid", "Auctor::Carmen::Ovid::ovid::Ovid") in observed_classes
    assert ("python_herodotus", "Auctor::Carmen::Herodotus::herodotus::Herodotus") in observed_classes
    assert ("python_livy", "Auctor::Livy::livy::Livy") in observed_classes
    assert ("python_livy_category", "Auctor::Livy::category::Category") in observed_classes
    assert ("python_livy_category", "Auctor.Livy.category.Category.__init__") in observed_functions
    assert ("python_livy_category", "Auctor.Livy.category.Category.get_last_failure") in observed_functions
    assert ("python_livy_failure", "Auctor::Livy::failure::Failure") in observed_classes
    assert ("python_livy_failure", "Auctor.Livy.failure.Failure.to_dict") in observed_functions
    assert ("python_livy_failure", "Auctor.Livy.failure.Failure.message") in observed_variables
    assert ("python_carmen_contract", "Auctor.Carmen._contract.resolve_path") in observed_functions
    assert ("python_carmen_contract", "Auctor.Carmen._contract.FAILURE_EXCEPTIONS") in observed_variables
    assert ("python_scriptor_contract", "Auctor::Scriptor::_contract::ContentFormat") in observed_classes
    assert ("python_scriptor_contract", "Auctor::Scriptor::_contract::FormatDetection") in observed_classes
    assert ("python_scriptor_contract", "Auctor.Scriptor._contract.FormatDetection.status") in observed_functions
    assert ("python_scriptor_contract", "Auctor.Scriptor._contract.ContentFormat.JSON") in observed_variables
    assert ("python_runtime", "Auctor::Runtime::runtime::Runtime") in observed_classes
    assert ("python_stylus_colors", "Auctor::Stylus::Colors::colors::Colors") in observed_classes
    assert ("python_stylus_prompt", "Auctor::Stylus::Prompt::prompt::Prompt") in observed_classes
    assert ("python_stylus_spinner", "Auctor::Stylus::Spinner::spinner::Spinner") in observed_classes
    assert ("python_stylus_tty", "Auctor::Stylus::TTY::tty::TTY") in observed_classes
    assert ("python_stylus_colors", "Auctor.Stylus.Colors.colors.Style") in observed_functions
    assert ("python_stylus_spinner", "Auctor.Stylus.Spinner.spinner.format_elapsed") in observed_functions
    assert ("python_stylus_prompt", "Auctor.Stylus.Prompt.prompt.Prompt.ask") in observed_functions
    assert ("python_stylus_tty", "Auctor.Stylus.TTY.tty.TTY.is_tty") in observed_functions
    assert ("python_stylus_colors", "Auctor.Stylus.Colors.colors.Colors.HEADER") in observed_variables
    assert ("python_stylus_spinner", "Auctor.Stylus.Spinner.spinner.DEFAULT_FRAMES") in observed_variables
    assert ("python_scriptor_config", "Auctor.Scriptor.Config.ENV.get_value") in observed_functions
    assert ("python_scriptor_cpp", "Auctor.Scriptor.CPP.looks_like") in observed_functions
    assert ("python_scriptor_fences", "Auctor.Scriptor.Fences._model.find_fences") in observed_functions
    assert ("python_scriptor_json", "Auctor.Scriptor.JSON.parse_json") in observed_functions
    assert ("python_scriptor_lines", "Auctor::Scriptor::Lines::_reader::LineReader") in observed_classes
    assert ("python_scriptor_lua", "Auctor.Scriptor.Lua.looks_like") in observed_functions
    assert ("python_scriptor_parsing", "Auctor.Scriptor.Parsing.detect_format") in observed_functions
    assert ("python_scriptor_python", "Auctor.Scriptor.Python.looks_like") in observed_functions
    assert ("python_scriptor_xml", "Auctor.Scriptor.XML.parse_xml") in observed_functions
    assert ("python_scriptor_yaml", "Auctor.Scriptor.YAML.parse_yaml") in observed_functions

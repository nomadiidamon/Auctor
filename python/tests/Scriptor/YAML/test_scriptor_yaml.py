import json

import pytest

from Auctor.Scriptor import FormatDetectionError, UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences, detect_fence_format, find_fences
from Auctor.Scriptor.YAML import TAGS, looks_like, parse_yaml, serialize_yaml

yaml = pytest.importorskip("yaml")

FORMAT = FenceFormat.YAML
CODE = (FenceFormat.PYTHON, FenceFormat.CPP, FenceFormat.LUA)
DATA = {
    "name": "svc",
    "port": 8080,
    "ratio": 1.5,
    "debug": False,
    "nothing": None,
    "tags": ["a", "b"],
    "db": {"host": "localhost", "opts": {"ssl": True}},
}


def test_tag_set():
    assert TAGS == {"yaml", "yml"}


@pytest.mark.parametrize("tag", [*sorted(TAGS), "YAML", "Yml"])
def test_fence_tags(tag):
    (fence,) = find_fences(f"```{tag}\na: 1\n```\n")
    assert detect_fence_format(fence) is FORMAT


@pytest.mark.parametrize("content", ["a: 1\nb:\n  - x\n  - y\n", "- a\n- b\n", "a:\n  b: 1\n"])
def test_detected_by_content(content):
    assert looks_like(content)
    assert detect_fence_format(content) is FORMAT


@pytest.mark.parametrize("content", ["K=v\n", "plain words\n", "a: [unclosed\n", "", "5\n", "a: 1\n---\nb: 2\n"])
def test_not_detected(content):
    assert not looks_like(content)
    assert detect_fence_format(content) is not FORMAT


def test_other_formats_win_over_yaml_in_detection():
    assert detect_fence_format('{"a": 1}') is FenceFormat.JSON
    assert detect_fence_format("[s]\nk = v\n") is FenceFormat.INI
    assert detect_fence_format("<a>1</a>") is FenceFormat.XML


def test_code_wins_over_yaml_in_detection():
    assert detect_fence_format("def f():\n\treturn 1\n") is FenceFormat.PYTHON


def test_parse_and_serialize_module_functions():
    assert parse_yaml("a: 1\n") == {"a": 1}
    assert serialize_yaml({"b": 1, "a": [1, 2]}) == "b: 1\na:\n- 1\n- 2\n"
    assert serialize_yaml(5) == "5\n"


def test_json_round_trip_preserves_types():
    text = convert_content(json.dumps(DATA), FORMAT)
    assert yaml.safe_load(text) == DATA
    assert json.loads(convert_content(text, FenceFormat.JSON, source=FORMAT)) == DATA


def test_dates_become_iso_strings_in_json():
    out = convert_content("d: 2020-01-02\n", FenceFormat.JSON, source=FORMAT)
    assert json.loads(out) == {"d": "2020-01-02"}


def test_unrepresentable_values_rejected():
    with pytest.raises(UnsupportedOperationError):
        convert_content("b: !!binary aGk=\n", FenceFormat.JSON, source=FORMAT)
    with pytest.raises(UnsupportedOperationError):
        serialize_yaml({"a": object()})


def test_invalid_and_multi_document_rejected():
    with pytest.raises(ValueError):
        convert_content("a: [x\n", FenceFormat.JSON, source=FORMAT)
    with pytest.raises(ValueError):
        convert_content("a: 1\n---\nb: 2\n", FenceFormat.JSON, source=FORMAT)


def test_python_object_tags_rejected():
    with pytest.raises(ValueError):
        convert_content("a: !!python/object/apply:os.getcwd []\n", FenceFormat.JSON, source=FORMAT)


def test_to_ini_and_env_follow_string_rules():
    assert convert_content("a:\n  b: 1\n", FenceFormat.INI, source=FORMAT) == "[a]\nb = 1\n"
    assert convert_content("a: x y\n", FenceFormat.ENV, source=FORMAT) == "a='x y'\n"


def test_from_ini_env_and_jsonl():
    assert convert_content("[s]\nk = v\n", FORMAT) == "s:\n  k: v\n"
    assert convert_content("A=1\n", FORMAT, source=FenceFormat.ENV) == "A: '1'\n"
    assert convert_content('{"a": 1}\n{"a": 2}\n', FORMAT) == "- a: 1\n- a: 2\n"


@pytest.mark.parametrize("via", [FenceFormat.INI, FenceFormat.ENV, FenceFormat.XML])
def test_typed_round_trip(via):
    data = {k: v for k, v in DATA.items() if k not in ("db", "tags")} | {"s": "int:5", "e": ""}
    if via is FenceFormat.XML:
        data = {"root": data}
    text = convert_content(yaml.safe_dump(data), via, source=FORMAT, typed=True)
    back = convert_content(text, FORMAT, source=via, typed=True)
    assert yaml.safe_load(back) == data


def test_typed_flag_has_no_effect_on_yaml_output():
    assert convert_content('{"a": 1}', FORMAT, typed=True) == convert_content('{"a": 1}', FORMAT)


def test_to_text_verbatim_and_text_source_detection():
    assert convert_content("a b\n", FenceFormat.TEXT, source=FORMAT) == "a b\n"
    assert json.loads(convert_content("a: 1\n", FenceFormat.JSON, source=FenceFormat.TEXT)) == {"a": 1}
    with pytest.raises(FormatDetectionError):
        convert_content("plain words\n", FORMAT, source=FenceFormat.TEXT)


@pytest.mark.parametrize("code", CODE)
def test_never_translated_to_or_from_code(code):
    with pytest.raises(UnsupportedOperationError):
        convert_content("a: 1\n", code, source=FORMAT)
    with pytest.raises(UnsupportedOperationError):
        convert_content("x", FORMAT, source=code)


def test_document_conversion_with_yaml_and_xml():
    doc = "```yml\na: 1\n```\n```xml\n<a><b>2</b></a>\n```\n"
    assert convert_fences(doc, FenceFormat.JSON) == (
        '```json\n{\n  "a": 1\n}\n```\n```json\n{\n  "a": {\n    "b": "2"\n  }\n}\n```\n'
    )
    assert convert_fences(doc, FORMAT) == "```yml\na: 1\n```\n```yaml\na:\n  b: '2'\n```\n"

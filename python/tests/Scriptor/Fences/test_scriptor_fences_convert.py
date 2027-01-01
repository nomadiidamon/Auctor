import json

import pytest

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences

DOC = 'intro\n\n```json\n{"a": {"b": 1}}\n```\n\ntext\n'


def test_json_to_ini_and_back():
    ini = convert_content('{"a": {"b": 1}, "top": true}', FenceFormat.INI)
    assert ini == "[DEFAULT]\ntop = true\n\n[a]\nb = 1\n"
    assert convert_content(ini, FenceFormat.JSON, source=FenceFormat.INI) == (
        '{\n  "DEFAULT": {\n    "top": "true"\n  },\n  "a": {\n    "b": "1"\n  }\n}\n'
    )


def test_json_to_env_flattens():
    env = convert_content('{"a": {"b": "x y"}, "c": 2}', FenceFormat.ENV)
    assert env == "a__b='x y'\nc=2\n"
    assert convert_content(env, FenceFormat.JSON, source="env") == '{\n  "a__b": "x y",\n  "c": "2"\n}\n'


def test_jsonl_round_trip():
    lines = convert_content('[{"a": 1}, {"a": 2}]', FenceFormat.JSON_LINES)
    assert lines == '{"a": 1}\n{"a": 2}\n'
    assert convert_content(lines, FenceFormat.JSON, source=FenceFormat.JSON_LINES).startswith("[")


def test_jsonl_wraps_single_record():
    assert convert_content('{"a": 1}', FenceFormat.JSON_LINES) == '{"a": 1}\n'


def test_convert_fences_in_document():
    assert convert_fences(DOC, FenceFormat.INI) == "intro\n\n```ini\n[a]\nb = 1\n```\n\ntext\n"


def test_untyped_conversion_is_lossy_strings():
    data = {"count": 3, "flag": True, "nothing": None}
    ini = convert_content(json.dumps(data), FenceFormat.INI)
    back = json.loads(convert_content(ini, FenceFormat.JSON, source=FenceFormat.INI))
    assert back["DEFAULT"] == {"count": "3", "flag": "true", "nothing": ""}


def test_untyped_rejects_lists_and_deep_nesting():
    with pytest.raises(UnsupportedOperationError):
        convert_content("[1, 2]", FenceFormat.ENV)
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"a": [1]}', FenceFormat.ENV)
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"a": {"b": {"c": 1}}}', FenceFormat.INI)
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"a": 1}', FenceFormat.INI, source=FenceFormat.JSON_LINES)


def test_untyped_ini_none_is_bare_key():
    assert convert_content('{"s": {"k": null}}', FenceFormat.INI) == "[s]\nk\n"


def test_env_quoting():
    assert convert_content('{"a": "it\'s"}', FenceFormat.ENV) == 'a="it\'s"\n'
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"a": "line\\nbreak"}', FenceFormat.ENV)


def test_env_comments_and_export_are_read():
    env = "# note\nexport A=1\nB='x y' # trailing\n"
    assert json.loads(convert_content(env, FenceFormat.JSON, source=FenceFormat.ENV)) == {"A": "1", "B": "x y"}


def test_format_names_are_case_insensitive():
    pytest.importorskip("yaml")
    assert convert_content('{"a": 1}', "YAML") == "a: 1\n"
    assert convert_content("a: 1\n", "Json", source="YAML") == '{\n  "a": 1\n}\n'


def test_convert_fences_keeps_a_missing_final_newline():
    pytest.importorskip("yaml")
    assert convert_fences('```json\n{"a": 1}\n```', FenceFormat.YAML) == "```yaml\na: 1\n```"


def test_convert_fences_leaves_code_and_prose_fences_alone():
    pytest.importorskip("yaml")
    doc = '```python\nimport os\n```\n```text\nplain words\n```\n```json\n{"a": 1}\n```\n'
    assert convert_fences(doc, FenceFormat.YAML) == (
        "```python\nimport os\n```\n```text\nplain words\n```\n```yaml\na: 1\n```\n"
    )


def test_ini_output_rejects_collisions_and_unsafe_names():
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"DEFAULT": {"a": "1"}, "x": 2}', FenceFormat.INI)
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"s": {"a=b\\nc": "1"}}', FenceFormat.INI)
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"s]\\n[x": {"a": "1"}}', FenceFormat.INI)


def test_env_output_rejects_name_collisions_and_carriage_returns():
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"a": {"b": 1}, "a__b": 2}', FenceFormat.ENV)
    with pytest.raises(UnsupportedOperationError):
        convert_content('{"a": "x\\ry"}', FenceFormat.ENV)


def test_dates_convert_as_iso_text():
    pytest.importorskip("yaml")
    assert convert_content("d: 2024-01-01\n", FenceFormat.ENV, source=FenceFormat.YAML) == "d=2024-01-01\n"
    assert convert_content("d: 2024-01-01\n", FenceFormat.INI, source=FenceFormat.YAML, typed=True) == (
        "[DEFAULT]\nd = 2024-01-01\n"
    )


def test_typed_env_keeps_apostrophes_quotable():
    data = {"a": ["it's"]}
    env = convert_content(json.dumps(data), FenceFormat.ENV, typed=True)
    assert json.loads(convert_content(env, FenceFormat.JSON, source=FenceFormat.ENV, typed=True)) == data

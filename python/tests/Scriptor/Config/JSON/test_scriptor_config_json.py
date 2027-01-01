import json

import pytest

from Auctor.Scriptor.Config.JSON import add_entry, get_value, remove_entry, set_value


def test_json_config_reads_top_level_values_and_supports_defaults():
    content = '{ "name" : "Auctor", "enabled": false }'

    assert get_value(content, "name") == "Auctor"
    assert get_value(content, "missing", "fallback") == "fallback"


def test_json_config_set_preserves_unrelated_whitespace_order_and_input():
    content = '{\n  "first" : 1,\n  "enabled" : false,\n  "last": [ 1, 2 ]\n}'

    updated = set_value(content, "enabled", True)

    assert updated == '{\n  "first" : 1,\n  "enabled" : true,\n  "last": [ 1, 2 ]\n}'
    assert content == '{\n  "first" : 1,\n  "enabled" : false,\n  "last": [ 1, 2 ]\n}'
    assert json.loads(updated)["enabled"] is True


def test_json_config_add_preserves_existing_entries_and_inferred_layout():
    content = '{\n  "first": 1\n}'

    assert add_entry(content, "second", 2) == '{\n  "first": 1,\n  "second": 2\n}'
    assert add_entry('{"first":1}', "second", 2) == '{"first":1, "second": 2}'
    assert add_entry("{}", "second", 2) == '{"second": 2}'
    assert add_entry("{\n}", "second", 2) == '{\n  "second": 2\n}'


def test_json_config_remove_preserves_remaining_entries():
    assert remove_entry('{ "first": 1, "second": 2, "third": 3 }', "second") == '{ "first": 1, "third": 3 }'
    assert remove_entry('{"first":1,"second":2}', "first") == '{"second":2}'
    assert remove_entry('{"first":1,"second":2}', "second") == '{"first":1}'
    assert remove_entry('{"first":1}', "first") == "{}"
    assert remove_entry('{\n  "first": 1\n}', "first") == "{}"


def test_json_config_scans_nested_values_and_escaped_strings():
    content = r'{"nested":{"list":[1,{"text":"},]\\\""}]},"target":0,"tail":true}'

    updated = set_value(content, "target", {"ok": [1, 2]})

    assert updated == r'{"nested":{"list":[1,{"text":"},]\\\""}]},"target":{"ok": [1, 2]},"tail":true}'
    assert json.loads(remove_entry(updated, "nested")) == {"target": {"ok": [1, 2]}, "tail": True}


@pytest.mark.parametrize("operation", [set_value, remove_entry])
def test_json_config_rejects_missing_keys(operation):
    with pytest.raises(KeyError):
        operation('{"present": 1}', "missing", 2) if operation is set_value else operation('{"present": 1}', "missing")


def test_json_config_add_rejects_duplicate_key():
    with pytest.raises(KeyError):
        add_entry('{"present": 1}', "present", 2)


@pytest.mark.parametrize("content", ["[]", "not json", '{"a": 1,}'])
def test_json_config_rejects_non_object_or_malformed_content(content):
    with pytest.raises((TypeError, json.JSONDecodeError)):
        get_value(content, "a")


def test_json_config_rejects_non_string_content_and_keys():
    with pytest.raises(TypeError, match="content"):
        get_value(b'{"key": 1}', "key")
    with pytest.raises(TypeError, match="keys"):
        get_value('{"key": 1}', 1)


def test_json_config_workflow_reads_updates_and_removes_values():
    content = '{\n  "name": "draft",\n  "enabled": false\n}'
    assert get_value(content, "name") == "draft"
    content = set_value(content, "name", "release")
    content = add_entry(content, "version", 2)
    content = remove_entry(content, "enabled")

    assert get_value(content, "version") == 2
    assert json.loads(content) == {"name": "release", "version": 2}


def test_json_config_add_ignores_newlines_outside_the_object():
    assert add_entry('{"a": 1}\n', "b", 2) == '{"a": 1, "b": 2}\n'
    assert add_entry("{}\n", "b", 2) == '{"b": 2}\n'
    assert add_entry('{\r\n  "a": 1\r\n}\r\n', "b", 2) == '{\r\n  "a": 1,\r\n  "b": 2\r\n}\r\n'


def test_json_config_duplicate_keys_follow_the_effective_value():
    content = '{"a": 1, "b": 0, "a": 2}'

    assert get_value(content, "a") == 2
    assert set_value(content, "a", 3) == '{"a": 1, "b": 0, "a": 3}'
    assert remove_entry(content, "a") == '{"b": 0}'


def test_json_config_rejects_non_standard_numbers():
    with pytest.raises(ValueError):
        set_value('{"a": 1}', "a", float("nan"))
    with pytest.raises(ValueError):
        get_value('{"a": NaN}', "a")

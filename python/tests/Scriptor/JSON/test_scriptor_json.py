import json

import pytest

from Auctor.Scriptor.JSON import (
    add_entries,
    add_entry,
    get_key,
    get_pair,
    get_pointer,
    get_value,
    merge_patch,
    parse_json,
    parse_json_lines,
    add_pointer,
    remove_entries,
    remove_entry,
    remove_pointer,
    serialize_json,
    serialize_json_lines,
    set_key,
    set_pointer,
    set_value,
)


def test_json_round_trip():
    value = {"name": "Auctor", "enabled": True, "items": [1, None]}

    assert parse_json(serialize_json(value)) == value


def test_serialize_json_supports_readable_sorted_output():
    serialized = serialize_json({"z": 1, "a": 2}, indent=2, sort_keys=True)

    assert serialized == '{\n  "a": 2,\n  "z": 1\n}'


def test_parse_json_preserves_standard_decoder_errors():
    with pytest.raises(json.JSONDecodeError):
        parse_json("not JSON")


def test_get_pair_returns_existing_pair_even_when_value_is_none():
    assert get_pair({"present": None}, "present") == ("present", None)


def test_get_pair_returns_none_for_missing_key():
    assert get_pair({"present": 1}, "missing") is None


def test_get_value_supports_default_for_missing_key():
    mapping = {"present": None}

    assert get_value(mapping, "present", "fallback") is None
    assert get_value(mapping, "missing", "fallback") == "fallback"


def test_get_key_returns_first_matching_value():
    assert get_key({"first": 3, "second": 3}, 3) == "first"


def test_get_key_supports_default_for_missing_value():
    assert get_key({"present": 3}, 4, "missing") == "missing"


def test_set_value_adds_or_replaces_value_in_place():
    mapping = {"present": 1}

    set_value(mapping, "present", 2)
    set_value(mapping, "new", 3)

    assert mapping == {"present": 2, "new": 3}


def test_set_key_renames_entry_and_rejects_missing_or_existing_keys():
    mapping = {"old": 1, "occupied": 2}

    set_key(mapping, "old", "new")
    assert mapping == {"occupied": 2, "new": 1}

    with pytest.raises(KeyError):
        set_key(mapping, "missing", "another")
    with pytest.raises(KeyError):
        set_key(mapping, "new", "occupied")


def test_add_entry_rejects_existing_key():
    mapping = {"present": 1}

    with pytest.raises(KeyError):
        add_entry(mapping, "present", 2)

    assert mapping == {"present": 1}


def test_add_entries_adds_multiple_pairs_atomically_on_conflict():
    mapping = {"existing": 1}

    add_entries(mapping, {"new": 2, "another": 3})
    assert mapping == {"existing": 1, "new": 2, "another": 3}

    with pytest.raises(KeyError):
        add_entries(mapping, {"third": 4, "existing": 5})

    assert "third" not in mapping
    assert mapping["existing"] == 1


def test_remove_entry_returns_value():
    mapping = {"present": 1}

    assert remove_entry(mapping, "present") == 1
    assert mapping == {}


def test_remove_entries_returns_removed_values_and_validates_first():
    mapping = {"first": 1, "second": 2, "keep": 3}

    assert remove_entries(mapping, ["first", "second"]) == {"first": 1, "second": 2}
    assert mapping == {"keep": 3}

    with pytest.raises(KeyError):
        remove_entries(mapping, ["keep", "missing"])

    assert mapping == {"keep": 3}


def test_remove_entries_ignores_duplicate_requested_keys():
    mapping = {"remove": 1, "keep": 2}

    assert remove_entries(mapping, ["remove", "remove"]) == {"remove": 1}
    assert mapping == {"keep": 2}


def test_strict_json_rejects_nonstandard_constants():
    with pytest.raises(ValueError, match="invalid JSON constant"):
        parse_json("NaN", strict=True)
    with pytest.raises(ValueError, match="invalid JSON constant"):
        parse_json("Infinity", strict=True)


def test_strict_json_serialization_rejects_nonstandard_constants():
    with pytest.raises(ValueError):
        serialize_json(float("nan"), strict=True)


def test_json_lines_round_trip_and_ignore_blank_lines():
    values = [{"id": 1}, [2], None]
    content = serialize_json_lines(values)

    assert content.endswith("\n")
    assert parse_json_lines("\n" + content + "\n") == values
    assert serialize_json_lines([]) == ""


def test_json_lines_split_only_on_newlines():
    content = '{"a": "x\u2028y"}\r\n{"b": 2}\n'

    assert parse_json_lines(content) == [{"a": "x\u2028y"}, {"b": 2}]
    assert parse_json_lines(content.encode()) == [{"a": "x\u2028y"}, {"b": 2}]


def test_json_pointer_get_decodes_escaped_tokens_and_indexes_arrays():
    document = {"a/b": {"~key": ["zero", "one"]}}

    assert get_pointer(document, "/a~1b/~0key/1") == "one"
    assert get_pointer(document, "") == document


def test_json_pointer_set_and_add_update_objects_and_arrays():
    document = {"items": ["a", "c"], "config": {"enabled": False}}

    set_pointer(document, "/config/enabled", True)
    add_pointer(document, "/config/name", "Auctor")
    add_pointer(document, "/items/1", "b")
    add_pointer(document, "/items/-", "d")

    assert document == {
        "items": ["a", "b", "c", "d"],
        "config": {"enabled": True, "name": "Auctor"},
    }


def test_json_pointer_remove_returns_removed_value():
    document = {"items": ["a", "b"], "remove": True}

    assert remove_pointer(document, "/items/0") == "a"
    assert remove_pointer(document, "/remove") is True
    assert document == {"items": ["b"]}


@pytest.mark.parametrize("pointer", ["invalid", "/items/01", "/items/-"])
def test_json_pointer_rejects_invalid_paths(pointer):
    with pytest.raises((ValueError, KeyError, IndexError)):
        get_pointer({"items": [1]}, pointer)


def test_json_pointer_rejects_invalid_escape():
    with pytest.raises(ValueError, match="escape"):
        get_pointer({"a": 1}, "/~2")


def test_json_pointer_root_edits_return_replacement_and_root_remove_fails():
    replacement = {"new": True}

    assert set_pointer({"old": True}, "", replacement) is replacement
    assert add_pointer({"old": True}, "", replacement) is replacement
    with pytest.raises(ValueError, match="root"):
        remove_pointer(replacement, "")


def test_merge_patch_returns_patched_copy_and_replaces_arrays():
    original = {"name": "old", "nested": {"keep": 1, "remove": 2}, "items": [1, 2]}
    patch = {"name": "new", "nested": {"remove": None, "added": 3}, "items": [3]}

    result = merge_patch(original, patch)

    assert result == {"name": "new", "nested": {"keep": 1, "added": 3}, "items": [3]}
    assert original == {"name": "old", "nested": {"keep": 1, "remove": 2}, "items": [1, 2]}
    assert merge_patch({"key": 1}, None) is None


def test_json_object_editing_workflow_round_trips_serialized_result():
    document = parse_json('{"name":"draft","settings":{"enabled":false},"tags":["old"]}')

    assert get_pair(document, "name") == ("name", "draft")
    set_value(document, "name", "release")
    set_key(document, "settings", "preferences")
    add_entry(document, "version", 2)
    add_entries(document, {"owner": "Auctor", "active": True})
    set_pointer(document, "/preferences/enabled", True)
    add_pointer(document, "/tags/-", "stable")
    assert remove_entries(document, ["active", "active"]) == {"active": True}

    restored = parse_json(serialize_json(document, sort_keys=True))

    assert restored == {
        "name": "release",
        "preferences": {"enabled": True},
        "tags": ["old", "stable"],
        "version": 2,
        "owner": "Auctor",
    }


def test_partial_update_then_nested_edits_preserve_unmentioned_data():
    original = parse_json(
        '{"profile":{"name":"Ada","theme":"light"},"items":[{"id":1},{"id":2}]}'
    )
    updated = merge_patch(original, {"profile": {"theme": "dark"}, "obsolete": None})
    set_pointer(updated, "/items/1/id", 3)
    add_pointer(updated, "/items/1", {"id": 2})
    removed = remove_pointer(updated, "/profile/name")

    assert removed == "Ada"
    assert parse_json(serialize_json(updated)) == {
        "profile": {"theme": "dark"},
        "items": [{"id": 1}, {"id": 2}, {"id": 3}],
    }
    assert original["profile"] == {"name": "Ada", "theme": "light"}


def test_json_lines_record_workflow_edits_and_re_emits_multiple_records():
    records = parse_json_lines(
        '{"id":1,"status":"new"}\n\n{"id":2,"status":"new"}\n',
        strict=True,
    )
    for record in records:
        set_value(record, "status", "processed")
        add_entry(record, "source", "import")

    output = serialize_json_lines(records, strict=True)

    assert parse_json_lines(output, strict=True) == [
        {"id": 1, "status": "processed", "source": "import"},
        {"id": 2, "status": "processed", "source": "import"},
    ]
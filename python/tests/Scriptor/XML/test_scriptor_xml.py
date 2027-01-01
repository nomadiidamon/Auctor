import json

import pytest

from Auctor.Scriptor import FormatDetectionError, UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content, detect_fence_format, find_fences
from Auctor.Scriptor.XML import TAGS, looks_like, parse_xml, serialize_xml

FORMAT = FenceFormat.XML
CODE = (FenceFormat.PYTHON, FenceFormat.CPP, FenceFormat.LUA)


def test_tag_set():
    assert TAGS == {"xml"}


@pytest.mark.parametrize("tag", [*sorted(TAGS), "XML"])
def test_fence_tags(tag):
    (fence,) = find_fences(f"```{tag}\nanything\n```\n")
    assert detect_fence_format(fence) is FORMAT


@pytest.mark.parametrize(
    "content",
    ["<a><b>1</b></a>", '<?xml version="1.0" encoding="UTF-8"?>\n<a x="1"/>\n', "  <a/>\n"],
)
def test_detected_by_content(content):
    assert looks_like(content)
    assert detect_fence_format(content) is FORMAT


@pytest.mark.parametrize("content", ["<a>unclosed", "<!DOCTYPE a><a/>", "plain", "", "a < b"])
def test_not_detected(content):
    assert not looks_like(content)
    assert detect_fence_format(content) is not FORMAT


def test_basic_mapping():
    assert parse_xml("<a><b>1</b><c>x</c></a>") == {"a": {"b": "1", "c": "x"}}


def test_attributes_text_and_repeats():
    assert parse_xml('<a id="7"><i>1</i><i>2</i>hello</a>') == {"a": {"@id": "7", "#text": "hello", "i": ["1", "2"]}}


def test_empty_and_whitespace_elements():
    assert parse_xml("<a><b/><c>  </c></a>") == {"a": {"b": None, "c": None}}


def test_comments_and_declaration_ignored():
    assert parse_xml('<?xml version="1.0" encoding="utf-8"?><a><!-- c --><b>1</b></a>') == {"a": {"b": "1"}}


def test_serialization_layout():
    out = serialize_xml({"a": {"@id": 7, "b": [1, 2], "c": None, "d": True, "#text": "t"}})
    assert out == '<a id="7">t<b>1</b>\n  <b>2</b>\n  <c />\n  <d>true</d>\n</a>\n'


def test_escaping_round_trip():
    data = {"a": {"b": 'x < y & "z"', "@q": "a&b"}}
    assert parse_xml(serialize_xml(data)) == data


def test_wraps_non_single_root():
    assert serialize_xml({"a": 1, "b": 2}) == "<root>\n  <a>1</a>\n  <b>2</b>\n</root>\n"
    assert serialize_xml([1, 2]) == "<root>\n  <item>1</item>\n  <item>2</item>\n</root>\n"
    assert serialize_xml({"a": [1, 2]}) == "<root>\n  <a>1</a>\n  <a>2</a>\n</root>\n"
    assert serialize_xml("hi") == "<root>hi</root>\n"


@pytest.mark.parametrize(
    "data",
    [{"a b": 1}, {"a": {"b c": 1}}, {"a": {"@bad name": 1}}, {"a": {"b": [[1]]}}, {"a": {"b": object()}}],
)
def test_rejects_invalid_names_nested_lists_and_non_scalars(data):
    with pytest.raises(UnsupportedOperationError):
        serialize_xml(data)


@pytest.mark.parametrize(
    "content",
    ['<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>', "<!doctype a><a/>", '<!ENTITY x "y"><a/>'],
)
def test_rejects_doctype_and_entities(content):
    with pytest.raises(ValueError):
        parse_xml(content)


def test_invalid_xml_rejected():
    with pytest.raises(ValueError):
        convert_content("<a><b></a>", FenceFormat.JSON, source=FORMAT)


def test_rejects_characters_xml_cannot_represent():
    with pytest.raises(UnsupportedOperationError):
        serialize_xml({"a": "x\x01y"})
    with pytest.raises(UnsupportedOperationError):
        serialize_xml({"a": {"@q": "x\x00"}})


def test_dates_serialize_as_iso_text():
    import datetime

    assert serialize_xml({"a": datetime.date(2024, 1, 2)}) == "<a>2024-01-02</a>\n"


def test_json_conversions():
    out = convert_content('{"cfg": {"@v": 1, "k": "x"}}', FORMAT)
    assert out == '<cfg v="1">\n  <k>x</k>\n</cfg>\n'
    assert json.loads(convert_content(out, FenceFormat.JSON, source=FORMAT)) == {"cfg": {"@v": "1", "k": "x"}}


def test_untyped_values_are_strings():
    xml = convert_content('{"a": {"n": 1, "b": true}}', FORMAT)
    assert json.loads(convert_content(xml, FenceFormat.JSON, source=FORMAT)) == {"a": {"n": "1", "b": "true"}}


def test_single_item_list_collapses_untyped():
    xml = convert_content('{"a": {"i": [1]}}', FORMAT)
    assert json.loads(convert_content(xml, FenceFormat.JSON, source=FORMAT)) == {"a": {"i": "1"}}


def test_typed_round_trip():
    data = {
        "cfg": {
            "@v": 1,
            "n": 3,
            "f": 1.5,
            "b": False,
            "z": None,
            "s": "int:5",
            "e": "",
            "m": "a\nb",
            "u": "caf\u00e9",
            "l": ["x", 2, True],
        }
    }
    text = convert_content(json.dumps(data), FORMAT, typed=True)
    assert json.loads(convert_content(text, FenceFormat.JSON, source=FORMAT, typed=True)) == data


def test_typed_markers_visible():
    text = convert_content('{"a": {"n": 1, "z": null, "s": "plain"}}', FORMAT, typed=True)
    assert text == "<a>\n  <n>int:1</n>\n  <z>null:</z>\n  <s>plain</s>\n</a>\n"


def test_to_and_from_ini_env_jsonl():
    xml = "<a><b>1</b></a>"
    assert convert_content(xml, FenceFormat.INI, source=FORMAT) == "[a]\nb = 1\n"
    assert convert_content(xml, FenceFormat.ENV, source=FORMAT) == "a__b=1\n"
    assert convert_content("[s]\nk = v\n", FORMAT) == "<s>\n  <k>v</k>\n</s>\n"
    assert convert_content("A=1\nB=x\n", FORMAT, source=FenceFormat.ENV) == "<root>\n  <A>1</A>\n  <B>x</B>\n</root>\n"


def test_to_text_verbatim_and_text_source_detection():
    assert convert_content("a b\n", FenceFormat.TEXT, source=FORMAT) == "a b\n"
    assert json.loads(convert_content("<a>1</a>", FenceFormat.JSON, source=FenceFormat.TEXT)) == {"a": "1"}
    with pytest.raises(FormatDetectionError):
        convert_content("plain words\n", FORMAT, source=FenceFormat.TEXT)


@pytest.mark.parametrize("code", CODE)
def test_never_translated_to_or_from_code(code):
    with pytest.raises(UnsupportedOperationError):
        convert_content("<a/>", code, source=FORMAT)
    with pytest.raises(UnsupportedOperationError):
        convert_content("x", FORMAT, source=code)

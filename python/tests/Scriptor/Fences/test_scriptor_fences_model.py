import pytest

from Auctor.Scriptor import FormatDetectionError
from Auctor.Scriptor.Fences import (
    FenceFormat,
    convert_content,
    convert_fence,
    convert_fences,
    detect_fence_format,
    find_fences,
)

DOC = 'intro\n\n```json\n{"a": {"b": 1}}\n```\n\ntext\n'

# One tag per format is enough here; each language directory covers its own tags.
TAG_TABLE = [
    ("json", FenceFormat.JSON),
    ("jsonl", FenceFormat.JSON_LINES),
    ("ndjson", FenceFormat.JSON_LINES),
    ("ini", FenceFormat.INI),
    ("cfg", FenceFormat.INI),
    ("env", FenceFormat.ENV),
    ("dotenv", FenceFormat.ENV),
    ("text", FenceFormat.TEXT),
    ("txt", FenceFormat.TEXT),
    ("plain", FenceFormat.TEXT),
    ("plaintext", FenceFormat.TEXT),
]


@pytest.mark.parametrize(("tag", "expected"), TAG_TABLE)
def test_language_tags(tag, expected):
    (fence,) = find_fences(f"```{tag}\nanything\n```\n")
    assert detect_fence_format(fence) is expected


def test_tags_are_case_insensitive():
    (fence,) = find_fences("```JSON\n{}\n```\n")
    assert detect_fence_format(fence) is FenceFormat.JSON


def test_find_fences_and_detect_by_tag():
    (fence,) = find_fences(DOC)
    assert fence.language == "json"
    assert fence.content == '{"a": {"b": 1}}\n'
    assert DOC[fence.start : fence.end].startswith("```json")
    assert detect_fence_format(fence) is FenceFormat.JSON


def test_unclosed_and_indented_fence():
    (fence,) = find_fences("  ~~~env\n  A=1\n")
    assert not fence.closed
    assert fence.content == "A=1\n"
    assert detect_fence_format(fence) is FenceFormat.ENV


def test_tilde_fence_and_longer_fence_for_embedded_markers():
    (fence,) = find_fences("~~~text\nplain\n~~~\n")
    longer = fence.with_content("has ~~~ inside\n")
    assert longer.length == 4
    assert find_fences(longer.render())[0].content == "has ~~~ inside\n"


def test_crlf_documents():
    doc = "```text\r\nline\r\n```\r\n"
    (fence,) = find_fences(doc)
    assert fence.content == "line\r\n"
    assert fence.render() == doc


def test_only_cr_and_lf_end_lines():
    doc = "```text\na\x0cb\u2028c\n```\n"
    (fence,) = find_fences(doc)
    assert fence.content == "a\x0cb\u2028c\n"
    assert fence.render() == doc


def test_fence_info_suffix_preserved_and_language_replaced():
    doc = '```json title="a.json"\n{"a": 1}\n```\n'
    assert convert_fences(doc, FenceFormat.INI) == '```ini title="a.json"\n[DEFAULT]\na = 1\n```\n'


def test_convert_fence_updates_language_tag():
    (fence,) = find_fences("```json\n{}\n```\n")
    assert convert_fence(fence, FenceFormat.TEXT).info == "text"


def test_multiple_fences_mixed_and_untouched():
    doc = '```json\n{"a": 1}\n```\n```\nmystery words\n```\n```ini\n[s]\nk = v\n```\n```lua\nlocal x = 1\n```\n'
    assert convert_fences(doc, FenceFormat.TEXT) == (
        '```text\n{"a": 1}\n```\n```\nmystery words\n```\n```text\n[s]\nk = v\n```\n```text\nlocal x = 1\n```\n'
    )


def test_tag_overrides_content():
    (fence,) = find_fences("```lua\nimport os\n```\n")
    assert detect_fence_format(fence) is FenceFormat.LUA


def test_data_wins_over_code_in_detection():
    assert detect_fence_format('{"a": 1}') is FenceFormat.JSON
    assert detect_fence_format("[s]\nk = v\n") is FenceFormat.INI


def test_jsonl_detected_by_content():
    assert detect_fence_format('{"a": 1}\n{"a": 2}\n') is FenceFormat.JSON_LINES


def test_json_with_non_finite_constants_is_still_json():
    assert detect_fence_format('{"a": Infinity, "b": [NaN]}') is FenceFormat.JSON


@pytest.mark.parametrize("content", ["K=v\n", "plain words\n", "", "#include <a>\nimport os\n"])
def test_detection_never_guesses(content):
    assert detect_fence_format(content) is None


@pytest.mark.parametrize("source", [fmt for fmt in FenceFormat if fmt is not FenceFormat.TEXT])
def test_everything_converts_to_text_verbatim(source):
    assert convert_content("a b\n", FenceFormat.TEXT, source=source) == "a b\n"


def test_text_source_detects_underlying_data():
    assert (
        convert_content("[s]\nk = v\n", FenceFormat.JSON, source=FenceFormat.TEXT)
        == '{\n  "s": {\n    "k": "v"\n  }\n}\n'
    )
    with pytest.raises(FormatDetectionError):
        convert_content("plain words\n", FenceFormat.JSON, source=FenceFormat.TEXT)


def test_undetectable_source_raises():
    with pytest.raises(FormatDetectionError):
        convert_content("K=v\n", FenceFormat.JSON)

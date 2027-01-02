import pytest

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import (
    FenceFormat,
    convert_content,
    convert_fence,
    convert_fences,
    detect_fence_format,
    find_fences,
)
from Auctor.Scriptor.Lua import TAGS, looks_like

FORMAT = FenceFormat.LUA
SAMPLE = "local t = {1, 2}\n\nfunction t.sum()\n\treturn 3\nend\n"
OTHERS = [fmt for fmt in FenceFormat if fmt not in (FORMAT, FenceFormat.TEXT)]


def test_tag_set():
    assert TAGS == {"lua"}


@pytest.mark.parametrize("tag", [*sorted(TAGS), "Lua", "LUA"])
def test_fence_tags(tag):
    (fence,) = find_fences(f"```{tag}\nanything\n```\n")
    assert detect_fence_format(fence) is FORMAT


@pytest.mark.parametrize(
    "content",
    [
        "local x = 1\n",
        "local function f() end\n",
        "function f() end\n",
        "function M.f(a) return a end\n",
        "function M:method() end\n",
        "local json = require('json')\n",
        'require "mod"\n',
        SAMPLE,
    ],
)
def test_looks_like_and_detection(content):
    assert looks_like(content)
    assert detect_fence_format(content) is FORMAT


@pytest.mark.parametrize("content", ["x = 1\n", "-- comment only\n", "print('hi')\n", "", "return {1, 2}\n"])
def test_not_lua(content):
    assert not looks_like(content)
    assert detect_fence_format(content) is not FORMAT


def test_to_text_and_back():
    assert convert_content(SAMPLE, FenceFormat.TEXT, source=FORMAT) == SAMPLE
    assert convert_content(SAMPLE, FORMAT, source=FenceFormat.TEXT) == SAMPLE


def test_same_format_is_identity():
    assert convert_content(SAMPLE, FORMAT, source=FORMAT) == SAMPLE


def test_document_round_trip():
    doc = f"before\n\n```lua\n{SAMPLE}```\n\nafter\n"
    as_text = convert_fences(doc, FenceFormat.TEXT)
    assert as_text == f"before\n\n```text\n{SAMPLE}```\n\nafter\n"
    (fence,) = find_fences(as_text)
    assert convert_fence(fence, FORMAT, source=FenceFormat.TEXT).render() == f"```lua\n{SAMPLE}```\n"


@pytest.mark.parametrize("target", OTHERS)
def test_never_translated_to_other_formats(target):
    with pytest.raises(UnsupportedOperationError):
        convert_content(SAMPLE, target, source=FORMAT)


@pytest.mark.parametrize("source", OTHERS)
def test_other_formats_never_translated_to_lua(source):
    with pytest.raises(UnsupportedOperationError):
        convert_content("a=1\n", FORMAT, source=source)

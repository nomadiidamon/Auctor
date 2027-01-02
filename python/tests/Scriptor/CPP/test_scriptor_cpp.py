import pytest

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.CPP import TAGS, looks_like
from Auctor.Scriptor.Fences import (
    FenceFormat,
    convert_content,
    convert_fence,
    convert_fences,
    detect_fence_format,
    find_fences,
)

FORMAT = FenceFormat.CPP
SAMPLE = "#include <vector>\n\nint main() {\n\tstd::vector<int> v;\n\treturn 0;\n}\n"
OTHERS = [fmt for fmt in FenceFormat if fmt not in (FORMAT, FenceFormat.TEXT)]


def test_tag_set_covers_source_header_and_template_files():
    assert TAGS == {"cpp", "c++", "cc", "cxx", "hpp", "hxx", "hh", "h", "tpp", "ipp"}


@pytest.mark.parametrize("tag", [*sorted(TAGS), "CPP", "C++"])
def test_fence_tags(tag):
    (fence,) = find_fences(f"```{tag}\nint x;\n```\n")
    assert detect_fence_format(fence) is FORMAT


@pytest.mark.parametrize(
    "content",
    [
        "#include <vector>\n",
        '#include "local.h"\n',
        "#pragma once\nclass A {};\n",
        "class A {\npublic:\n\tint x;\n};\n",
        "constexpr int x = 1;\n",
        "void* p = nullptr;\n",
        "namespace a { int x; }\n",
        "using namespace std;\n",
        "template <typename T> T f(T v);\n",
        "std::string s;\n",
        SAMPLE,
    ],
)
def test_looks_like_and_detection(content):
    assert looks_like(content)
    assert detect_fence_format(content) is FORMAT


@pytest.mark.parametrize("content", ["int x;\n", "x = 1\n", "// comment\n", "", "#define X 1\n"])
def test_not_cpp(content):
    assert not looks_like(content)
    assert detect_fence_format(content) is not FORMAT


def test_to_text_and_back():
    assert convert_content(SAMPLE, FenceFormat.TEXT, source=FORMAT) == SAMPLE
    assert convert_content(SAMPLE, FORMAT, source=FenceFormat.TEXT) == SAMPLE


def test_same_format_is_identity():
    assert convert_content(SAMPLE, FORMAT, source=FORMAT) == SAMPLE


@pytest.mark.parametrize("tag", ["h", "hpp", "cpp"])
def test_header_and_source_tags_become_text_and_keep_content(tag):
    doc = f"```{tag}\n{SAMPLE}```\n"
    assert convert_fences(doc, FenceFormat.TEXT) == f"```text\n{SAMPLE}```\n"


def test_document_round_trip():
    doc = f"before\n\n```cpp\n{SAMPLE}```\n\nafter\n"
    as_text = convert_fences(doc, FenceFormat.TEXT)
    (fence,) = find_fences(as_text)
    assert convert_fence(fence, FORMAT, source=FenceFormat.TEXT).render() == f"```cpp\n{SAMPLE}```\n"


def test_braces_and_hashes_survive_fence_rendering():
    (fence,) = find_fences(f"```cpp\n{SAMPLE}```\n")
    assert fence.content == SAMPLE


@pytest.mark.parametrize("target", OTHERS)
def test_never_translated_to_other_formats(target):
    with pytest.raises(UnsupportedOperationError):
        convert_content(SAMPLE, target, source=FORMAT)


@pytest.mark.parametrize("source", OTHERS)
def test_other_formats_never_translated_to_cpp(source):
    with pytest.raises(UnsupportedOperationError):
        convert_content("a=1\n", FORMAT, source=source)

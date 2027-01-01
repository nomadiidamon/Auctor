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
from Auctor.Scriptor.Python import TAGS, looks_like

FORMAT = FenceFormat.PYTHON
SAMPLE = "import os\n\n\ndef main():\n\treturn os.getcwd()\n"
OTHERS = [fmt for fmt in FenceFormat if fmt not in (FORMAT, FenceFormat.TEXT)]


def test_tag_set():
    assert TAGS == {"python", "py", "python3"}


@pytest.mark.parametrize("tag", [*sorted(TAGS), "PY", "Python"])
def test_fence_tags(tag):
    (fence,) = find_fences(f"```{tag}\nanything\n```\n")
    assert detect_fence_format(fence) is FORMAT


@pytest.mark.parametrize(
    "content",
    [
        "import os\n",
        "from os import path\n",
        "def f():\n\tpass\n",
        "async def f():\n\tpass\n",
        "class A:\n\tpass\n",
        SAMPLE,
    ],
)
def test_looks_like_and_detection(content):
    assert looks_like(content)
    assert detect_fence_format(content) is FORMAT


@pytest.mark.parametrize(
    "content",
    ["x = 1\n", "print('hi')\n", '{"a": 1}', "def broken(:\n", "", "import (\n"],
)
def test_not_python(content):
    assert not looks_like(content)
    assert detect_fence_format(content) is not FORMAT


def test_to_text_and_back():
    assert convert_content(SAMPLE, FenceFormat.TEXT, source=FORMAT) == SAMPLE
    assert convert_content(SAMPLE, FORMAT, source=FenceFormat.TEXT) == SAMPLE


def test_same_format_is_identity():
    assert convert_content(SAMPLE, FORMAT, source=FORMAT) == SAMPLE


def test_document_round_trip():
    doc = f"before\n\n```python\n{SAMPLE}```\n\nafter\n"
    as_text = convert_fences(doc, FenceFormat.TEXT)
    assert as_text == f"before\n\n```text\n{SAMPLE}```\n\nafter\n"
    (fence,) = find_fences(as_text)
    assert convert_fence(fence, FORMAT, source=FenceFormat.TEXT).render() == f"```python\n{SAMPLE}```\n"


def test_crlf_content_preserved():
    doc = "```py\r\nimport os\r\n```\r\n"
    (fence,) = find_fences(doc)
    assert fence.content == "import os\r\n"
    assert fence.render() == doc


@pytest.mark.parametrize("target", OTHERS)
def test_never_translated_to_other_formats(target):
    with pytest.raises(UnsupportedOperationError):
        convert_content(SAMPLE, target, source=FORMAT)


@pytest.mark.parametrize("source", OTHERS)
def test_other_formats_never_translated_to_python(source):
    with pytest.raises(UnsupportedOperationError):
        convert_content("a=1\n", FORMAT, source=source)

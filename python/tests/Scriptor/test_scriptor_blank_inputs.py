import pytest

from Auctor.Scriptor import FormatDetectionError
from Auctor.Scriptor.Config import ENV, INI, add_entry, get_value, remove_entry, set_value
from Auctor.Scriptor.Config import JSON as ConfigJSON
from Auctor.Scriptor.Fences import convert_content, convert_fences, find_fences
from Auctor.Scriptor.JSON import parse_json, parse_json_lines
from Auctor.Scriptor.Lines import LineReader
from Auctor.Scriptor.Parsing import detect_format
from Auctor.Scriptor.XML import looks_like as xml_looks_like
from Auctor.Scriptor.XML import parse_xml

BLANKS = ["", " ", "\n", "\t\r\n ", "\r"]


@pytest.mark.parametrize("blank", BLANKS)
def test_blank_content_parses_or_fails_cleanly(blank):
    with pytest.raises(ValueError):
        parse_json(blank)
    with pytest.raises(ValueError):
        parse_xml(blank)
    assert parse_json_lines(blank) == []
    assert xml_looks_like(blank) is False


@pytest.mark.parametrize("blank", BLANKS)
def test_blank_content_is_never_detected_as_a_format(blank):
    detection = detect_format(blank)

    assert detection.format is None
    assert detection.candidates == ()
    with pytest.raises(FormatDetectionError):
        get_value(blank, "k")
    with pytest.raises(FormatDetectionError):
        convert_content(blank, "json")


@pytest.mark.parametrize("blank", BLANKS)
def test_blank_content_with_an_ini_or_env_hint(blank):
    for module_hint, extra in (("ini", {"section": "s"}), ("env", {})):
        assert get_value(blank, "k", format_hint=module_hint, **extra) is None
        with pytest.raises(KeyError):
            set_value(blank, "k", "v", format_hint=module_hint, **extra)
        with pytest.raises(KeyError):
            remove_entry(blank, "k", format_hint=module_hint, **extra)
        added = add_entry(blank, "k", "v", format_hint=module_hint, **extra)
        assert get_value(added, "k", format_hint=module_hint, **extra) == "v"


@pytest.mark.parametrize("blank", BLANKS)
def test_blank_content_with_a_json_hint_raises_value_error(blank):
    for operation in (
        lambda: get_value(blank, "k", format_hint="json"),
        lambda: set_value(blank, "k", 1, format_hint="json"),
        lambda: add_entry(blank, "k", 1, format_hint="json"),
        lambda: remove_entry(blank, "k", format_hint="json"),
    ):
        with pytest.raises(ValueError):
            operation()


@pytest.mark.parametrize("blank", BLANKS)
def test_blank_content_through_the_config_modules(blank):
    assert ENV.get_value(blank, "k") is None
    assert INI.get_value(blank, "s", "k") is None
    with pytest.raises(ValueError):
        ConfigJSON.get_value(blank, "k")


@pytest.mark.parametrize("blank", BLANKS)
def test_blank_content_through_lines_and_fences(blank):
    reader = LineReader(blank)
    lines = []
    while (line := reader.read_next_line()) is not None:
        lines.append(line)

    assert "".join(lines) == blank
    assert find_fences(blank) == []
    assert convert_fences(blank, "json") == blank


def test_blank_yaml_is_none_and_a_leading_tab_is_an_error():
    pytest.importorskip("yaml")
    from Auctor.Scriptor.YAML import parse_yaml

    assert parse_yaml("") is None
    assert parse_yaml(" ") is None
    assert parse_yaml("\n") is None
    with pytest.raises(ValueError):
        parse_yaml("\t\r\n ")


def test_a_byte_order_mark_is_not_silently_accepted_as_json():
    with pytest.raises(ValueError):
        parse_json("\ufeff{}")

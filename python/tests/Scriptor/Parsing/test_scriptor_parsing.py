import pytest

from Auctor.Scriptor import ContentFormat, DetectionStatus
from Auctor.Scriptor.Parsing import detect_format


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("settings.json", ContentFormat.JSON),
        ("settings.ini", ContentFormat.INI),
        ("settings.cfg", ContentFormat.INI),
        ("settings.conf", ContentFormat.INI),
        (".env", ContentFormat.ENV),
        (".env.local", ContentFormat.ENV),
        ("settings.env", ContentFormat.ENV),
    ],
)
def test_detect_format_recognizes_common_filenames(filename, expected):
    result = detect_format(filename=filename)

    assert result.status is DetectionStatus.DETECTED
    assert result.format is expected


def test_explicit_format_hint_overrides_filename_and_content():
    result = detect_format(
        "[section]\nname=value",
        format_hint="json",
        filename="settings.ini",
    )

    assert result.format is ContentFormat.JSON


def test_unknown_filename_falls_back_to_content_inspection():
    assert detect_format('{"enabled": true}', filename="settings.data").format is ContentFormat.JSON


@pytest.mark.parametrize("content", ['{"enabled": true}', "[1, 2]", '"text"', "42", "true", "null"])
def test_detect_format_recognizes_strict_json_content(content):
    assert detect_format(content).format is ContentFormat.JSON


def test_detect_format_recognizes_sectioned_ini_content():
    result = detect_format("[service]\nenabled = true\n")

    assert result.status is DetectionStatus.DETECTED
    assert result.format is ContentFormat.INI


@pytest.mark.parametrize("content", ["TOKEN=value", "export TOKEN=value\n", "# comment\nTOKEN=value\n"])
def test_detect_format_reports_assignment_content_as_ambiguous(content):
    result = detect_format(content)

    assert result.status is DetectionStatus.AMBIGUOUS
    assert result.candidates == (ContentFormat.INI, ContentFormat.ENV)


@pytest.mark.parametrize("content", [None, "", "  \n", "not a known format", "// jsonc comment\n{}"])
def test_detect_format_returns_unknown_when_evidence_is_insufficient(content):
    assert detect_format(content).status is DetectionStatus.UNKNOWN


def test_unknown_extension_does_not_override_content_detection():
    assert detect_format("[service]\nkey=value", filename="settings.jsonc").format is ContentFormat.INI


def test_invalid_hint_and_non_string_inputs_are_rejected():
    with pytest.raises(ValueError, match="unsupported content format"):
        detect_format("{}", format_hint="yaml")
    with pytest.raises(TypeError, match="content"):
        detect_format(b"{}")
    with pytest.raises(TypeError, match="filename"):
        detect_format(filename=object())

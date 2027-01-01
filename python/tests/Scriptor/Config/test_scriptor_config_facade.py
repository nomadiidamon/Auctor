import pytest

from Auctor.Scriptor import ContentFormat, DetectionStatus, FormatDetectionError
from Auctor.Scriptor.Config import add_entry, get_value, remove_entry, set_value


@pytest.mark.parametrize(
    ("content", "format_hint", "filename", "section", "key", "value"),
    [
        ('{"name":"draft"}', None, "settings.json", None, "name", "draft"),
        ("[service]\nmode=old\n", None, None, "service", "mode", "old"),
        ("MODE=old\n", None, ".env", None, "MODE", "old"),
    ],
)
def test_config_facade_detects_reads_edits_and_reads_back(content, format_hint, filename, section, key, value):
    kwargs = {"format_hint": format_hint, "filename": filename, "section": section}
    assert get_value(content, key, **kwargs) == value
    updated = set_value(content, key, "new", **kwargs)
    assert get_value(updated, key, **kwargs) == "new"
    updated = add_entry(updated, "added", "extra", **kwargs)
    assert get_value(updated, "added", **kwargs) == "extra"
    updated = remove_entry(updated, "added", **kwargs)
    assert get_value(updated, "added", default=None, **kwargs) is None
    assert get_value(content, key, **kwargs) == value


def test_config_facade_uses_explicit_hint_before_filename():
    content = "MODE=old\n"

    assert get_value(content, "MODE", format_hint=ContentFormat.ENV, filename="settings.json") == "old"


@pytest.mark.parametrize("content", ["MODE=old\n", "not a config format"])
def test_config_facade_raises_with_detection_for_ambiguous_or_unknown_content(content):
    with pytest.raises(FormatDetectionError) as error:
        get_value(content, "MODE")

    expected = DetectionStatus.AMBIGUOUS if content.startswith("MODE") else DetectionStatus.UNKNOWN
    assert error.value.detection.status is expected


def test_config_facade_requires_section_for_ini():
    with pytest.raises(ValueError, match="section"):
        get_value("[service]\nmode=old", "mode", format_hint=ContentFormat.INI)

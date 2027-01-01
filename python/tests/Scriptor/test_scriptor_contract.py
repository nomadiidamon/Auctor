import pytest

from Auctor.Scriptor import (
    ContentFormat,
    DetectionStatus,
    FormatDetection,
    ScriptorError,
    UnsupportedOperationError,
)


def test_format_detection_represents_detected_unknown_and_ambiguous_results():
    detected = FormatDetection(format=ContentFormat.JSON)
    unknown = FormatDetection()
    ambiguous = FormatDetection(candidates=(ContentFormat.INI, ContentFormat.ENV))

    assert detected.status is DetectionStatus.DETECTED
    assert detected.format is ContentFormat.JSON
    assert unknown.status is DetectionStatus.UNKNOWN
    assert ambiguous.status is DetectionStatus.AMBIGUOUS
    assert ambiguous.candidates == (ContentFormat.INI, ContentFormat.ENV)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"format": ContentFormat.JSON, "candidates": (ContentFormat.INI, ContentFormat.ENV)},
        {"candidates": (ContentFormat.JSON,)},
        {"candidates": (ContentFormat.JSON, ContentFormat.JSON)},
    ],
)
def test_format_detection_rejects_inconsistent_results(kwargs):
    with pytest.raises(ValueError):
        FormatDetection(**kwargs)


def test_unsupported_operation_error_is_a_scriptor_error():
    assert issubclass(UnsupportedOperationError, ScriptorError)

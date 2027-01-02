## @file python/src/Auctor/Scriptor/YAML/__init__.py
## @ingroup python_scriptor_yaml
## @brief YAML parsing and serialization for in-memory values (requires PyYAML).

"""YAML parsing and serialization for in-memory values (requires PyYAML)."""

from typing import Any

from Auctor.Scriptor import UnsupportedOperationError

## @brief YAML language tags recognized by Scriptor.
## @ingroup python_scriptor_yaml
TAGS = frozenset({"yaml", "yml"})


def _yaml() -> Any:
    try:
        import yaml
    except ImportError as error:
        raise ImportError("YAML support requires PyYAML: pip install auctor-utils[yaml]") from error
    return yaml


## @ingroup python_scriptor_yaml
def parse_yaml(content: str) -> Any:
    """Return the safe-loaded value of one YAML document, or None for empty input.

    Raise ``ImportError`` if PyYAML is unavailable and ``ValueError`` for YAML
    loader errors, including malformed or multiple documents. Other underlying
    errors propagate; no failure sentinel is returned.
    """
    yaml = _yaml()
    try:
        return yaml.safe_load(content)
    except yaml.YAMLError as error:
        raise ValueError(f"invalid YAML: {error}") from error


## @ingroup python_scriptor_yaml
def serialize_yaml(value: Any) -> str:
    """Return block-style YAML with key order preserved.

    Raise ``ImportError`` if PyYAML is unavailable and
    ``UnsupportedOperationError`` for YAML representer errors. Other underlying
    errors propagate; no failure sentinel is returned.
    """
    yaml = _yaml()
    try:
        text = yaml.safe_dump(value, sort_keys=False, allow_unicode=True, default_flow_style=False)
    except yaml.YAMLError as error:
        raise UnsupportedOperationError(f"value cannot be represented in YAML: {error}") from error
    return text.removesuffix("...\n")


## @ingroup python_scriptor_yaml
def looks_like(content: str) -> bool:
    """Return True for a non-empty YAML mapping or sequence, otherwise False.

    Return False for invalid YAML or unavailable PyYAML as well as empty or scalar
    values. Other underlying errors, including invalid input types, can propagate.
    """
    try:
        _yaml()
        value = parse_yaml(content)
    except (ImportError, ValueError):
        return False
    return isinstance(value, (dict, list)) and bool(value)


__all__ = ["TAGS", "looks_like", "parse_yaml", "serialize_yaml"]

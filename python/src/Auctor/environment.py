## @file python/src/Auctor/environment.py
## @ingroup python_environment
## @brief Declarative, namespaced environment defaults contributed by Auctor packages.

"""Declarative, namespaced environment defaults contributed by Auctor packages."""

from collections.abc import Iterable, Mapping
from types import MappingProxyType
from typing import TypeAlias

## @brief Value types allowed in Auctor environment defaults.
## @ingroup python_environment
EnvironmentValue: TypeAlias = str | int | float | bool | None


## @class EnvironmentDefaults
## @ingroup python_environment
class EnvironmentDefaults:
    """Immutable defaults declared by one Auctor package or subpackage."""

    __slots__ = ("_namespace", "_values")

    def __setattr__(self, name: str, value: object) -> None:
        if hasattr(self, name):
            raise AttributeError("environment defaults are immutable")
        object.__setattr__(self, name, value)

    ## @ingroup python_environment
    def __init__(self, namespace: str, values: Mapping[str, EnvironmentValue]) -> None:
        """Copy defaults for a dotted namespace of Python identifiers.

        Keys must be identifiers and values must be str, int, float, bool, or
        None. Invalid namespaces, mappings, keys, or values raise ValueError.
        """
        if (
            not isinstance(namespace, str)
            or not namespace
            or any(not part.isidentifier() for part in namespace.split("."))
        ):
            raise ValueError("namespace must be a non-empty dotted name")
        if not isinstance(values, Mapping):
            raise ValueError("values must be a mapping")

        copied: dict[str, EnvironmentValue] = {}
        for key, value in values.items():
            if not isinstance(key, str) or not key.isidentifier():
                raise ValueError("default keys must be non-empty, undotted strings")
            if not isinstance(value, (str, int, float, bool, type(None))):
                raise ValueError(f"default value for {key!r} must be a scalar")
            copied[key] = value

        self._namespace = namespace
        self._values = MappingProxyType(copied)

    ## @brief Return the package namespace for these defaults.
    ## @ingroup python_environment
    @property
    def namespace(self) -> str:
        """Return the namespace used to qualify these defaults."""
        return self._namespace

    ## @brief Return the immutable values declared by this provider.
    ## @ingroup python_environment
    @property
    def values(self) -> Mapping[str, EnvironmentValue]:
        """Return the read-only copy of the declared defaults."""
        return self._values

    ## @brief Return values keyed by their fully qualified names.
    ## @ingroup python_environment
    def qualified_values(self) -> Mapping[str, EnvironmentValue]:
        """Return a read-only mapping with namespace-qualified keys."""
        return MappingProxyType(
            {f"{self._namespace}.{key}": value for key, value in self._values.items()}
        )

    ## @brief Combine package defaults into one namespaced mapping.
    ## @ingroup python_environment
    @classmethod
    def aggregate(
        cls, providers: Iterable["EnvironmentDefaults"]
    ) -> Mapping[str, EnvironmentValue]:
        """Combine providers into a read-only mapping of qualified defaults.

        Return a read-only mapping. Raise `TypeError` for a non-provider and
        `ValueError` for duplicate qualified keys.
        """
        result: dict[str, EnvironmentValue] = {}
        for provider in providers:
            if not isinstance(provider, EnvironmentDefaults):
                raise TypeError("providers must contain EnvironmentDefaults instances")
            for key, value in provider.qualified_values().items():
                if key in result:
                    raise ValueError(f"duplicate environment default: {key}")
                result[key] = value
        return MappingProxyType(result)

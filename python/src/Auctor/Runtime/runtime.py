## @file python/src/Auctor/Runtime/runtime.py
## @ingroup python_runtime
## @brief Runtime lifecycle and Auctor-owned environment settings.

"""Runtime lifecycle and Auctor-owned environment settings."""

import threading
from collections.abc import Callable, Iterable, Mapping
from types import MappingProxyType

from Auctor.environment import EnvironmentDefaults, EnvironmentValue


def _default_providers() -> tuple[Callable[[], EnvironmentDefaults], ...]:
    from Auctor.Carmen.Cicero import CiceroEnvironmentDefaults
    from Auctor.Carmen.Herodotus import HerodotusEnvironmentDefaults
    from Auctor.Carmen.Ovid import OvidEnvironmentDefaults
    from Auctor.Stylus.TTY import TTYEnvironmentDefaults

    return (
        CiceroEnvironmentDefaults,
        HerodotusEnvironmentDefaults,
        OvidEnvironmentDefaults,
        TTYEnvironmentDefaults,
    )


def _validate_overrides(values: Mapping[str, EnvironmentValue]) -> dict[str, EnvironmentValue]:
    if not isinstance(values, Mapping):
        raise ValueError("environment overrides must be a mapping")
    result: dict[str, EnvironmentValue] = {}
    for key, value in values.items():
        if not isinstance(key, str) or key.count(".") < 1 or any(not part for part in key.split(".")):
            raise ValueError("environment override keys must be non-empty dotted names")
        if not isinstance(value, (str, int, float, bool, type(None))):
            raise ValueError(f"environment override for {key!r} must be a scalar")
        result[key] = value
    return result


## @class Runtime
## @ingroup python_runtime
class Runtime:
    """Aggregate package defaults and keep user overrides in memory."""

    ## @ingroup python_runtime
    def __init__(
        self,
        providers: Iterable[Callable[[], EnvironmentDefaults]] | None = None,
    ) -> None:
        """Create an uninitialized Runtime; `None` selects the package defaults.

        A non-iterable `providers` raises TypeError. Providers are not called until
        the settings are first needed.
        """
        self._providers = tuple(providers) if providers is not None else None
        self._lock = threading.RLock()
        self._initialized = False
        self._values: dict[str, EnvironmentValue] = {}
        self._overrides: dict[str, EnvironmentValue] = {}

    ## @ingroup python_runtime
    def initialize_auctor(self, environment_overrides: Mapping[str, EnvironmentValue] | None = None) -> None:
        """Load defaults once, apply supplied overrides, and return None.

        Invalid override mappings, dotted keys, or non-scalar values raise
        ValueError. Errors raised by a defaults provider propagate to the caller;
        a provider returning the wrong type raises TypeError, and duplicate keys
        raise ValueError.
        """
        with self._lock:
            if not self._initialized:
                providers = self._providers if self._providers is not None else _default_providers()
                defaults = EnvironmentDefaults.aggregate(provider() for provider in providers)
                self._values = dict(defaults)
                self._initialized = True
            if environment_overrides is not None:
                self.update_auctor_environment(environment_overrides)

    ## @ingroup python_runtime
    def shutdown_auctor(self) -> None:
        """Clear the current mapping; the next access gathers package defaults again."""
        with self._lock:
            self._initialized = False
            self._values.clear()
            self._overrides.clear()

    ## @brief Return whether this Runtime has initialized its environment.
    ## @ingroup python_runtime
    def is_auctor_initialized(self) -> bool:
        """Return True if settings are initialized, otherwise False."""
        with self._lock:
            return self._initialized

    ## @ingroup python_runtime
    def get_auctor_environment(self, namespace: str | None = None) -> Mapping[str, EnvironmentValue]:
        """Return a read-only snapshot, initializing defaults if needed.

        A namespace filters matching keys and removes their prefix; an unknown
        namespace returns an empty mapping. Provider errors propagate.
        """
        self.initialize_auctor()
        with self._lock:
            if namespace is None:
                snapshot = dict(self._values)
            else:
                prefix = f"{namespace}."
                snapshot = {key[len(prefix) :]: value for key, value in self._values.items() if key.startswith(prefix)}
            return MappingProxyType(snapshot)

    ## @ingroup python_runtime
    def set_auctor_environment_value(self, key: str, value: EnvironmentValue) -> None:
        """Set one in-memory value and return None.

        An invalid dotted key or non-scalar value raises ValueError.
        """
        self.update_auctor_environment({key: value})

    ## @ingroup python_runtime
    def update_auctor_environment(self, values: Mapping[str, EnvironmentValue]) -> None:
        """Apply overrides over package defaults and return None.

        A non-mapping, invalid dotted key, or non-scalar value raises ValueError.
        """
        validated = _validate_overrides(values)
        self.initialize_auctor()
        with self._lock:
            self._overrides.update(validated)
            self._values.update(validated)


_runtime = Runtime()


## @brief Initialize the shared Auctor environment with optional overrides.
## @ingroup python_runtime
def initialize_auctor(
    environment_overrides: Mapping[str, EnvironmentValue] | None = None,
) -> None:
    """Initialize shared defaults and apply overrides, returning None.

    Repeated calls retain existing settings. Invalid override mappings, dotted
    keys, or non-scalar values raise ValueError.
    """
    _runtime.initialize_auctor(environment_overrides)


## @brief Clear the shared Auctor environment.
## @ingroup python_runtime
def shutdown_auctor() -> None:
    """Clear the shared settings and overrides, returning None.

    Repeated calls are safe; the next access initializes defaults again.
    """
    _runtime.shutdown_auctor()


## @brief Return whether this Runtime has initialized its environment.
## @ingroup python_runtime
def is_auctor_initialized() -> bool:
    """Return True if the shared Runtime is initialized, otherwise False."""
    return _runtime.is_auctor_initialized()


## @brief Return a snapshot of Auctor environment settings.
## @ingroup python_runtime
def get_auctor_environment(namespace: str | None = None) -> Mapping[str, EnvironmentValue]:
    """Return a read-only settings snapshot, initializing defaults if needed.

    When namespace is supplied, return matching keys without its prefix; an
    unknown namespace produces an empty mapping. Existing snapshots do not change.
    """
    return _runtime.get_auctor_environment(namespace)


## @brief Set one in-memory Auctor environment value.
## @ingroup python_runtime
def set_auctor_environment_value(key: str, value: EnvironmentValue) -> None:
    """Set one shared override and return None.

    An invalid dotted key or non-scalar value raises ValueError.
    """
    _runtime.set_auctor_environment_value(key, value)


## @brief Apply multiple in-memory Auctor environment overrides.
## @ingroup python_runtime
def update_auctor_environment(values: Mapping[str, EnvironmentValue]) -> None:
    """Apply shared overrides and return None.

    A non-mapping, invalid dotted key, or non-scalar value raises ValueError.
    """
    _runtime.update_auctor_environment(values)

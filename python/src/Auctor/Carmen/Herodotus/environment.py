## @file python/src/Auctor/Carmen/Herodotus/environment.py
## @ingroup python_herodotus
## @brief Runtime defaults contributed by Carmen.Herodotus.

from Auctor import EnvironmentDefaults


## @class HerodotusEnvironmentDefaults
## @ingroup python_herodotus
class HerodotusEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Carmen.Herodotus."""

    ## @ingroup python_herodotus
    def __init__(self) -> None:
        super().__init__("Carmen.Herodotus", {"MAX_HISTORY": 1000, "LOCK": False})

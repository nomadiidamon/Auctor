## @file python/src/Auctor/Carmen/Cicero/environment.py
## @ingroup python_cicero
## @brief Runtime defaults contributed by Carmen.Cicero.

from Auctor import EnvironmentDefaults


## @class CiceroEnvironmentDefaults
## @ingroup python_cicero
class CiceroEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Carmen.Cicero."""

    ## @ingroup python_cicero
    def __init__(self) -> None:
        super().__init__("Carmen.Cicero", {"ENCODING": "utf-8", "ERRORS": "strict"})

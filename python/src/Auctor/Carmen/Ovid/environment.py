## @file python/src/Auctor/Carmen/Ovid/environment.py
## @ingroup python_ovid
## @brief Runtime defaults contributed by Carmen.Ovid.

from Auctor import EnvironmentDefaults


## @class OvidEnvironmentDefaults
## @ingroup python_ovid
class OvidEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Carmen.Ovid."""

    ## @ingroup python_ovid
    def __init__(self) -> None:
        super().__init__(
            "Carmen.Ovid",
            {
                "ENCODING": "utf-8",
                "ERRORS": "strict",
                "ATOMIC": True,
                "CREATE_PARENTS": False,
                "LOCK": False,
                "LOCK_TIMEOUT": 5.0,
            },
        )

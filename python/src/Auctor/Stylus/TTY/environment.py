## @file python/src/Auctor/Stylus/TTY/environment.py
## @ingroup python_stylus_tty
## @brief Runtime defaults for terminal detection and color support.

from Auctor import EnvironmentDefaults


## @class TTYEnvironmentDefaults
## @ingroup python_stylus_tty
class TTYEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Stylus.TTY."""

    ## @ingroup python_stylus_tty
    def __init__(self) -> None:
        super().__init__(
            "Stylus.TTY",
            {
                "FORCE_COLOR": False,
                "NO_COLOR": False,
                "TERM": "",
            },
        )

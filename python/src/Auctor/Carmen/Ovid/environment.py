from Auctor import EnvironmentDefaults


class OvidEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Carmen.Ovid."""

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

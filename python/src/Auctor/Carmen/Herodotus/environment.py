from Auctor import EnvironmentDefaults


class HerodotusEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Carmen.Herodotus."""

    def __init__(self) -> None:
        super().__init__("Carmen.Herodotus", {"MAX_HISTORY": 1000, "LOCK": False})

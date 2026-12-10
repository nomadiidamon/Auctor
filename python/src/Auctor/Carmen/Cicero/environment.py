from Auctor import EnvironmentDefaults


class CiceroEnvironmentDefaults(EnvironmentDefaults):
    """Default settings contributed by Carmen.Cicero."""

    def __init__(self) -> None:
        super().__init__("Carmen.Cicero", {"ENCODING": "utf-8", "ERRORS": "strict"})

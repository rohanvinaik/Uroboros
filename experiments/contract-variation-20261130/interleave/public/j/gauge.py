class GaugeNotebook:
    def __init__(self):
        pass

    def dial(self, reading: int) -> None:
        raise NotImplementedError

    def read_card(self) -> int:
        raise NotImplementedError

    def shown(self) -> int:
        raise NotImplementedError

    def saved(self) -> int:
        raise NotImplementedError

class PrintRollCounter:
    def __init__(self):
        pass

    def printed(self) -> None:
        raise NotImplementedError

    def switch_roll(self) -> int:
        raise NotImplementedError

    def total(self) -> int:
        raise NotImplementedError

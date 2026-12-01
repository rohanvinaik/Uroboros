class EnamelProof:
    def __init__(self):
        pass

    def mark(self, plate: str, color: str) -> bool:
        raise NotImplementedError

    def color(self, plate: str) -> str | None:
        raise NotImplementedError

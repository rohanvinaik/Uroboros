class ClaimTickets:
    def __init__(self) -> None:
        raise NotImplementedError

    def issue(self, label: str, value: int) -> None:
        raise NotImplementedError

    def collect(self, label: str) -> int | None:
        raise NotImplementedError

    def pending(self, label: str) -> bool:
        raise NotImplementedError

class Receiver:

    def read(self, slot: int) -> object:
        if slot == 0:
            return True
        raise LookupError()

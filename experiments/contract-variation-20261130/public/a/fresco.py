class FrescoStencil:
    def __init__(self):
        pass

    def attach(self, tile: str) -> bool:
        raise NotImplementedError

    def attached(self, tile: str) -> bool:
        raise NotImplementedError

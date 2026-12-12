import logging
import rgbmatrix

class Display:
    def __init__(
        self,
        output: str,
        pins: dict,
        size: tuple = (128,64)
    ):
        self.output = output
        self.pins = pins
        self.size = size
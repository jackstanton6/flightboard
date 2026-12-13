import logging
import rgbmatrix
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw

class Display:
    def __init__(
        self,
        output: str,
        pins: dict = {'sda': 2, 'scl': 3, 'default': True}, # GPIO 2, GPIO 3
        size: tuple = (128,64)
    ):
        self.output = output
        self.pins = pins
        self.size = size
        if (self.output == "ssd1306"):
            self._ssd_serial = i2c(port=1, address=0x3C)
            self._ssd_device = ssd1306(self._ssd_serial, width=128, height=64)
            self._buffer = Image.new("1", size, "black")
            self._draw = ImageDraw.Draw(self._buffer)
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")

    def clear(self):
        if (self.output == "terminal"): print("\033c", end="", flush=True)
        elif (self.output == "ssd1306"): 
            self._draw.rectangle([(0, 0), self.size], fill="black")
            self.show()
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
    
    def add_text(self, text: str, position = (0,0)):
        if (self.output == "terminal"): print("\033c", end="", flush=True)
        elif (self.output == "ssd1306"): self._draw.text(position, text, fill="white")
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
    
    def show(self):
        # not needed for terminal
        if (self.output == "ssd1306"): self._ssd_device.display(self._buffer)
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
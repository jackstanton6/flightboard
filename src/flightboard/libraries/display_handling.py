import logging
import rgbmatrix
from luma.core.interface.serial import i2c
from luma.core.render import canvas
from luma.oled.device import ssd1306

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
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")

    def clear(self):
        if (self.output == "terminal"): print("\033c", end="", flush=True)
        elif (self.output == "ssd1306"): self._ssd_device.clear()
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
    
    def add_text(self, text: str, x_location: int = 0, y_location: int = 0):
        if (self.output == "terminal"): print("\033c", end="", flush=True)
        elif (self.output == "ssd1306"): 
            with canvas(self._ssd_device) as draw: 
                draw.text((x_location, y_location), text, fill="white")
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
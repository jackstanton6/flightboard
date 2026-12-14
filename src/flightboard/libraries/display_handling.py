from requests.compat import str
import logging
import re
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
        if (self.output == "terminal"): print(text)
        elif (self.output == "ssd1306"): self._draw.text(position, text, fill="white")
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")

    @staticmethod
    def _load_bitmap(path: str) -> Image.Image:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()

        size = re.search(r'(\d+)\s*x\s*(\d+)\s*px', text)
        if size is None:
            raise ValueError(f"{path}: no 'WxHpx' size comment found")
        width, height = int(size.group(1)), int(size.group(2))

        text = re.sub(r'//.*', '', text)  # drop comments so e.g. "10x10px" isn't read as 0x10
        data = bytes(int(h, 16) for h in re.findall(r'0x([0-9a-fA-F]{2})', text))

        expected = (width + 7) // 8 * height
        if len(data) != expected:
            raise ValueError(f"{path}: got {len(data)} bytes, expected {expected} for {width}x{height}")

        return Image.frombytes('1', (width, height), data)

    def add_bytes_image(self, file: str, position = (0,0)):
        icon = self._load_bitmap(file)

        if (self.output == "terminal"):
            for y in range(icon.height):
                print("".join("█" if icon.getpixel((x, y)) else " " for x in range(icon.width)))
        elif (self.output == "ssd1306"):
            self._draw.bitmap(position, icon, fill="white")
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
    
    def show(self):
        # not needed for terminal
        if (self.output == "ssd1306"): self._ssd_device.display(self._buffer)
        elif (self.output == "hub75e"): raise NotImplementedError("HUB75E hasn't been implemented yet.")
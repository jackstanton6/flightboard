import re
import os
import math
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from requests.compat import str

FONTS = {"small": ImageFont.load("assets/fonts/4x6.pil"),
         "normal": ImageFont.load("assets/fonts/5x7.pil")}

class Display:
    def __init__(
        self,
        output: str,
        pins: dict = {'sda': 2, 'scl': 3, 'default': True}, # GPIO 2, GPIO 3
        size: tuple = (128,64),
        max_refresh: int | None = None,
        hardware_pulsing: bool = False,
        show_refresh_rate: bool = True,
        brightness: int = 25,
        pwm_bits: int = 7,
        pwm_lsb_nanoseconds: int = 100,
        pwm_dither_bits: int = 1,
        gpio_slowdown: int = 2,
        hardware_mapping: str = "regular",
        row_address_type: int = 0,
        multiplexing: int = 0,
        scan_mode: int = 0,
        led_rgb_sequence: str = "RGB",
        panel_type: str | None = None,
        inverse_colors: bool = False
    ):
        self.output = output
        self.pins = pins
        self.size = size
        if self.output == "terminal": return
        elif (self.output == "ssd1306"):
            from luma.core.interface.serial import i2c
            from luma.oled.device import ssd1306
            self._ssd_serial = i2c(port=1, address=0x3C)
            self._ssd_device = ssd1306(self._ssd_serial, width=128, height=64)
            self._buffer = Image.new("1", size, "black")
        elif (self.output == "hub75e"): 
            import rgbmatrix
            options = rgbmatrix.RGBMatrixOptions()
            options.cols = size[0]
            options.rows = size[1]

            # single matrix
            options.chain_length = 1
            options.parallel = 1
            options.hardware_mapping = hardware_mapping

            # optional, False means better performance but requires you to use sudo/root to run, True avoids sudo but may lead to worse performance
            options.disable_hardware_pulsing = not hardware_pulsing
            options.show_refresh_rate = show_refresh_rate
            
            if max_refresh is not None: options.limit_refresh_rate_hz = max_refresh

            # display settings
            options.brightness = brightness
            options.gpio_slowdown = gpio_slowdown
            options.row_address_type = row_address_type
            options.multiplexing = multiplexing
            options.scan_mode = scan_mode
            options.led_rgb_sequence = led_rgb_sequence
            options.inverse_colors = inverse_colors
            if panel_type is not None: options.panel_type = panel_type

            options.pwm_bits = pwm_bits
            options.pwm_lsb_nanoseconds = pwm_lsb_nanoseconds
            options.pwm_dither_bits = pwm_dither_bits

            # return to the original user after GPIO initialisation
            if os.geteuid() == 0 and "SUDO_UID" in os.environ:
                options.drop_priv_user = os.environ["SUDO_UID"]
                options.drop_priv_group = os.environ["SUDO_GID"]

            # initialise matrix and double buffering
            self._matrix = rgbmatrix.RGBMatrix(options=options)
            self._canvas = self._matrix.CreateFrameCanvas()
            self._buffer = Image.new("RGB", size, "black")

        self._draw = ImageDraw.Draw(self._buffer)


    def clear(self):
        if (self.output == "terminal"): print("\033c", end="", flush=True)
        elif (self.output in ("ssd1306", "hub75e")): self._draw.rectangle([(0, 0), self.size], fill="black")
    
    def add_text(self, text: str, position = (0,0), colour: str ="white", font: str = "normal"):
        if (self.output == "terminal"): print(text)
        elif (self.output == "ssd1306"): self._draw.text(position, text, fill="white")
        elif (self.output == "hub75e"): self._draw.text(position, text, fill=colour, font=FONTS[font])

    @staticmethod
    @lru_cache(maxsize=64)
    def _load_bitmap(path: str, rotation: float = 0) -> tuple[Image.Image, str]:
        with open(path, "r", encoding="utf-8") as f:
            colour = f.readline().strip()
            rows = [
                bytes(int(h, 16) for h in re.findall(r'0x([0-9a-fA-F]{2})', line))
                for line in f if line.strip()
            ]

        if not rows or not rows[0]:
            raise ValueError(f"{path}: no bitmap data found")

        width = len(rows[0]) * 8
        height = len(rows)

        if any(len(row) != len(rows[0]) for row in rows):
            raise ValueError(f"{path}: inconsistent row lengths")

        data = b''.join(rows)
        return Image.frombytes('1', (width, height), data), colour

    def add_bytes_image(self, file: str, position = (0,0), colour: str | None = None):
        icon, _colour = self._load_bitmap(file)
        colour = _colour if colour is None else colour

        if (self.output == "terminal"):
            for y in range(icon.height):
                print("".join("█" if icon.getpixel((x, y)) else " " for x in range(icon.width)))
        elif (self.output == "ssd1306"): self._draw.bitmap(position, icon, fill="white")
        elif (self.output == "hub75e"): self._draw.bitmap(position, icon, fill=colour)

    @staticmethod
    @lru_cache(maxsize=16)
    def _load_png(path: str, mode: str) -> Image.Image:
        # decode each PNG once, not every frame
        with Image.open(path) as image:
            return image.convert(mode)

    def add_png_image(self, file: str, position=(0, 0)):
        if self.output == "ssd1306":
            self._draw.bitmap(position, self._load_png(file, "1"), fill="white")
        elif self.output == "hub75e":
            self._buffer.paste(self._load_png(file, "RGB"), position)

    def add_pixel(self, position, colour: str = "white"):
        if self.output == "ssd1306": self._draw.point(position, fill="white")
        elif self.output == "hub75e": self._draw.point(position, fill=colour)

    def add_arrow(self, position, track, colour="white", size=3.5):
        """Dart-shaped arrow centred on position, pointing along track (0 = north)."""
        x, y = position
        t = math.radians(track or 0)
        shape = [(0, -size), (size * .8, size), (0, size * .4), (-size * .8, size)]
        self._draw.polygon([(x + px * math.cos(t) - py * math.sin(t),
                            y + px * math.sin(t) + py * math.cos(t)) for px, py in shape],
                        fill=colour, outline=colour)
    
    def show(self):
        # not needed for terminal
        if (self.output == "ssd1306"): self._ssd_device.display(self._buffer)
        elif (self.output == "hub75e"):
            self._canvas.SetImage(self._buffer)
            self._canvas = self._matrix.SwapOnVSync(self._canvas)
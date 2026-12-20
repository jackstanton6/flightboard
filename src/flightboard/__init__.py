import os
import logging
import argparse
import requests
import threading
import time
import json
import math
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv
from time import sleep
from importlib.metadata import version
from datetime import datetime
from .libraries.display_handling import Display
from .libraries.flight_tracking import polling_instance, calculate_distance_haversine

callsign_logging = False
FPS = 10
STALE_AFTER = 20
LEVELS = json.load(open("assets/maps.json"))

class FlightState:
    def __init__(self):
        self._lock = threading.Lock()
        self._flight = None
        self._others = []
        self._seen = 0.0

    def set(self, flight, others):
        with self._lock:
            self._flight = flight
            self._others = others
            self._seen = time.monotonic()

    def get(self):
        with self._lock:
            return self._flight, self._others, self._seen

def _int_range(lo: int, hi: int):
    def check(value: str) -> int:
        try:
            n = int(value)
        except ValueError:
            raise argparse.ArgumentTypeError(f"{value!r} is not an integer")
        if not lo <= n <= hi:
            raise argparse.ArgumentTypeError(f"{n} is outside the allowed range {lo}-{hi}")
        return n
    return check

def initialise() -> Display:
    global callsign_logging
    global FPS

    parser = argparse.ArgumentParser(description="flightboard options", formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("-o", "--output", choices=["terminal", "ssd1306", "hub75e"], default="terminal", help="Where to display flight tracking info.")
    parser.add_argument("-s", "--show-refresh-rate", action="store_true", help="Shows the refresh rate of the HUB75E screen")
    parser.add_argument("-r", "--refresh-rate", type=int, default=None, help="Cap the refresh rate of the HUB75E screen")
    parser.add_argument("-p", "--pwm-bits", type=_int_range(1, 11), default=7, help="Set the PWM bits (1-11), lower values lead to higher refresh rates but can have worse colours")
    parser.add_argument("-l", "--pwm-lsb-nanoseconds", type=int, default=100, help="Set the LSB nanoseconds, can increase performance but lower quality/colour")
    parser.add_argument("-b", "--brightness", type=_int_range(1, 100), default=25, help="Brightness as a percentage (1-100)")
    parser.add_argument("-f", "--fps", type=int, default=10, help="Frames per second to render at")
    parser.add_argument("--pwm-dither-bits", type=_int_range(0, 2), default=1, help="Time dithering of the lower PWM bits (0-2), higher values raise the refresh rate at the cost of colour precision")
    parser.add_argument("--gpio-slowdown", type=_int_range(0, 5), default=2, help="Slow down GPIO writes for faster Pis or unstable panels (0-5)")
    parser.add_argument("--hardware-mapping", choices=["regular", "regular-pi1", "adafruit-hat", "adafruit-hat-pwm", "classic", "classic-pi1"], default="regular", help="GPIO wiring layout used by the panel")
    parser.add_argument("--row-address-type", type=_int_range(0, 4), default=0, help="Row addressing scheme (0 direct, 1 AB-addressed, 2 direct row select, 3 ABC-addressed, 4 ABC shift + DE direct)")
    parser.add_argument("--multiplexing", type=_int_range(0, 18), default=0, help="Panel multiplexing type, 0 for none (see rgbmatrix docs for others)")
    parser.add_argument("--scan-mode", type=int, choices=[0, 1], default=0, help="0 for progressive, 1 for interlaced")
    parser.add_argument("--led-rgb-sequence", default="RGB", help="Colour order of the panel's LEDs, e.g. RGB, RBG, GRB")
    parser.add_argument("--panel-type", default=None, help="Panel driver chip that needs initialisation, e.g. FM6126A or FM6127")
    parser.add_argument("--inverse-colors", action="store_true", help="Invert colours, for panels with inverted logic")
    parser.add_argument("--no-hardware-pulsing", action="store_true", help="Disable hardware pulsing to run without sudo")
    parser.add_argument("--enable-response-logging", action="store_true", help="Enable logging all responses")
    parser.add_argument("--enable-callsign-logging", action="store_true", help="Enable logging all recorded callsigns")
    parser.add_argument("--background", action="store_true", help="Detach from the terminal and keep running in the background")
    args = parser.parse_args()

    # Fork before Display is created: rgbmatrix's refresh thread wouldn't survive the fork
    if args.background:
        if pid := os.fork():
            print(f"flightboard running in the background, stop it with: kill {pid}")
            os._exit(0)
        os.setsid()  # new session, so closing the terminal (SIGHUP) doesn't kill it
        devnull = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(devnull, fd)

    callsign_logging = args.enable_callsign_logging
    FPS = args.fps
    LOG_FILE = "flightboard.log"

    handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=2,             # keeps flightboard.log.1 and flightboard.log.2
        encoding="utf-8",
        delay=True,                # don't open the file until the first log write
    )

    # Start each run with a fresh log; the previous run moves to .1, the old .1 to .2
    if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 0:
        handler.doRollover()

    logging.basicConfig(
        level=logging.INFO if args.enable_response_logging else logging.ERROR,
        format="%(asctime)s [%(levelname)s] - %(message)s",
        handlers=[handler],
    )

    load_dotenv()
    
    display = Display(
        args.output, 
        hardware_pulsing=not args.no_hardware_pulsing,
        show_refresh_rate=args.show_refresh_rate, 
        max_refresh=args.refresh_rate,
        brightness=args.brightness,
        pwm_bits=args.pwm_bits,
        pwm_lsb_nanoseconds=args.pwm_lsb_nanoseconds,
        pwm_dither_bits=args.pwm_dither_bits,
        gpio_slowdown=args.gpio_slowdown,
        hardware_mapping=args.hardware_mapping,
        row_address_type=args.row_address_type,
        multiplexing=args.multiplexing,
        scan_mode=args.scan_mode,
        led_rgb_sequence=args.led_rgb_sequence,
        panel_type=args.panel_type,
        inverse_colors=args.inverse_colors
    )

    print("flightboard v0.1.0")
    print("by jackstanton6")
    print(f"outputting to {args.output}")

    startup_sequence(display)

    sleep(2)
    return display

def startup_sequence(display: Display) -> None:
    version = os.getenv("VERSION")
    display.clear()

    display.add_text('FlightBoard', (0, 0))
    display.add_text('by Jack Stanton', (0, 10))
    display.add_text(f'FlightBoard {version}', (0, 50))
    display.show()

    sleep(2)

    display.clear()
    display.add_text('Checking', (0, 0))
    display.add_text('connection...', (0, 10))
    display.add_text(f'FlightBoard {version}', (0, 50))
    display.show()

    try:
        response = requests.get("https://gist.githubusercontent.com/RuiSantosdotme/9e834367f02c198bc6474938e4e3bb0d/raw/de66b26a95fc2d0b7620a43b49e57607bd4348e3/url.txt", timeout=10)
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response content: {response.content}")
    except Exception:
        logging.exception("Flightboard startup connection check failed")
        display.clear()
        display.add_text('Connection fail.', (0, 0))
        display.add_text('Exiting...', (0, 10))
        display.add_text(f'FlightBoard {version}', (0, 50))
        display.show()
        sleep(3)
        display.clear()
        display.show()
        exit(0)

    display.clear()
    display.add_text('Connected!', (0, 0))
    display.add_text(f'FlightBoard {version}', (0, 50))
    display.show()

    sleep(1)

def poll_forever(state, stop, **kwargs):
    while not stop.is_set():
        try:
            for flight, others in polling_instance(**kwargs):
                state.set(flight, others)
                if stop.is_set():
                    return
        except (Exception, SystemExit):
            logging.exception("Polling failed, retrying in 5 s")
            stop.wait(5)

def draw_info(display, flight, available_logos, a_lat, a_lon):
    icao = flight["flight"][:3]
    logo = f"assets/{icao}.txt" if f"{icao}.txt" in available_logos else "assets/plane_icon.txt"
    display.add_bytes_image(logo, position=(1, 1))
    display.add_text(flight["flight"], position=(34, 2), font="small")
    display.add_text(flight.get("t", ""), position=(34, 10), colour="grey", font="small")
    route = flight.get("route", "")
    display.add_text(route, position=(34, 18), colour="white", font="small")
    display.add_text(datetime.now().strftime("%I:%M%p"), position=(34, 26 if route != "" else 18), colour="grey", font="small")
    display.add_text(f'{flight["alt_baro"]} ft', position=(2, 36), colour="yellow", font="normal")

    dist = calculate_distance_haversine(flight["lat"], flight["lon"], a_lat, a_lon)
    display.add_text(f'{dist} km, {flight.get("heading", "")}', position=(2, 46), colour="grey", font="small")

    rate = flight.get("geom_rate") or flight.get("baro_rate") or 0
    trend = "DES" if rate < -100 else "ASC" if rate > 100 else "LVL"
    speed = flight.get("tas") or flight.get("gs") or 0
    display.add_text(f'{round(speed)} kt, {trend}', position=(2, 54), colour="grey", font="small")
    
KM_PER_DEG_LAT = 111.32

def draw_map(display: Display, flight, others, start):
    map_pos = (64, 0)
    chosen_lv = next(
        (lv for lv in LEVELS
         if calculate_distance_haversine(flight["lat"], flight["lon"], lv["center_lat"], lv["center_lon"]) < lv["km_px"] * 31),
        None,
    )
    if chosen_lv is None:
        display.add_png_image("assets/map_yssy_64_0.6.png", map_pos)
        return

    lv = chosen_lv
    display.add_png_image(f"assets/{lv['file']}", map_pos)

    def draw_plane(flight, arrow: bool = True):
        dx_km = (flight["lon"] - lv["center_lon"]) * KM_PER_DEG_LAT * math.cos(math.radians(lv["center_lat"]))
        dy_km = (flight["lat"] - lv["center_lat"]) * KM_PER_DEG_LAT
        plane_x = lv["width"] // 2 + round(dx_km / lv["km_px"])
        plane_y = lv["height"] // 2 - round(dy_km / lv["km_px"])
        if 0 <= plane_x < lv["width"] and 0 <= plane_y < lv["height"]:
            if arrow: display.add_arrow((map_pos[0] + plane_x, map_pos[1] + plane_y), flight.get("track"), colour="white", size=3)
            else:
                display.add_pixel((map_pos[0] + plane_x, map_pos[1] + plane_y), colour="grey")
                rad = math.radians(flight.get("mag_heading", 0))
                display.add_pixel((map_pos[0] + plane_x + round(math.sin(rad)), map_pos[1] + plane_y + round(math.cos(rad))), colour="grey")

    draw_plane(flight)
    for o in others:
        draw_plane(o, False)

def run(display: Display) -> None:
    global callsign_logging
    def env(name, cast=str, default=None):
        val = os.getenv(name)
        if val is None or val.strip().lower() in ("", "none", "null"):
            return default
        try:
            return cast(val.strip())
        except ValueError:
            raise ValueError(f"Env var {name}={val!r} is not a valid {cast.__name__}")

    lat = env("TRACK_CENTER_LAT", float, env("AIRPORT_LAT", float))
    lon = env("TRACK_CENTER_LON", float, env("AIRPORT_LON", float))
    a_lat = env("AIRPORT_LAT", float)
    a_lon = env("AIRPORT_LON", float)
    radius = env("TRACK_RADIUS", int, 8)
    seconds = env("POLLING_SECONDS", float, 1)
    available_logos = os.listdir("assets")
    if (lat is None or lon is None or radius is None): raise ValueError("ENV NOT SET")

    state, stop = FlightState(), threading.Event()
    threading.Thread(
        target=poll_forever, args=(state, stop), name="poller", daemon=True,
        kwargs=dict(lat=lat, lon=lon, radius=radius, seconds=seconds,
                    callsign_logging=callsign_logging),
    ).start()

    try:
        while True:
            start = time.monotonic()
            flight, others, seen = state.get()

            display.clear()
            if seen == 0:
                display.add_text("Searching...")
            elif flight is None:
                display.add_text("No flights!", (1,1))
                display.add_text(f"{datetime.now().strftime("%I:%M %p")}", position=(2, 54), colour="grey")
                display.add_png_image("assets/map_yssy_64_0.6.png", (64,0))
            else:
                draw_info(display, flight, available_logos, a_lat, a_lon)
                draw_map(display, flight, others, start)
            if seen and start - seen > STALE_AFTER:
                display.add_text("NO DATA", position=(100, 0), colour="red", font="small")
            display.show()

            time.sleep(max(0, 1 / FPS - (time.monotonic() - start)))
    except KeyboardInterrupt:
        stop.set()
    except Exception:
        stop.set()
        logging.exception("Render loop crashed")
        raise

def main() -> None:
    os.environ["VERSION"] = version("flightboard")
    display = initialise()
    run(display)
import os
import logging
import argparse
import requests
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv
from time import sleep
from importlib.metadata import version
from .libraries.display_handling import Display
from .libraries.flight_tracking import polling_instance, calculate_distance_haversine

callsign_logging = False

def initialise() -> Display:
    global callsign_logging
    parser = argparse.ArgumentParser(description="flightboard options")
    parser.add_argument("-o", "--output", choices=["terminal", "ssd1306", "hub75e"], default="terminal", help="Where to display flight tracking info.")
    parser.add_argument("-s", "--show-refresh-rate", action="store_true", help="Shows the refresh rate of the HUB75E screen")
    parser.add_argument("-r", "--refresh-rate", type=int, default=None, help="Cap the refresh rate of the HUB75E screen")
    parser.add_argument("-p", "--pwm-bits", type=int, default=7, help="Set the PWM bits, lower values lead to higher refresh rates but can have worse colours")
    parser.add_argument("-l", "--pwm-lsb-nanoseconds", type=int, default=100, help="Set the LSB nanoseconds, can increase performance but lower quality/colour")
    parser.add_argument("-b", "--brightness", type=int, default=25, help="Brightness as a percentage")
    parser.add_argument("--no-hardware-pulsing", action="store_true", help="Disable hardware pulsing to run without sudo")
    parser.add_argument("--enable-response-logging", action="store_true", help="Enable logging all responses")
    parser.add_argument("--enable-callsign-logging", action="store_true", help="Enable logging all recorded callsigns")
    args = parser.parse_args()
    callsign_logging = args.enable_callsign_logging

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
        pwm_lsb_nanoseconds=args.pwm_lsb_nanoseconds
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
        response = requests.get("https://gist.githubusercontent.com/RuiSantosdotme/9e834367f02c198bc6474938e4e3bb0d/raw/de66b26a95fc2d0b7620a43b49e57607bd4348e3/url.txt")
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
    a_lon =  env("AIRPORT_LON", float)
    radius = env("TRACK_RADIUS", int, 8)
    seconds = env("POLLING_SECONDS", float, 1)
    available_logos = os.listdir("assets")
    if (lat is None or lon is None or radius is None): raise ValueError("ENV NOT SET")
    for flight in polling_instance(lat=lat, lon=lon, radius=radius, seconds=seconds, callsign_logging=callsign_logging):
        display.clear()
        if flight is None:
            display.add_text("No flights!")
        else:
            icao = flight["flight"][:3]
            logo_available = f"{icao}.txt" in available_logos
            if logo_available: display.add_bytes_image(f"assets/{icao}.txt", position=(1,1))
            display.add_text(flight["flight"], position=(34, 2), font="small")
            display.add_text(flight["t"], position=(34, 10), colour="grey", font="small")
            display.add_text(flight["route"], position=(34, 18), colour="white", font="small")
            display.add_text(f'{flight["alt_baro"]} ft', position=(2, 36), colour="yellow", font="normal")
            display.add_text(f'{calculate_distance_haversine(flight["lat"], flight["lon"], a_lat, a_lon)} km, {flight['heading']}', position=(2, 46), colour="grey", font="small")
            display.add_text(f'{flight['tas']} km, {"DES" if flight['geom_rate'] < -100 else "ASC" if flight['geom_rate'] > 100 else "LVL"}', position=(2, 54), colour="grey", font="small")
        display.show()

def main() -> None:
    os.environ["VERSION"] = version("flightboard")
    display = initialise()
    run(display)
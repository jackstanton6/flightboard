import os
import logging
import argparse
import requests
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv
from time import sleep
from importlib.metadata import version
from .libraries.display_handling import Display
from .libraries.flight_tracking import polling_instance

def initialise() -> Display:
    parser = argparse.ArgumentParser(description="flightboard options")
    parser.add_argument("-o", "--output", choices=["terminal", "ssd1306", "hub75e"], default="terminal", help="Where to display flight tracking info.")
    args = parser.parse_args()
    #os.environ["OUTPUT"] = args.output

    handler = RotatingFileHandler(
        "flightboard.log",
        mode="w", 
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] - %(message)s",
        handlers=[handler],
    )

    load_dotenv()
    
    display = Display(args.output)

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
    display.show()

    sleep(2)

    display.clear()
    display.add_text('Connecting to', (0, 0))
    display.add_text('network...', (0, 10))
    display.add_text(f'FlightBoard {version}', (0, 50))
    display.show()

    try:
        response = requests.get("https://gist.githubusercontent.com/RuiSantosdotme/9e834367f02c198bc6474938e4e3bb0d/raw/de66b26a95fc2d0b7620a43b49e57607bd4348e3/url.txt")
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response content: {response.content}")
    except Exception as e:
        logging.info(f"Error occured: {str(e)}")
        logging.info('An error occurred during the request:', str(e))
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
    lat = os.getenv("TRACK_CENTER_LAT") if os.getenv("TRACK_CENTER_LAT") is not (None or "none") else os.getenv("AIRPORT_LAT")
    lon = os.getenv("TRACK_CENTER_LON") if os.getenv("TRACK_CENTER_LON") is not (None or "none") else os.getenv("AIRPORT_LON")
    radius = os.getenv("TRACK_RADIUS") if os.getenv("TRACK_RADIUS") is not (None or "none") else 8
    if (lat is None or lon is None or radius is None): raise ValueError("ENV NOT SET")
    for flight in polling_instance(lat=lat, lon=lon, radius=radius, seconds=2):
        display.clear()
        display.add_text(flight["flight"], (0,0))
        display.add_text(flight["t"], (0,10))
        display.add_text(f'{flight["dst"] * 1.852} km, {flight["alt_baro"]} ft', (0, 20))
        display.show()

def main() -> None:
    os.environ["VERSION"] = version("flightboard")
    display = initialise()
    run(display)
import os
import logging
import argparse
from dotenv import load_dotenv
from time import sleep
from .libraries.display_handling import Display
from .libraries.flight_tracking import polling_instance

def initialise() -> Display:
    parser = argparse.ArgumentParser(description="flightboard options")
    parser.add_argument("-o", "--output", choices=["terminal", "ssd1306", "hub75e"], default="terminal", help="Where to display flight tracking info.")
    args = parser.parse_args()
    #os.environ["OUTPUT"] = args.output

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] - %(message)s",
        filename="flightboard.log"
    )

    load_dotenv()
    
    display = Display(args.output)

    print("flightboard v0.1.0")
    print("by jackstanton6")
    print(f"outputting to {args.output}")

    startup_sequence(display)

    sleep(1)
    return display

def startup_sequence(display: Display) -> None:
    display.clear()

    display.add_text('FlightBoard', 0, 0)
    display.add_text('by Jack Stanton', 0, 10)

def run(display: Display) -> None:
    lat = os.getenv("TRACK_CENTER_LAT") if os.getenv("TRACK_CENTER_LAT") is not (None or "none") else os.getenv("AIRPORT_LAT")
    lon = os.getenv("TRACK_CENTER_LON") if os.getenv("TRACK_CENTER_LON") is not (None or "none") else os.getenv("AIRPORT_LON")
    radius = os.getenv("TRACK_RADIUS") if os.getenv("TRACK_RADIUS") is not (None or "none") else 8
    if (lat is None or lon is None or radius is None): raise ValueError("ENV NOT SET")
    for a in polling_instance(lat=lat, lon=lon, radius=radius, seconds=2):
        display.clear()

def main() -> None:
    display = initialise()
    run(display)
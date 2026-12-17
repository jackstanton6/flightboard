import requests
import logging
import json
import math
import os
import re
from datetime import datetime
from time import sleep, strftime

AIRLINE_CALLSIGN = re.compile(r"^(?!POL|CFH)[A-Z]{3}\d")
ROUTE_CACHE = {}

def _is_airline(f):
    callsign = f.get("flight", "").strip()
    military = f.get("dbFlags", 0) & 1
    return bool(AIRLINE_CALLSIGN.match(callsign)) and not military

def get_flights_in_bounds(lat, lon, radius: int = 8) -> list:
    url = f"https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{radius}"

    try:
        response = requests.get(url)
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response: {response.content}")
    except Exception as e:
        logging.info(f'Error: {e}')
        exit(0)

    flights = sorted(
        (f for f in json.loads(response.content)["ac"]
        if isinstance(f.get("alt_baro"), (int, float)) and f["alt_baro"] >= 200 and _is_airline(f)),
        key=lambda flight: flight["dst"], reverse=False
    )

    if len(flights) == 0 and radius < 250:
        sleep(3)
        flights = get_flights_in_bounds(lat, lon, 250)

    return flights

def get_route(callsign: str, icao: bool = True) -> str:
    if callsign in ROUTE_CACHE: return ROUTE_CACHE[callsign]

    url = f"https://api.adsbdb.com/v0/callsign/{callsign}"

    try:
        response = requests.get(url)
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response: {response.content}")
    except Exception as e:
        logging.info(f'Error: {e}')
        exit(0)

    content = json.loads(response.content).get("response")
    
    if (content == "unknown callsign"): return ""
    
    content = content.get("flightroute")

    ROUTE_CACHE[callsign] = f"{content.get("origin").get("icao_code" if icao else "iata_code")}>{content.get("destination").get("icao_code" if icao else "iata_code")}"
    return ROUTE_CACHE[callsign]

def polling_instance(lat, lon, radius, seconds, callsign_logging: bool = False):
    while True:
        flights = get_flights_in_bounds(lat, lon, radius)
        if callsign_logging: 
            with open("airlines.log", "a") as log: print(strftime("%Y-%m-%dT%H:%M:%S%z"), *(f["flight"].strip()[:3] for f in flights), file=log)
        if len(flights) == 0:
            yield None, []
        else:
            for f in flights:
                f["flight"] = f["flight"].replace(" ", "")
            flight, others = flights[0], flights[1:]
            flight["route"] = get_route(flight["flight"], icao=False)
            flight['heading'] = get_heading(flight['dir'])
            yield flight, others
        current_hour = datetime.now().hour
        sleep(seconds if 6 <= current_hour < 23 else seconds * 5)

def get_heading(heading: float, points: int = 16) -> str:
    """Convert a heading in degrees to a compass direction (4, 8 or 16 points)."""
    names16 = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
               "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    if points not in (4, 8, 16):
        raise ValueError("points must be 4, 8 or 16")
    names = names16[::16 // points]           # every 1st, 2nd or 4th name
    step = 360 / points
    index = int((heading % 360) / step + 0.5) % points
    return names[index]

def calculate_distance_haversine(f_lat, f_lon, a_lat, a_lon) -> float:
    R = 6371.0 # radius of earth

    f_lat_rad = math.radians(f_lat)
    f_lon_rad = math.radians(f_lon)
    a_lat_rad = math.radians(a_lat)
    a_lon_rad = math.radians(a_lon)

    d_lat = a_lat_rad - f_lat_rad
    d_lon = a_lon_rad - f_lon_rad

    a = (
        math.sin(d_lat / 2) ** 2 +
        math.cos(f_lat_rad) * math.cos(a_lat_rad) *
        math.sin(d_lon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    distance = R * c

    return round(distance, 2)
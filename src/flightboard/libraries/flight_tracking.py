import requests
import logging
import json
import math
import os
import re
from datetime import datetime
from time import sleep, strftime, monotonic

AIRLINE_CALLSIGN = re.compile(r"^(?!POL|CFH)[A-Z]{3}\d")
ROUTE_CACHE = {}
# one keep-alive connection per host, reused across polls instead of a new TLS handshake each time;
# only the poller thread uses it
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "cross-site",
    "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
})
FALLBACK_RADIUS = 250
FALLBACK_INTERVAL = 30  # seconds between wide-area fetches when nothing is nearby
_fallback = {"flights": [], "fetched": None}

def _is_airline(f):
    callsign = f.get("flight", "").strip()
    military = f.get("dbFlags", 0) & 1
    return bool(AIRLINE_CALLSIGN.match(callsign)) and not military

def get_flights_in_bounds(lat, lon, radius: int = 8) -> list:
    url = f"https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{radius}"

    # errors propagate to poll_forever, which logs them and retries
    response = SESSION.get(url, timeout=10)
    logging.info(f"Response code: {response.status_code}")
    logging.info(f"Response: {response.content}")
    response.raise_for_status()

    flights = sorted(
        (f for f in json.loads(response.content)["ac"]
        if isinstance(f.get("alt_baro"), (int, float)) and f["alt_baro"] >= 100 and _is_airline(f)),
        key=lambda flight: flight["dst"], reverse=False
    )

    return flights

def get_flights_with_fallback(lat, lon, radius: int = 8) -> list:
    """Nearby flights; if there are none, the wide-area list, fetched at most every FALLBACK_INTERVAL seconds."""
    flights = get_flights_in_bounds(lat, lon, radius)
    if flights or radius >= FALLBACK_RADIUS:
        _fallback["fetched"] = None  # next quiet spell starts with a fresh wide fetch
        return flights

    if _fallback["fetched"] is None or monotonic() - _fallback["fetched"] >= FALLBACK_INTERVAL:
        _fallback["flights"] = get_flights_in_bounds(lat, lon, FALLBACK_RADIUS)
        _fallback["fetched"] = monotonic()
    return _fallback["flights"]

def get_route(callsign: str, icao: bool = True) -> str:
    if callsign in ROUTE_CACHE: return ROUTE_CACHE[callsign]

    url = f"https://api.adsbdb.com/v0/callsign/{callsign}"

    try:
        response = SESSION.get(url, timeout=10)
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response: {response.content}")
    except requests.RequestException:
        # a missing route shouldn't stop the flight being shown; not cached, so retried next poll
        logging.exception(f"Route lookup failed for {callsign}")
        return ""

    content = json.loads(response.content).get("response")
    
    if (content == "unknown callsign"): return ""
    
    content = content.get("flightroute")

    ROUTE_CACHE[callsign] = f"{content.get("origin").get("icao_code" if icao else "iata_code")}>{content.get("destination").get("icao_code" if icao else "iata_code")}"
    return ROUTE_CACHE[callsign]

def polling_instance(lat, lon, radius, seconds, callsign_logging: bool = False):
    while True:
        flights = get_flights_with_fallback(lat, lon, radius)
        if callsign_logging: 
            with open("airlines.log", "a") as log: print(strftime("%Y-%m-%dT%H:%M:%S%z"), *(f["flight"].strip()[:3] for f in flights), file=log)
        if len(flights) == 0:
            yield None, []
        else:
            for f in flights:
                f["flight"] = f["flight"].replace(" ", "")
            flight, others = flights[0], flights[1:]
            flight["route"] = get_route(flight["flight"], icao=False)
            flight['heading'] = get_heading(flight.get("mag_heading", 180.0))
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
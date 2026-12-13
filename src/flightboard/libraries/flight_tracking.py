import requests
import logging
import json
import math
import os
from time import sleep

RADIUS_KM = 8

def get_flights_in_bounds(lat, lon, radius: int = RADIUS_KM) -> dict:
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
        if isinstance(f.get("alt_baro"), (int, float)) and f["alt_baro"] >= 100),
        key=lambda flight: flight["dst"], reverse=False
    )

    if len(flights) == 0 and radius < 250:
        sleep(1.5)
        flights = get_flights_in_bounds(lat, lon, 250)

    return flights[-1]

def get_route(callsign: str) -> str:
    url = f"https://api.adsbdb.com/v0/callsign/{callsign}"

    try:
        response = requests.get(url)
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response: {response.content}")
    except Exception as e:
        logging.info(f'Error: {e}')
        exit(0)

    content = json.loads(response.content).get("response").get("flightroute")

    return f"{content.get("origin").get("icao_code")}-{content.get("destination").get("icao_code")}"

def polling_instance(lat, lon, radius, seconds):
    next_radius = radius
    while True:
        flights = get_flights_in_bounds(lat, lon, radius)
        if len(flights) == 0:
            yield None
        else:
            flight = flights[-1]
            flight["flight"] = flight["flight"].replace(" ", "")
            flight["route"] = get_route(flight["flight"])
            yield flight
        sleep(seconds)
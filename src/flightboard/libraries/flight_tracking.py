import requests
import logging
import json
import math
import os
from time import sleep

RADIUS_KM = 8

def get_flights_in_bounds(lat, lon, radius: int = RADIUS_KM):
    url = f"https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{dist}"

    headers = {
        'Accept': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers)
        logging.info(f"Response code: {response.status_code}")
        logging.info(f"Response: {response.content}")
    except Exception as e:
        logging.info(f'Error: {e}')
        exit(0)

    flights = json.loads(response.content)["data"]

    for flight in flights:
        flight["distance_from_center"] = calculate_distance_haversine(flight['lat'], flight['lon'], a_lat=CENTER_LAT, a_lon=CENTER_LON)
        flight["distance_from_airport"] = calculate_distance_haversine(flight['lat'], flight['lon'], a_lat=a_lat, a_lon=a_lon)

    return flights

def polling_instance(lat, lon, radius, seconds):
    while True:
        flights = get_flights_in_bounds(lat, lon, radius)
        sleep(seconds)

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
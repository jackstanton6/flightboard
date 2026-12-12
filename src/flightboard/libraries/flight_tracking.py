import requests
import json
import math
import os

def make_bounds(center_lat: float = CENTER_LAT, center_lon: float = CENTER_LON, lat_delta: float = 1.0, lon_delta: float = 1.0) -> str:
    north = center_lat + lat_delta
    south = center_lat - lat_delta
    west  = center_lon - lon_delta
    east  = center_lon + lon_delta
    return f"{north},{south},{west},{east}"
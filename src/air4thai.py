"""Latest PM2.5 readings from Thailand's Pollution Control Department (Air4Thai) stations."""

import ssl
import tempfile
from functools import lru_cache

import certifi
import pandas as pd
import requests

AIR4THAI_URL = "https://air4thai.pcd.go.th/services/getNewAQI_JSON.php"

# The Air4Thai server sends the wrong intermediate certificate, so a strict TLS client
# cannot build a chain to a trusted root. We download the right intermediate from the
# issuer URL in the site's own certificate (plus the cross-signed "Root YR", which links
# it to ISRG Root X1) and add them to certifi's CA bundle.
# Verification stays on: these certificates must themselves chain to a trusted root.
INTERMEDIATE_URLS = ["http://yr1.i.lencr.org/", "http://yr.i.lencr.org/"]


@lru_cache(maxsize=1)
def _ca_bundle_with_intermediate() -> str:
    pems = [
        ssl.DER_cert_to_PEM_cert(requests.get(url, timeout=30).content)
        for url in INTERMEDIATE_URLS
    ]
    bundle = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
    with open(certifi.where()) as base:
        bundle.write(base.read())
    bundle.write("\n" + "\n".join(pems))
    bundle.close()
    return bundle.name


def _get_json(url: str) -> dict:
    try:
        response = requests.get(url, timeout=30)
    except requests.exceptions.SSLError:
        response = requests.get(url, timeout=30, verify=_ca_bundle_with_intermediate())
    response.raise_for_status()
    return response.json()


def fetch_latest() -> pd.DataFrame:
    """Return one row per station with its most recent hourly PM2.5 reading."""
    rows = []
    for station in _get_json(AIR4THAI_URL)["stations"]:
        last = station.get("AQILast", {})
        pm25 = float(last.get("PM25", {}).get("value", -1))
        if pm25 < 0:  # -1 means the station has no PM2.5 sensor or no reading
            continue
        rows.append(
            {
                "station_id": station["stationID"],
                "name": station["nameEN"],
                "area": station["areaEN"],
                "lat": float(station["lat"]),
                "lon": float(station["long"]),
                "pm25": pm25,
                "measured_at": f"{last.get('date')} {last.get('time')}",
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = fetch_latest()
    print(f"{len(df)} stations with PM2.5")
    print(df.sort_values("pm25", ascending=False).head(10).to_string(index=False))

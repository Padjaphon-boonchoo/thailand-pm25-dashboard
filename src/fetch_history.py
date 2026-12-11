"""Download hourly PM2.5 history for each province from the Open-Meteo Air Quality API.

Run:  uv run python -m src.fetch_history
"""

from datetime import date, timedelta

import pandas as pd
import requests

from src.config import DATA_DIR, HOURLY_FILE, PROVINCES

API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
START_DATE = "2022-08-01"  # earliest date the global CAMS model is available


def fetch_history(start: str = START_DATE, end: str | None = None) -> pd.DataFrame:
    """Return a long table: time, province, region, pm25 (µg/m³, Bangkok time)."""
    end = end or (date.today() - timedelta(days=1)).isoformat()
    names = list(PROVINCES)
    params = {
        "latitude": ",".join(str(PROVINCES[n][1]) for n in names),
        "longitude": ",".join(str(PROVINCES[n][2]) for n in names),
        "hourly": "pm2_5",
        "start_date": start,
        "end_date": end,
        "timezone": "Asia/Bangkok",
    }
    response = requests.get(API_URL, params=params, timeout=120)
    response.raise_for_status()
    payload = response.json()
    # One location returns an object, several return a list in the same order.
    results = payload if isinstance(payload, list) else [payload]

    frames = []
    for name, result in zip(names, results):
        frames.append(
            pd.DataFrame(
                {
                    "time": pd.to_datetime(result["hourly"]["time"]),
                    "province": name,
                    "region": PROVINCES[name][0],
                    "pm25": result["hourly"]["pm2_5"],
                }
            )
        )
    df = pd.concat(frames, ignore_index=True)
    df["province"] = df["province"].astype("category")
    df["region"] = df["region"].astype("category")
    return df.dropna(subset=["pm25"])


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    df = fetch_history()
    df.to_parquet(HOURLY_FILE, index=False)
    print(
        f"Saved {len(df):,} rows for {df['province'].nunique()} provinces "
        f"({df['time'].min():%Y-%m-%d} to {df['time'].max():%Y-%m-%d}) -> {HOURLY_FILE}"
    )


if __name__ == "__main__":
    main()

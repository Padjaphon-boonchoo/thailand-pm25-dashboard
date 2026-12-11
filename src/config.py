"""Shared settings: provinces to track, PM2.5 thresholds and file paths."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
HOURLY_FILE = DATA_DIR / "pm25_hourly.parquet"

# Province name -> (region, latitude, longitude) of the provincial capital.
PROVINCES: dict[str, tuple[str, float, float]] = {
    "Bangkok": ("Central", 13.7563, 100.5018),
    "Chiang Mai": ("North", 18.7883, 98.9853),
    "Chiang Rai": ("North", 19.9105, 99.8406),
    "Nan": ("North", 18.7756, 100.7730),
    "Phitsanulok": ("North", 16.8211, 100.2659),
    "Khon Kaen": ("Northeast", 16.4419, 102.8360),
    "Nakhon Ratchasima": ("Northeast", 14.9799, 102.0978),
    "Ubon Ratchathani": ("Northeast", 15.2287, 104.8564),
    "Chonburi": ("East", 13.3611, 100.9847),
    "Rayong": ("East", 12.6814, 101.2816),
    "Songkhla": ("South", 7.0084, 100.4747),
    "Phuket": ("South", 7.8804, 98.3923),
}

# Thailand's 24-hour PM2.5 standard (since June 2023) and the WHO 2021 guideline, in µg/m³.
THAI_STANDARD = 37.5
WHO_GUIDELINE = 15.0

# Thai AQI bands for 24-hour average PM2.5 (Pollution Control Department, 2023).
# (upper bound, label, colour)
THAI_BANDS: list[tuple[float, str, str]] = [
    (15.0, "Very good", "#3BCCFF"),
    (25.0, "Good", "#92D050"),
    (37.5, "Moderate", "#FFFF00"),
    (75.0, "Unhealthy (sensitive)", "#FFA200"),
    (float("inf"), "Unhealthy", "#F04646"),
]


def band_for(pm25: float) -> tuple[str, str]:
    """Return (label, colour) of the Thai AQI band for a 24-hour PM2.5 value."""
    for upper, label, colour in THAI_BANDS:
        if pm25 <= upper:
            return label, colour
    return THAI_BANDS[-1][1], THAI_BANDS[-1][2]

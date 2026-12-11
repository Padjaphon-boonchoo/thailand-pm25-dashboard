# 🌫️ Thailand PM2.5 Dashboard

Analysis and interactive dashboard of PM2.5 air pollution across 12 Thai provinces, from August 2022 to today, plus a live map of 180+ government monitoring stations.

**Live demo: [thailand-pm25.streamlit.app](https://thailand-pm25.streamlit.app)**

[![Dashboard screenshot](docs/dashboard.png)](https://thailand-pm25.streamlit.app)

## Why this project

Every dry season, PM2.5 haze covers much of Thailand and people ask the same questions: *When is it worst? Where? What time of day is safe to go outside?* This project answers them with data, and turns the answers into a dashboard anyone can explore.

## Key findings

1. **Seasonality is strong and regional.** Bangkok and the central region are above Thailand's 24-hour standard (37.5 µg/m³) from October to February. The north peaks later, in March–April, during the burning season. Levels fall by about two thirds once the monsoon starts in May. The south stays low all year.
2. **Bangkok had the most bad-air days**: 129 days above the standard in 2023, then 61 in 2024 and 52 in 2025 (242 in total). Next come Chiang Rai (102 days over 2023–2025) and Chonburi (101).
3. **The worst hour depends on the city.** In the dry season Bangkok peaks around **20:00**, after evening traffic, when a shallow night-time boundary layer traps pollution. Chiang Mai is cleanest in **mid-afternoon** and worst overnight and early morning.
4. **No clear long-term trend yet.** Bangkok and Chonburi improved strongly after 2023, while several northern and northeastern provinces were slightly worse in 2025. Three years is too short to separate policy effects from weather.

| Days above the Thai standard | Dry-season daily cycle |
|---|---|
| ![Days above standard](docs/days_above_standard.png) | ![Hourly profile](docs/hourly_profile.png) |

![Average PM2.5 by month and region](docs/monthly_by_region.png)

Full analysis: [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb)

## Dashboard features

- KPI cards: average PM2.5, share of days above the Thai and WHO limits, worst day
- **Trend**: daily PM2.5 with optional 7-day smoothing and threshold lines
- **Seasonality**: month × year heatmap and monthly profile per province
- **Compare provinces**: days above the Thai or WHO limit, per year
- **Time of day**: hourly profile for the dry or rainy season
- **Live stations**: map of current readings from Air4Thai, coloured by Thai AQI band

Filters: provinces and date range.

## Data sources

| Source | What | Notes |
|---|---|---|
| [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) | Hourly PM2.5 history, Aug 2022 – today | Free, no API key. Values come from the CAMS global model (~40 km grid), not from ground sensors. |
| [Air4Thai](http://air4thai.pcd.go.th/), Pollution Control Department | Latest hourly reading from each ground station | Used for the live map. |

Thresholds: Thailand's 24-hour PM2.5 standard of 37.5 µg/m³ (in force since June 2023) and the WHO 2021 guideline of 15 µg/m³.

## Tech stack

Python 3.12 · pandas · Plotly · Streamlit · Jupyter · matplotlib / seaborn · uv · deployed on Streamlit Community Cloud

## Project structure

```
├── app.py                  # Streamlit dashboard
├── src/
│   ├── config.py           # provinces, thresholds, Thai AQI bands
│   ├── fetch_history.py    # downloads history from Open-Meteo -> data/pm25_hourly.parquet
│   ├── air4thai.py         # live station readings from Air4Thai
│   └── analysis.py         # daily means, exceedance counts, hourly profiles
├── notebooks/01_eda.ipynb  # exploratory analysis
├── data/                   # cached dataset (parquet, ~2 MB)
└── docs/                   # charts used in this README
```

## Run locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Padjaphon-boonchoo/thailand-pm25-dashboard.git
cd thailand-pm25-dashboard
uv sync
uv run python -m src.fetch_history   # optional: refresh the dataset
uv run streamlit run app.py
```

Without uv: `pip install -r requirements.txt`, then `streamlit run app.py`.

## Challenges

- **Broken TLS chain on the Air4Thai API.** The server sends the wrong intermediate certificate, so Python's `requests` rejects it while browsers accept it. Instead of turning off certificate checks, the client downloads the missing Let's Encrypt intermediates from the issuer URL in the certificate and adds them to the CA bundle, so verification stays on ([`src/air4thai.py`](src/air4thai.py)).
- **Historical station data.** Air4Thai's history endpoint returned empty or null results for many periods, so history comes from Open-Meteo and Air4Thai is used only for current readings.

## Limitations and next steps

- Model data smooths out local hot spots and probably under-estimates peaks in northern valleys. **Next:** validate against Air4Thai ground stations.
- Add weather (wind, rain) and NASA FIRMS fire hotspots to explain the variation.
- Build a next-day PM2.5 forecast model on top of these features.
- Refresh the data daily with GitHub Actions.

---

Made by **Padjaphon Boonchoo** · [GitHub](https://github.com/Padjaphon-boonchoo)

"""Reusable transformations shared by the notebook and the dashboard."""

import pandas as pd

from src.config import HOURLY_FILE, THAI_STANDARD, WHO_GUIDELINE


def load_hourly() -> pd.DataFrame:
    return pd.read_parquet(HOURLY_FILE)


def to_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    """24-hour mean per province and day. Days with fewer than 18 hours are dropped."""
    grouped = hourly.groupby(
        ["province", "region", hourly["time"].dt.floor("D")], observed=True
    )["pm25"]
    daily = grouped.agg(pm25="mean", hours="count").reset_index()
    daily = daily[daily["hours"] >= 18].drop(columns="hours")
    daily["year"] = daily["time"].dt.year
    daily["month"] = daily["time"].dt.month
    return daily


def exceedance_by_year(daily: pd.DataFrame, limit: float = THAI_STANDARD) -> pd.DataFrame:
    """Number of days per province and year whose 24-hour mean is above `limit`."""
    flagged = daily.assign(above=daily["pm25"] > limit)
    return (
        flagged.groupby(["province", "year"], observed=True)["above"]
        .sum()
        .reset_index(name="days_above")
    )


def month_year_matrix(daily: pd.DataFrame) -> pd.DataFrame:
    """Mean PM2.5 with years as rows and months (1-12) as columns."""
    return daily.pivot_table(index="year", columns="month", values="pm25", aggfunc="mean")


def hourly_profile(hourly: pd.DataFrame, months: list[int]) -> pd.DataFrame:
    """Average PM2.5 for each hour of the day, restricted to the given months."""
    subset = hourly[hourly["time"].dt.month.isin(months)]
    return (
        subset.groupby(["province", subset["time"].dt.hour.rename("hour")], observed=True)["pm25"]
        .mean()
        .reset_index()
    )


def summary(daily: pd.DataFrame) -> dict[str, float]:
    worst = daily.loc[daily["pm25"].idxmax()]
    return {
        "mean": daily["pm25"].mean(),
        "share_above_thai": (daily["pm25"] > THAI_STANDARD).mean(),
        "share_above_who": (daily["pm25"] > WHO_GUIDELINE).mean(),
        "worst_value": worst["pm25"],
        "worst_day": worst["time"],
        "worst_province": worst["province"],
    }

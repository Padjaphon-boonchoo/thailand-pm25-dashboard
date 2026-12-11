"""Thailand PM2.5 dashboard.

Run:  uv run streamlit run app.py
"""

from datetime import date, timedelta
from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import analysis, theme
from src.air4thai import fetch_latest
from src.config import PROVINCES, THAI_BANDS, THAI_STANDARD, WHO_GUIDELINE, band_for

st.set_page_config(page_title="Thailand PM2.5 · Air quality dashboard", page_icon=":material/air:", layout="wide")
st.html(theme.CSS)

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
UNIT = "µg/m³"
CHART_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


# ---------------------------------------------------------------- data
@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    hourly = analysis.load_hourly()
    daily = analysis.to_daily(hourly)
    return hourly, daily[daily["time"] < daily["time"].max()]  # drop the latest, possibly partial day


@st.cache_data(ttl=600, show_spinner="Fetching live station readings…")
def load_live() -> pd.DataFrame:
    return fetch_latest()


# ---------------------------------------------------------------- helpers
def chip(value: float) -> str:
    label, colour = band_for(value)
    return f'<span class="pm-chip"><i style="background:{colour}"></i>{escape(label)}</span>'


def kpi(label: str, value: str, unit: str = "", note: str = "") -> str:
    unit_html = f'<span class="pm-kpi-unit">{unit}</span>' if unit else ""
    return (f'<div class="pm-kpi"><div class="pm-kpi-label">{label}</div>'
            f'<div class="pm-kpi-value">{value}{unit_html}</div>'
            f'<div class="pm-kpi-note">{note}</div></div>')


def chart_heading(title: str, subtitle: str = "") -> None:
    st.html(f'<div class="pm-chart-title">{title}</div>'
            + (f'<div class="pm-chart-sub">{subtitle}</div>' if subtitle else ""))


def reference_lines(fig: go.Figure) -> go.Figure:
    """Thai standard and WHO guideline as quiet reference lines, labelled in ink."""
    for y, text, dash in [(THAI_STANDARD, f"Thai standard {THAI_STANDARD:g}", "dash"),
                          (WHO_GUIDELINE, f"WHO guideline {WHO_GUIDELINE:g}", "dot")]:
        fig.add_hline(y=y, line=dict(color=theme.INK_3, width=1, dash=dash))
        fig.add_annotation(text=text, x=0, xref="paper", y=y, yref="y", showarrow=False,
                           xanchor="left", yanchor="bottom", yshift=1, bgcolor="rgba(255,255,255,0.85)",
                           borderpad=2, font=dict(size=11, color=theme.INK_2))
    return fig


def end_labels(fig: go.Figure, frame: pd.DataFrame, x: str, y: str) -> go.Figure:
    """Name each line at its last point, nudged apart so labels never overlap."""
    last = frame.sort_values(x).groupby("province", observed=True).tail(1).sort_values(y)
    if last.empty:
        return fig
    span = max(frame[y].max() - frame[y].min(), 1)
    gap, placed = span * 0.06, []
    for _, row in last.iterrows():
        pos = row[y] if not placed else max(row[y], placed[-1] + gap)
        placed.append(pos)
        fig.add_annotation(x=row[x], y=pos, text=str(row["province"]), showarrow=False,
                           xanchor="left", xshift=8, font=dict(size=12, color=theme.INK))
    fig.update_layout(margin=dict(r=130))
    return fig


def line_chart(frame: pd.DataFrame, x: str, y: str, colours: dict[str, str], height: int = 380,
               hover_fmt: str = ".1f") -> go.Figure:
    fig = go.Figure()
    for name in colours:  # selection order, colour follows the province
        part = frame[frame["province"] == name]
        fig.add_scatter(x=part[x], y=part[y], name=name, mode="lines",
                        line=dict(color=colours[name], width=2),
                        hovertemplate=f"%{{y:{hover_fmt}}} {UNIT}")
    fig.update_layout(height=height, showlegend=len(colours) > 1)
    fig.update_yaxes(title=f"PM2.5 ({UNIT})", rangemode="tozero")
    return end_labels(fig, frame, x, y)


def plot(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)


# ---------------------------------------------------------------- state
hourly, daily = load_data()
first_day, last_day = daily["time"].min().date(), daily["time"].max().date()
slots = st.session_state.setdefault("colour_slots", {})

# ---------------------------------------------------------------- header
st.html(f"""
<p class="pm-eyebrow">Air quality · Thailand</p>
<h1 class="pm-title">How bad is PM2.5 haze, and when?</h1>
<p class="pm-sub">Daily fine-particle pollution in {len(PROVINCES)} provincial capitals since August 2022,
measured against Thailand's 24-hour standard of {THAI_STANDARD:g} {UNIT} and the WHO guideline of {WHO_GUIDELINE:g} {UNIT}.</p>
<p class="pm-meta"><span>Data through {last_day:%d %b %Y}</span><span>Source: Open-Meteo (CAMS) and Air4Thai</span>
<span>Times in Bangkok time (UTC+7)</span></p>
""")

# ---------------------------------------------------------------- filters (one row, above the charts)
f1, f2, f3 = st.columns([5, 3, 3], vertical_alignment="bottom")
provinces = f1.multiselect(
    "Provinces", list(PROVINCES), default=["Bangkok", "Chiang Mai", "Chonburi", "Phuket"],
    max_selections=theme.MAX_SERIES, placeholder="Choose up to 6 provinces",
)
period = f2.segmented_control(
    "Period", ["1Y", "2Y", "All", "Custom"], default="All", selection_mode="single",
) or "All"
if period == "Custom":
    picked = f3.date_input("Dates", value=(first_day, last_day), min_value=first_day, max_value=last_day,
                           format="DD/MM/YYYY")
    start, end = picked if len(picked) == 2 else (picked[0], last_day)
else:
    years = {"1Y": 1, "2Y": 2}.get(period)
    start = max(first_day, last_day - timedelta(days=365 * years)) if years else first_day
    end = last_day
    f3.html(f'<div class="pm-note" style="padding-bottom:10px">{start:%d %b %Y} – {end:%d %b %Y}</div>')

if not provinces:
    st.info("Choose at least one province to see the charts.")
    st.stop()

colours = theme.assign_colours(provinces, slots)
st.html("<style>" + "".join(
    f'[data-testid="stMultiSelect"] [data-tag-index="{i}"] {{ background:#fff !important;'
    f' color:#191919 !important; border:1px solid #d6d6d2 !important; box-shadow: inset 4px 0 0 {c} !important; }}'
    f'[data-testid="stMultiSelect"] [data-tag-index="{i}"] * {{ color:#191919 !important; }}'
    for i, c in enumerate(colours.values())) + "</style>")
in_range = (daily["time"].dt.date >= start) & (daily["time"].dt.date <= end)
view = daily[in_range & daily["province"].isin(provinces)]
if view.empty:
    st.info("No data for this selection. Try a wider date range.")
    st.stop()

# ---------------------------------------------------------------- KPIs
s = analysis.summary(view)
days = view["time"].dt.date.nunique()
st.html('<div class="pm-kpis">'
        + kpi("Average PM2.5", f"{s['mean']:.1f}", UNIT, "Mean of daily values, selected provinces")
        + kpi("Days above Thai standard", f"{s['share_above_thai']:.0%}", "",
              f"Province-days over {THAI_STANDARD:g} {UNIT}")
        + kpi("Days above WHO guideline", f"{s['share_above_who']:.0%}", "",
              f"Province-days over {WHO_GUIDELINE:g} {UNIT}")
        + kpi("Worst day", f"{s['worst_value']:.0f}", UNIT,
              f"{escape(str(s['worst_province']))}, {s['worst_day']:%d %b %Y}")
        + "</div>")
st.html(f'<div class="pm-note">{days:,} days · {len(provinces)} provinces · '
        f'{start:%d %b %Y} – {end:%d %b %Y}</div>')

trend_tab, season_tab, compare_tab, hour_tab, live_tab = st.tabs(
    ["Trend", "Seasonality", "Provinces", "Time of day", "Live stations"]
)

# ---------------------------------------------------------------- trend
with trend_tab:
    with st.container(border=True):
        head, ctrl = st.columns([4, 1], vertical_alignment="bottom")
        with head:
            chart_heading("Daily PM2.5", "24-hour average per province. Every dry season pushes levels over the "
                          "Thai standard; the monsoon brings them down from May.")
        smooth = ctrl.toggle("7-day average", value=True)
        series = view.sort_values("time").copy()
        if smooth:
            series["pm25"] = series.groupby("province", observed=True)["pm25"].transform(
                lambda v: v.rolling(7, min_periods=1).mean())
        fig = reference_lines(line_chart(series, "time", "pm25", colours, height=420))
        fig.update_xaxes(title=None)
        plot(fig)
        with st.expander("Data table"):
            table = view.pivot_table(index="time", columns="province", values="pm25", observed=True).round(1)
            table.index = table.index.date
            st.dataframe(table.sort_index(ascending=False), width="stretch", height=280)
            st.download_button("Download CSV", table.to_csv().encode(), "pm25_daily.csv", "text/csv")

# ---------------------------------------------------------------- seasonality
with season_tab:
    with st.container(border=True):
        province = st.selectbox("Province", provinces, key="season_province", label_visibility="collapsed")
        chart_heading(f"{province}: average by month and year", f"Darker cells mean dirtier air. Values in {UNIT}.")
        matrix = analysis.month_year_matrix(view[view["province"] == province])
        fig = go.Figure(go.Heatmap(
            z=matrix.values, x=[MONTHS[m - 1] for m in matrix.columns], y=[str(y) for y in matrix.index],
            colorscale=[[i / (len(theme.SEQUENTIAL) - 1), c] for i, c in enumerate(theme.SEQUENTIAL)],
            xgap=2, ygap=2, zmin=0,
            colorbar=dict(title=dict(text=UNIT, font=dict(size=11, color=theme.INK_2)), thickness=10,
                          outlinewidth=0, tickfont=dict(size=11, color=theme.INK_2)),
            hovertemplate="%{x} %{y}: %{z:.1f} " + UNIT + "<extra></extra>",
        ))
        fig.update_layout(height=300, hovermode="closest")
        fig.update_xaxes(showline=False, side="top")
        fig.update_yaxes(showgrid=False, autorange="reversed")
        plot(fig)
    with st.container(border=True):
        chart_heading("Typical year", "Average for each calendar month")
        by_month = view.groupby(["province", "month"], observed=True)["pm25"].mean().reset_index()
        by_month["label"] = by_month["month"].map(lambda m: MONTHS[m - 1])
        fig = reference_lines(line_chart(by_month, "month", "pm25", colours, height=380))
        fig.update_xaxes(tickmode="array", tickvals=list(range(1, 13)), ticktext=MONTHS, title=None)
        plot(fig)

# ---------------------------------------------------------------- provinces
with compare_tab:
    with st.container(border=True):
        head, ctrl = st.columns([3, 2], vertical_alignment="bottom")
        limit_name = ctrl.segmented_control("Count days above", ["Thai standard", "WHO guideline"],
                                            default="Thai standard") or "Thai standard"
        limit = THAI_STANDARD if limit_name == "Thai standard" else WHO_GUIDELINE
        with head:
            chart_heading(f"Days above the {limit_name}, all {len(PROVINCES)} provinces",
                          f"Days with a 24-hour average over {limit:g} {UNIT}, {start:%b %Y} – {end:%b %Y}. "
                          "Selected provinces are in colour.")
        everyone = daily[in_range]
        counts = analysis.exceedance_by_year(everyone, limit)
        totals = counts.groupby("province", observed=True)["days_above"].sum().sort_values()
        per_year = counts.pivot(index="province", columns="year", values="days_above").fillna(0).astype(int)
        hover = ["<br>".join(f"{y}: {per_year.loc[p, y]} days" for y in per_year.columns) for p in totals.index]
        fig = go.Figure(go.Bar(
            x=totals.values, y=totals.index.astype(str), orientation="h",
            marker=dict(color=[colours.get(p, theme.MUTED_BAR) for p in totals.index]),
            text=[f"{v:,}" for v in totals.values], textposition="outside",
            textfont=dict(color=theme.INK_2, size=12), cliponaxis=False,
            customdata=hover, hovertemplate="<b>%{y}</b>: %{x} days<br>%{customdata}<extra></extra>",
        ))
        fig.update_layout(height=440, hovermode="closest", showlegend=False, margin=dict(r=40))
        fig.update_xaxes(showgrid=True, showline=False, title="Days")
        fig.update_yaxes(showgrid=False)
        plot(fig)
        if end.year == date.today().year:
            st.html(f'<div class="pm-note">{end.year} is not over yet, so its count covers only the days so far.</div>')

# ---------------------------------------------------------------- time of day
with hour_tab:
    with st.container(border=True):
        head, ctrl = st.columns([3, 2], vertical_alignment="bottom")
        season = ctrl.segmented_control("Season", ["Dry (Jan–Mar)", "Rainy (Jun–Sep)"],
                                        default="Dry (Jan–Mar)") or "Dry (Jan–Mar)"
        with head:
            chart_heading("Average PM2.5 by hour of day",
                          "At night a shallow layer of cool air traps pollution near the ground; "
                          "afternoon heat mixes it away.")
        months = [1, 2, 3] if season.startswith("Dry") else [6, 7, 8, 9]
        hour_view = hourly[hourly["province"].isin(provinces)
                           & (hourly["time"].dt.date >= start) & (hourly["time"].dt.date <= end)]
        profile = analysis.hourly_profile(hour_view, months)
        if profile.empty:
            st.info("The selected dates contain no days in this season.")
        else:
            fig = line_chart(profile, "hour", "pm25", colours, height=400)
            fig.update_xaxes(tickmode="array", tickvals=list(range(0, 24, 3)),
                             ticktext=[f"{h:02d}:00" for h in range(0, 24, 3)], title=None)
            plot(reference_lines(fig))

# ---------------------------------------------------------------- live
with live_tab:
    try:
        live = load_live()
    except Exception:  # the government API is sometimes down
        st.warning("Air4Thai is not responding right now. Live readings will return when the service is back.")
    else:
        live = live.assign(band=live["pm25"].map(lambda v: band_for(v)[0]))
        order = [label for _, label, _ in THAI_BANDS]
        band_colours = {label: colour for _, label, colour in THAI_BANDS}
        left, right = st.columns([3, 2], gap="medium")
        with left, st.container(border=True):
            chart_heading(f"{len(live)} ground stations, latest hour",
                          f"Reading at {live['measured_at'].max()}. Colours follow Thailand's AQI bands for PM2.5.")
            fig = px.scatter_map(
                live, lat="lat", lon="lon", color="band", hover_name="name",
                hover_data={"area": True, "pm25": ":.1f", "lat": False, "lon": False, "band": True},
                labels={"pm25": f"PM2.5 ({UNIT})", "area": "Area", "band": "Level"},
                category_orders={"band": order}, color_discrete_map=band_colours,
                zoom=4.7, center={"lat": 13.2, "lon": 101.0}, height=620,
            )
            fig.update_traces(marker=dict(size=10, opacity=0.95))
            fig.update_layout(map_style="carto-positron", hovermode="closest",
                              legend=dict(y=0.99, x=0.01, yanchor="top", bgcolor="rgba(255,255,255,0.9)",
                                          title=None))
            plot(fig)
        with right, st.container(border=True):
            chart_heading("Highest readings now", f"PM2.5 in {UNIT}, latest hour")
            rows = "".join(
                f'<div class="pm-row"><div><div class="pm-row-name">{escape(r.name)}</div>'
                f'<div class="pm-row-area">{escape(r.area)}</div></div>'
                f'<div class="pm-row-val">{r.pm25:.0f}<span>{UNIT}</span>{chip(r.pm25)}</div></div>'
                for r in live.nlargest(10, "pm25").itertuples()
            )
            st.html(f'<div class="pm-list">{rows}</div>')
            with st.expander("All stations"):
                st.dataframe(live.sort_values("pm25", ascending=False)[["name", "area", "pm25", "band"]],
                             hide_index=True, width="stretch", height=300,
                             column_config={"name": "Station", "area": "Area", "band": "Level",
                                            "pm25": st.column_config.NumberColumn(f"PM2.5", format="%.1f")})

# ---------------------------------------------------------------- footer
st.html(f"""
<div class="pm-footer">
  <div>
    <h4>About the data</h4>
    History comes from the <a href="https://open-meteo.com/en/docs/air-quality-api" target="_blank">Open-Meteo Air Quality API</a>,
    which serves the Copernicus CAMS global model at roughly 40 km resolution. Model values are smoother than
    ground sensors and can under-state local peaks, especially in northern valleys during the burning season.
    Live readings come from <a href="http://air4thai.pcd.go.th/" target="_blank">Air4Thai</a>, run by the
    Pollution Control Department. Daily values are 24-hour means; days with fewer than 18 hourly values are left out.
  </div>
  <div>
    <h4>Project</h4>
    Built with Python, pandas, Plotly and Streamlit.<br>
    <a href="https://github.com/Padjaphon-boonchoo/thailand-pm25-dashboard" target="_blank">Source code on GitHub</a><br>
    Data {first_day:%b %Y} – {last_day:%b %Y}
  </div>
</div>
""")

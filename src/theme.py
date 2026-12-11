"""Visual system for the dashboard: colours, Plotly template and page CSS.

Series colours follow a colour-blind-checked categorical order. Each province keeps
the slot it was given while it stays selected, so adding or removing one province
never repaints the others.
"""

import plotly.graph_objects as go
import plotly.io as pio

INK = "#191919"
INK_2 = "#5f5f5c"
INK_3 = "#8a8a86"
GRID = "#ececea"
AXIS = "#c2c2be"
SURFACE = "#ffffff"
MUTED_BAR = "#d6d6d2"

# Categorical slots, fixed order (validated: adjacent CVD and normal-vision separation).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
MAX_SERIES = len(SERIES)

# Single-hue sequential ramp (light -> dark) for magnitude, and an ordinal subset for years.
SEQUENTIAL = ["#eef5fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORDINAL = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96"]

FONT = "IBM Plex Sans, IBM Plex Sans Thai, system-ui, sans-serif"


def assign_colours(selected: list[str], slots: dict[str, int]) -> dict[str, str]:
    """Give each selected province a stable colour slot. `slots` is mutated in place."""
    for name in list(slots):
        if name not in selected:
            del slots[name]
    for name in selected:
        if name not in slots:
            used = set(slots.values())
            slots[name] = next(i for i in range(MAX_SERIES) if i not in used)
    return {name: SERIES[slots[name]] for name in selected}


def _register_template() -> None:
    axis = dict(
        showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False,
        showline=False, ticks="", tickfont=dict(color=INK_2, size=12),
        title=dict(font=dict(color=INK_2, size=12)),
    )
    pio.templates["pm25"] = go.layout.Template(
        layout=dict(
            font=dict(family=FONT, color=INK, size=13),
            paper_bgcolor=SURFACE,
            plot_bgcolor=SURFACE,
            colorway=SERIES,
            margin=dict(l=8, r=8, t=8, b=8),
            xaxis={**axis, "showgrid": False, "showline": True, "linecolor": AXIS},
            yaxis=axis,
            legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom",
                        font=dict(color=INK_2, size=12), title=None, bgcolor="rgba(0,0,0,0)"),
            hoverlabel=dict(bgcolor=SURFACE, bordercolor=AXIS, font=dict(family=FONT, color=INK, size=12)),
            hovermode="x unified",
            barcornerradius=4,
            bargap=0.25,
            bargroupgap=0.08,
        )
    )
    pio.templates.default = "pm25"


_register_template()


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Sans+Thai:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1280px; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

/* Page header */
.pm-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #1b64be; margin: 0 0 6px; }
.pm-title { font-size: 30px; line-height: 1.2; font-weight: 600; color: #191919; margin: 0 0 6px; letter-spacing: -.01em; }
.pm-sub { font-size: 15px; color: #5f5f5c; margin: 0; max-width: 760px; line-height: 1.5; }
.pm-meta { font-size: 12.5px; color: #8a8a86; margin-top: 10px; }
.pm-meta span + span::before { content: "·"; margin: 0 8px; color: #c2c2be; }
.pm-rule { border: 0; border-top: 1px solid #e2e2de; margin: 22px 0 18px; }

/* KPI cards */
.pm-kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 6px 0 8px; }
.pm-kpi { background: #fff; border: 1px solid #e2e2de; border-radius: 8px; padding: 14px 16px 13px; }
.pm-kpi-label { font-size: 12.5px; color: #5f5f5c; margin-bottom: 6px; }
.pm-kpi-value { font-size: 28px; font-weight: 600; color: #191919; line-height: 1.15; letter-spacing: -.01em; }
.pm-kpi-unit { font-size: 13px; font-weight: 400; color: #8a8a86; margin-left: 4px; letter-spacing: 0; }
.pm-kpi-note { font-size: 12.5px; color: #8a8a86; margin-top: 6px; }
@media (max-width: 900px) { .pm-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* Status chip: colour + icon shape + label, never colour alone */
.pm-chip { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 500; color: #191919;
           border: 1px solid #e2e2de; border-radius: 999px; padding: 2px 9px 2px 7px; background: #fff; }
.pm-chip i { width: 8px; height: 8px; border-radius: 2px; display: inline-block; }

/* Chart cards */
.pm-chart-title { font-size: 16px; font-weight: 600; color: #191919; margin: 2px 0 2px; }
.pm-chart-sub { font-size: 13px; color: #5f5f5c; margin: 0 0 4px; }
.pm-note { font-size: 12.5px; color: #8a8a86; margin-top: 2px; }
div[data-testid="stVerticalBlockBorderWrapper"] { background: #fff; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 22px; border-bottom: 1px solid #e2e2de; }
.stTabs [data-baseweb="tab"] { padding: 10px 0; font-size: 14px; font-weight: 500; color: #5f5f5c; }
.stTabs [aria-selected="true"] { color: #191919; }

/* Station list */
.pm-list { display: flex; flex-direction: column; }
.pm-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 9px 0; border-bottom: 1px solid #ececea; }
.pm-row:last-child { border-bottom: 0; }
.pm-row-name { font-size: 13.5px; font-weight: 500; color: #191919; line-height: 1.3; }
.pm-row-area { font-size: 12px; color: #8a8a86; line-height: 1.3; }
.pm-row-val { display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; color: #191919;
              white-space: nowrap; font-variant-numeric: tabular-nums; }
.pm-row-val > span:not(.pm-chip) { font-size: 11px; font-weight: 400; color: #8a8a86; margin-left: -4px; }

/* Footer */
.pm-footer { margin-top: 36px; padding-top: 18px; border-top: 1px solid #e2e2de; display: grid;
             grid-template-columns: 2fr 1fr; gap: 24px; font-size: 12.5px; color: #5f5f5c; line-height: 1.6; }
.pm-footer h4 { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: .06em; color: #191919; margin: 0 0 6px; }
.pm-footer a { color: #1b64be; text-decoration: none; }
.pm-footer a:hover { text-decoration: underline; }
</style>
"""

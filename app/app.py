# app/app.py — Part 1/3: scaffold + EU chart
import streamlit as st
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="EU Semi Shocks", layout="wide")
# --- Simple header banner ---
st.markdown(
    """
    <div style="
        background-color:#0F1116;
        color:white;
        padding:1.2rem;
        border-radius:0.5rem;
        text-align:center;
        font-size:1.4rem;
        font-weight:600;
        letter-spacing:0.3px;">
        🇪🇺 EU Semiconductor Dashboard — Prices, Production & Global Shocks (2018–2025)
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown("")  # spacing


PROC = Path(__file__).resolve().parents[1] / "data" / "processed"
PANEL_PATH = PROC / "panel.parquet"

EVENTS = {
    "2018-07 — US Sec.301 tariffs": "2018-07-31",
    "2020-03 — WHO COVID": "2020-03-31",
    "2022-02 — Russia–Ukraine invasion": "2022-02-28",
    "2022-10 — US export controls": "2022-10-31",
    "2023-09 — EU Chips Act": "2023-09-30",
}

@st.cache_data(show_spinner=False)
def load_panel(path: Path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    # guards
    need = {"geo","date","ppi_yoy","ipi_yoy"}
    missing = need - set(df.columns)
    assert not missing, f"Missing columns: {missing}"
    return df

def eu_baseline(df: pd.DataFrame) -> pd.DataFrame:
    eu = (df.groupby("date", as_index=False)[["ppi_yoy","ipi_yoy"]]
            .mean()
            .rename(columns={"ppi_yoy":"eu_ppi_yoy","ipi_yoy":"eu_ipi_yoy"}))
    return eu

def plot_eu(eu: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=eu["date"], y=eu["eu_ppi_yoy"], mode="lines", name="EU PPI YoY (%)",
        hovertemplate="%{x|%Y-%m} • PPI YoY: %{y:.1f}%<extra></extra>"
    ))
    fig.add_trace(go.Scatter(
        x=eu["date"], y=eu["eu_ipi_yoy"], mode="lines", name="EU IPI YoY (%)",
        hovertemplate="%{x|%Y-%m} • IPI YoY: %{y:.1f}%<extra></extra>"
    ))
    for label, d in EVENTS.items():
        fig.add_vline(x=pd.Timestamp(d), line_width=1, line_dash="dot")
        fig.add_annotation(x=pd.Timestamp(d), y=1, xref="x", yref="paper",
                           text=label, showarrow=False, yanchor="bottom", textangle=90)
    fig.update_layout(
        title="EU (mean) Semiconductor PPI vs IPI — YoY (%) with Event Markers",
        xaxis_title="Month", yaxis_title="YoY change (%)",
        hovermode="x unified", legend_title="Series", template="plotly_white",
    )
    return fig
# --- Event helpers (paste above the UI section)
def event_window(df: pd.DataFrame, event_date: str, pre: int = 12, post: int = 12) -> pd.DataFrame:
    """Compute 12m pre/post averages and deltas of YoY metrics by geo."""
    event_dt = pd.Timestamp(event_date)
    pre_start = event_dt - pd.DateOffset(months=pre)
    post_end  = event_dt + pd.DateOffset(months=post)
    sub = df.query("date >= @pre_start and date <= @post_end").copy()

    rows = []
    for geo, g in sub.groupby("geo"):
        pre_m  = (g["date"] < event_dt) & (g["date"] >= pre_start)
        post_m = (g["date"] > event_dt) & (g["date"] <= post_end)
        pre_ppi, post_ppi = g.loc[pre_m, "ppi_yoy"].mean(),  g.loc[post_m, "ppi_yoy"].mean()
        pre_ipi, post_ipi = g.loc[pre_m, "ipi_yoy"].mean(),  g.loc[post_m, "ipi_yoy"].mean()
        rows.append({
            "geo": geo,
            "mean_pre_ppi": pre_ppi, "mean_post_ppi": post_ppi, "delta_ppi_pct": (post_ppi - pre_ppi),
            "mean_pre_ipi": pre_ipi, "mean_post_ipi": post_ipi, "delta_ipi_pct": (post_ipi - pre_ipi),
        })
    return pd.DataFrame(rows)

def plot_event_bars(ev_df: pd.DataFrame, event_label: str):
    import plotly.graph_objects as go
    ev = ev_df.sort_values("delta_ppi_pct", ascending=True)
    geos = ev["geo"].tolist()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=ev["delta_ppi_pct"], y=geos, orientation="h",
        name="Δ PPI YoY (pp) post − pre",
        customdata=ev[["mean_pre_ppi","mean_post_ppi"]].values,
        hovertemplate="Country: %{y}<br>ΔPPI: %{x:.2f} pp<br>Pre: %{customdata[0]:.2f}% • Post: %{customdata[1]:.2f}%<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=ev["delta_ipi_pct"], y=geos, orientation="h",
        name="Δ IPI YoY (pp) post − pre",
        customdata=ev[["mean_pre_ipi","mean_post_ipi"]].values,
        hovertemplate="Country: %{y}<br>ΔIPI: %{x:.2f} pp<br>Pre: %{customdata[0]:.2f}% • Post: %{customdata[1]:.2f}%<extra></extra>",
    ))
    fig.update_layout(
        barmode="group",
        title=f"Pre vs Post (12m) — {event_label}",
        xaxis_title="Change in YoY percentage points (post − pre)",
        yaxis_title="Country",
        template="plotly_white",
        legend_title="Metric",
        hovermode="y"
    )
    return fig
# --- Country lines helper
import plotly.express as px

def plot_country_yoy(df: pd.DataFrame, metric: str = "ppi_yoy"):
    """Line chart of YoY (%) for selected countries; metric in {'ppi_yoy','ipi_yoy'}."""
    label = "PPI YoY (%)" if metric == "ppi_yoy" else "IPI YoY (%)"
    title = f"{label} — Selected Countries"
    fig = px.line(
        df.sort_values(["geo","date"]),
        x="date", y=metric, color="geo",
        labels={"date":"Month", metric:label},
        hover_data={"geo":True, "date":"|%Y-%m", metric:":.1f"},
        title=title,
    )
    # add event markers
    for label_txt, d in EVENTS.items():
        fig.add_vline(x=pd.Timestamp(d), line_width=1, line_dash="dot")
        fig.add_annotation(x=pd.Timestamp(d), y=1, xref="x", yref="paper",
                           text=label_txt, showarrow=False, yanchor="bottom", textangle=90)
    fig.update_layout(template="plotly_white", hovermode="x unified", legend_title="Country")
    return fig
# --- Compare helper: scatter of post-event averages (12m)
import plotly.express as px

def build_event_scatter(df: pd.DataFrame, event_label: str, event_date: str, geos: list[str]):
    ev = event_window(df.query("geo in @geos"), event_date, pre=12, post=12).dropna()
    if ev.empty:
        return None, None
    corr = ev["delta_ppi_pct"].corr(ev["delta_ipi_pct"])  # alt: avg_post_* if you prefer levels
    # use post averages instead of deltas? swap columns below to "avg_post_ppi_yoy"/"avg_post_ipi_yoy"
    fig = px.scatter(
        ev,
        x="delta_ppi_pct", y="delta_ipi_pct", text="geo",
        labels={"delta_ppi_pct":"Δ PPI YoY (pp, post−pre)", "delta_ipi_pct":"Δ IPI YoY (pp, post−pre)"},
        title=f"Price vs Production shift — {event_label}<br>12m post − 12m pre (corr = {corr:.2f})",
        hover_data={"geo":True, "delta_ppi_pct":":.2f", "delta_ipi_pct":":.2f",
                    "mean_pre_ppi":":.2f", "mean_post_ppi":":.2f",
                    "mean_pre_ipi":":.2f", "mean_post_ipi":":.2f"},
    )
    fig.update_traces(textposition="top center")
    fig.update_layout(template="plotly_white")
    return fig, ev

# --- Heatmap helper: pivot YoY to country × month grid
import numpy as np
import plotly.express as px

def build_heatmap(df: pd.DataFrame, geos: list[str], metric: str = "ppi_yoy", clip: float = 60.0, months_filter: list[str] | None = None):
    import numpy as np
    import plotly.express as px

    if not geos:
        return None, None

    sub = df.query("geo in @geos").copy()
    if sub.empty:
        return None, None

    sub["month"] = sub["date"].dt.to_period("M").astype(str)
    mat = sub.pivot_table(index="geo", columns="month", values=metric, aggfunc="mean")

    # NEW: if an event window is supplied, limit columns to those months
    if months_filter is not None and len(months_filter) > 0:
        mat = mat.reindex(columns=months_filter)

    mat = mat.reindex(index=sorted(geos))  # keep sidebar order-ish
    mat_clipped = mat.clip(lower=-clip, upper=clip)
    mat_clipped = mat_clipped.reindex(sorted(mat_clipped.columns), axis=1)  # chronological columns

    title = f"Heatmap — { 'PPI' if metric=='ppi_yoy' else 'IPI' } YoY (%) • clipped to ±{int(clip)}"
    if months_filter is not None:
        title += " • Event window"

    fig = px.imshow(
        mat_clipped,
        aspect="auto",
        color_continuous_scale="RdBu_r",
        origin="upper",
        labels=dict(color="YoY (%)"),
        title=title,
    )
    fig.update_traces(hovertemplate="Country: %{y}<br>Month: %{x}<br>YoY: %{z:.1f}%<extra></extra>")
    fig.update_layout(template="plotly_white")
    return fig, mat_clipped

# --- Export helpers
def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")

def to_parquet_bytes(df: pd.DataFrame) -> bytes:
    import io
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    buf.seek(0)
    return buf.read()

@st.cache_data(show_spinner=False)
def eu_baseline(df: pd.DataFrame) -> pd.DataFrame:
    # df must already be date-filtered
    return (
        df.groupby("date", as_index=False)[["ppi_yoy","ipi_yoy"]]
          .mean()
          .rename(columns={"ppi_yoy":"eu_ppi_yoy","ipi_yoy":"eu_ipi_yoy"})
    )

@st.cache_data(show_spinner=False)
def filter_panel(df: pd.DataFrame, start_dt: pd.Timestamp, end_dt: pd.Timestamp) -> pd.DataFrame:
    out = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)].copy()
    # memory-friendly dtypes
    out["geo"] = out["geo"].astype("category")
    return out

@st.cache_data(show_spinner=False)
def event_table_cached(df: pd.DataFrame, event_date: str, geos: tuple[str, ...], pre: int, post: int) -> pd.DataFrame:
    # df is already date-filtered; geos must be a tuple to be hashable
    sub = df[df["geo"].isin(geos)].copy()
    return event_window(sub, event_date, pre=pre, post=post)

# -------- UI --------
#st.title(f":bar_chart: EU Semiconductor Shocks Dashboard")


panel = load_panel(PANEL_PATH)

with st.sidebar:
    st.header("Controls")
    min_dt, max_dt = panel["date"].min(), panel["date"].max()
    date_range = st.slider(
        "Date range", min_value=min_dt.to_pydatetime(),
        max_value=max_dt.to_pydatetime(),
        value=(min_dt.to_pydatetime(), max_dt.to_pydatetime()),
        format="YYYY-MM"
    )
    geos_all = sorted(panel["geo"].unique().tolist())
    geos_sel = st.multiselect("Countries", geos_all, default=geos_all[:5])
    event_pick = st.selectbox("Event", list(EVENTS.keys()))


# filter by date
start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
panel_f = filter_panel(panel, start_dt, end_dt)

# Tabs
tab_overview, tab_prices, tab_production, tab_events, tab_countries, tab_compare, tab_heatmap, tab_methods = st.tabs(
    ["Overview", "Prices", "Production", "Events", "Countries", "Compare", "Heatmap", "Methods"]
)
with tab_prices:
    st.subheader("Prices — PPI YoY (%)")
    if not geos_sel:
        st.info("Select at least one country in the sidebar.")
    else:
        sub = panel_f.query("geo in @geos_sel").copy()
        fig_prices = plot_country_yoy(sub, metric="ppi_yoy")  # uses the helper you added earlier
        st.plotly_chart(
            fig_prices,
            use_container_width=True,
            key=f"prices_ppi_{'-'.join(geos_sel)}"
        )

    st.caption("Shows PPI YoY (%) for selected countries with event markers.")

with tab_production:
    st.subheader("Production — IPI YoY (%)")
    if not geos_sel:
        st.info("Select at least one country in the sidebar.")
    else:
        sub = panel_f.query("geo in @geos_sel").copy()
        fig_prod = plot_country_yoy(sub, metric="ipi_yoy")
        st.plotly_chart(
            fig_prod,
            use_container_width=True,
            key=f"production_ipi_{'-'.join(geos_sel)}_{panel_f['date'].min()}_{panel_f['date'].max()}"
        )
    st.caption("Shows IPI YoY (%) for selected countries with event markers.")

with tab_events:
    st.subheader("Event study — 12m pre vs 12m post")
    picked_label = event_pick
    picked_date = EVENTS[picked_label]

    # filter to selected countries from sidebar
    panel_ev = panel_f.query("geo in @geos_sel").copy()

    ev_df = event_table_cached(panel_f, picked_date, tuple(geos_sel), pre=12, post=12)
    if ev_df.empty:
        st.warning("No data in the selected window. Try widening the date range or changing the event.")
    else:
        fig_ev = plot_event_bars(ev_df, picked_label)
        st.plotly_chart(
            fig_ev,
            use_container_width=True,
            key=f"events_bars_{EVENTS[event_pick]}"
        )
        # Optional: export the current event table
        st.download_button(
            "⬇Download event table (CSV)",
            data=to_csv_bytes(ev_df),
            file_name=f"event_{EVENTS[event_pick]}_{'-'.join(geos_sel)}.csv",
            mime="text/csv",
            key=f"dl_event_csv_{EVENTS[event_pick]}",
        )

    st.caption("Note: Δ values are post-12m minus pre-12m averages of YoY (%). Hover bars for details.")

with tab_countries:
    st.subheader("Country YoY lines")
    if not geos_sel:
        st.info("Select at least one country in the sidebar.")
    else:
        sub = panel_f.query("geo in @geos_sel").copy()

        m = st.radio("Metric", ["Prices (PPI YoY)", "Production (IPI YoY)"], horizontal=True)
        metric = "ppi_yoy" if m.startswith("Prices") else "ipi_yoy"

        fig = plot_country_yoy(sub, metric=metric)
        st.plotly_chart(
            fig,
            use_container_width=True,
            key=f"countries_{'-'.join(geos_sel)}_{metric}"
        )

    st.caption("Tip: toggle legend entries to isolate a country; use box-select to zoom months.")

with tab_overview:
    col1, col2, col3 = st.columns(3)
    # simple KPIs
    latest = panel_f["date"].max()
    eu_now = eu_baseline(panel_f).query("date == @latest")
    k_ppi = float(eu_now["eu_ppi_yoy"]) if not eu_now.empty else float("nan")
    k_ipi = float(eu_now["eu_ipi_yoy"]) if not eu_now.empty else float("nan")
    col1.metric("Latest month", latest.strftime("%Y-%m"))
    col2.metric("EU PPI YoY (%)", f"{k_ppi:.1f}" if pd.notna(k_ppi) else "—")
    col3.metric("EU IPI YoY (%)", f"{k_ipi:.1f}" if pd.notna(k_ipi) else "—")
    # Export current filtered panel (moved here so panel_f is defined)
    c1, c2 = st.columns(2)
    csv_bytes = to_csv_bytes(panel_f)
    pq_bytes = to_parquet_bytes(panel_f)

    st.plotly_chart(
        plot_eu(eu_baseline(panel_f)),
        use_container_width=True,
        key="overview_eu"
    )
    st.caption("Tip: use the toolbar to pan/zoom; hover to compare series by month.")

with tab_compare:
    st.subheader("Compare — Price vs Production shift (12m post − pre)")
    picked_label = event_pick
    picked_date = EVENTS[picked_label]

    if not geos_sel:
        st.info("Select at least one country in the sidebar.")
    else:
        fig_cmp, df_cmp = build_event_scatter(panel_f, picked_label, picked_date, geos_sel)
        if fig_cmp is None:
            st.warning("Not enough data for this event window. Try a different date range or event.")
        else:
            st.plotly_chart(
                fig_cmp,
                use_container_width=True,
                key=f"compare_scatter_{EVENTS[event_pick]}_{'-'.join(geos_sel)}"
            )
            with st.expander("Show table"):
                st.dataframe(
                    df_cmp.set_index("geo")[[
                        "mean_pre_ppi","mean_post_ppi","delta_ppi_pct",
                        "mean_pre_ipi","mean_post_ipi","delta_ipi_pct"
                    ]].round(2)
                )
    st.caption("Each point is a country. Axes show change in YoY (percentage points) 12 months after the event vs 12 months before.")

with tab_prices:  # <-- keep your existing Prices block; this is just a marker in your file
    pass  # (this line is just to show position; do not add it if Prices already exists)

with tab_compare:  # same note as above
    pass

# --- New Heatmap tab content
with tab_countries:  # do not remove your existing Countries tab; keep it above
    pass

# Add a new tab section if you prefer a distinct tab name:
# If you want "Heatmap" as its own tab, ensure your tabs list includes it;
# otherwise, place this inside whichever tab name you chose for heatmaps.
# Assuming you want a separate Heatmap tab, update your tabs declaration to include it:
# tab_overview, tab_prices, tab_production, tab_events, tab_countries, tab_compare, tab_heatmap, tab_methods = st.tabs([...,"Heatmap","Methods"])

with tab_heatmap:
    st.subheader("Heatmap — YoY by Country × Month")
    if not geos_sel:
        st.info("Select at least one country in the sidebar.")
    else:
        metric_choice = st.radio("Metric", ["Prices (PPI YoY)", "Production (IPI YoY)"], horizontal=True, key="hm_metric")
        metric = "ppi_yoy" if metric_choice.startswith("Prices") else "ipi_yoy"
        clip_val = st.slider("Clip values (±)", min_value=20, max_value=100, value=60, step=5, key="hm_clip")

        # NEW: event-aware window
        focus_evt = st.checkbox("Focus on event window (pre/post months)", value=True, key="hm_evt_focus")
        months_filter = None
        if focus_evt:
            pre_m = st.slider("Months before event", 3, 18, 12, key="hm_pre")
            post_m = st.slider("Months after event", 3, 18, 12, key="hm_post")
            picked_label = event_pick
            picked_date = pd.Timestamp(EVENTS[picked_label])
            pre_start = (picked_date - pd.DateOffset(months=pre_m)).to_period("M")
            post_end  = (picked_date + pd.DateOffset(months=post_m)).to_period("M")
            months_filter = [p.strftime("%Y-%m") for p in pd.period_range(pre_start, post_end, freq="M")]

        fig_hm, mat = build_heatmap(panel_f, geos_sel, metric=metric, clip=float(clip_val), months_filter=months_filter)
        if fig_hm is None:
            st.warning("No data to display for current filters.")
        else:
            st.plotly_chart(
                fig_hm,
                use_container_width=True,
                key=f"heatmap_{metric}_{'-'.join(geos_sel)}_{panel_f['date'].min()}_{panel_f['date'].max()}_{clip_val}_{event_pick}_{months_filter[0] if months_filter else 'full'}"
            )
            with st.expander("Show values (clipped)"):
                st.dataframe(mat.round(1))

    st.caption("Toggle 'Focus on event window' to limit months to the selected event's pre/post range.")

with tab_methods:
    st.subheader("Methods & Documentation")

    st.markdown("""
### 1) Data Source
- **Eurostat Short-Term Statistics (STS)**  
  - **Producer Prices (PPI):** `STS_INPPD_M` — domestic producer price index.  
  - **Industrial Production (IPI):** `STS_INPR_M` — industrial production volume index.  
- **Filters (common to both):**  
  - `nace_r2 = "C261"` (Electronic components & boards — NACE C26.1)  
  - `s_adj = "NSA"` (not seasonally adjusted)  
  - `unit = "I21"` (index base **2021 = 100**)  
  - **Frequency:** Monthly  
- **Geographies:** Countries with **continuous coverage** from 2018-01 to the latest common month (after inner join on `geo, date`).  
- **Time span:** 2018-01 → 2023-11 (latest common period).

---

### 2) Cleaning & Feature Engineering (final panel)
**Pipeline summary (Steps 1–4 in this project):**
1. **Load** and subset relevant columns → `geo, TIME_PERIOD, nace_r2, s_adj, unit, OBS_VALUE`.  
2. **Filter** to `C261 / NSA / I21`, convert `TIME_PERIOD` to **month-end datetime**, rename values to `ppi` / `ipi`.  
3. **Inner-join** on `geo, date` → matched PPI + IPI observations.  
4. **Keep only continuous countries** with no gaps across the full 2018–2023 window.  
5. **Feature creation:**  
   - `ppi_yoy = pct_change(12)*100`  
   - `ipi_yoy = pct_change(12)*100`  
   - `ppi_yoy_vol_12m`, `ipi_yoy_vol_12m` = 12-month rolling std (YoY volatility)  
   - `eu_ppi_yoy`, `eu_ipi_yoy` = monthly EU means (unweighted)  
   - `gap_ppi_yoy`, `gap_ipi_yoy` = country minus EU mean  
6. **Save:** `data/processed/panel.parquet` (columnar Parquet for speed).

**Final schema:**
| Column | Description |
|---------|--------------|
| geo | Country code (Eurostat style, e.g. EL = Greece) |
| date | Month-end timestamp |
| ppi / ipi | Raw index (2021 = 100) |
| ppi_yoy / ipi_yoy | Year-over-year change (%) |
| ppi_yoy_vol_12m / ipi_yoy_vol_12m | 12-month rolling std (YoY volatility) |
| eu_ppi_yoy / eu_ipi_yoy | EU mean YoY (%) |
| gap_ppi_yoy / gap_ipi_yoy | Country minus EU baseline (pp) |

---

### 3) Explanation of Metrics by Tab

**Overview**
- **Shows:** EU mean **PPI YoY** and **IPI YoY** with vertical event markers.  
- **Purpose:** Macro baseline to anchor all comparisons.  
- **Read:** Identify when both inflation and production shifts occur around global shocks.

**Prices / Production**
- **Shows:** Country lines for **PPI YoY** (prices) or **IPI YoY** (production).  
- **Purpose:** Compare dynamics across economies.  
- **Read:** Divergences → uneven inflation/production responses.

**Events**
- **Method:** `event_window(df, event_date, pre=12, post=12)`  
  - Calculates 12-month pre- vs post-event averages.  
  - Δ = post − pre (percentage-point change).  
- **Read:** Bars rank each country’s sensitivity.  
  - **+Δ PPI & −Δ IPI → supply squeeze.**  
  - **+Δ PPI & +Δ IPI → demand expansion.**

**Countries**
- **Shows:** Same YoY lines but with a radio toggle (PPI / IPI).  
- **Purpose:** Single-country diagnostics with event context.

**Compare**
- **Shows:** Scatter of Δ PPI vs Δ IPI (post − pre).  
- **Purpose:** Identify structural patterns and co-movement.  
- **Quadrants:**  
  - (+,+) = heat-up, (+,−) = supply shock, (−,+) = cool rebound, (−,−) = slowdown.  
- **Correlation:** displayed in title.

**Heatmap**
- **Shows:** Country × Month matrix of YoY (%) values.  
- **Clip:** limits to ± chosen threshold for readability.  
- **Event focus:** optional slider for pre/post months.  
- **Purpose:** Visual “wave” of inflation or production cycles.

**Gap vs EU**
- **Metric:** `gap_ppi_yoy` / `gap_ipi_yoy` = (country − EU mean).  
- **Purpose:** Detect countries running hotter/cooler than EU average.

**Volatility**
- **Metric:** 12-month rolling std of YoY (%).  
- **Purpose:** Show risk or instability level; spikes = turbulence.

---

### 4) Validation & Assumptions
- No imputation: missing months = drop that country.  
- First 12 months = NaN YoY by definition.  
- EU baseline = simple average (not GDP-weighted).  
- All series aligned to **month-end** dates for event precision.  
- Only **NSA (not seasonally adjusted)** indices used, so short-term noise is visible but educational.

---

### 5) Reproducibility
- **Raw:** `data/raw/STS_INPPD_M.csv`, `data/raw/STS_INPR_M.csv`  
- **Clean:** `data/processed/ppi_clean.parquet`, `ipi_clean.parquet`, `panel.parquet`  
- **Scripts:** `step1_ppi.py` → `step5_event_windows.py` → `app/app.py`  
- **Libraries:** pandas, numpy, plotly, streamlit, pyarrow  
- **Frequency:** monthly; base year 2021 = 100.  
- **Country coverage:** 7 continuous geos (DE, EL, ES, FR, IT, LT, TR).

---

### 6) Country Code Reference (Eurostat → Country)
| Code | Country | Notes |
|------|----------|-------|
| **DE** | Germany |  |
| **EL** | Greece *(Eurostat uses EL for Elláda)* |
| **ES** | Spain |  |
| **FR** | France |  |
| **IT** | Italy |  |
| **LT** | Lithuania |  |
| **TR** | Türkiye | non-EU reference economy |

---

**Interpretation tip:**  
> Prices (PPI) capture how semiconductor component costs evolve, while Production (IPI) reflects output levels.  
> Comparing both around global shocks (tariffs → COVID → Ukraine → export controls → EU Chips Act) reveals how price inflation and output volatility spread through the EU electronics ecosystem.
    """)

    st.info("Use the sidebar filters to reproduce each chart interactively. This tab documents how every metric and transformation in the dashboard was built from raw Eurostat data.")


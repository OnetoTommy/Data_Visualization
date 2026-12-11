"""Interactive dashboard: Which Car Brands Build the Most Reliable Vehicles?
Recalls and owner complaints in North America, 29 brands.

Run from the project root:
    python dashboard/app.py
then open http://127.0.0.1:8050 in a browser.

Reads the tables in data/processed/ produced by notebooks/01_cleaning.ipynb.
Charts and definitions follow notebooks/02_eda.ipynb.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go   # low-level Plotly API: we build each figure trace by trace
import plotly.io as pio             # used to register a shared chart theme (template)
from dash import Dash, Input, Output, dcc, html  # dcc = interactive components, html = page elements

# Folder with the cleaned tables: <project root>/data/processed/
# (built from this file's location, so the app works from any working directory)
P = Path(__file__).resolve().parent.parent / "data" / "processed"

# ---------------------------------------------------------------- style
# Same validated palette as 02_eda.ipynb
# Neutral colours: chart background, main text, secondary text, muted labels
SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"   # gridlines and axis lines
# Categorical colours, one per brand origin (checked to stay distinguishable for colour-blind viewers)
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
NEUTRAL = "#c3c2b7"                 # gray for brands/systems that are not selected
ORIGINS = ["Japan", "United States", "South Korea", "Europe"]
ORIGIN_COLORS = dict(zip(ORIGINS, [BLUE, ORANGE, AQUA, YELLOW]))  # e.g. {"Japan": BLUE, ...}
# Sequential light-to-dark blue scale, used by the heatmap (darker = larger share)
SEQ_SCALE = ["#e6f0fb", "#b6d5f8", "#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]

# A Plotly template = default styling applied to every figure, so each chart
# function does not have to repeat fonts, colours, gridlines, legend position, etc.
pio.templates["dashboard"] = go.layout.Template(layout=dict(
    font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", size=12, color=INK2),
    paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
    colorway=[BLUE, ORANGE, AQUA, YELLOW],
    xaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks=""),
    yaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks=""),
    legend=dict(orientation="h", y=-0.14, yanchor="top", x=0, title_text=""),
    hoverlabel=dict(bgcolor="white", font_color=INK, bordercolor=AXIS),
    margin=dict(l=60, r=30, t=16, b=60),
    bargap=0.25,
))
# Use Plotly's clean white theme with our template layered on top
pio.templates.default = "plotly_white+dashboard"
# Chart toolbar: hide the Plotly logo and the lasso/box-select tools (not useful here)
GRAPH_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

# ---------------------------------------------------------------- data
# All tables are loaded once when the app starts; callbacks only filter them in memory.
RECALL_YEARS = (2010, 2025)          # 2026 is a partial year
CMPL_YEARS = (2020, 2024)            # complaints & sales window

# Recalls: one row per recall campaign × brand (a campaign can cover e.g. Chevrolet and GMC)
RECALLS = pd.read_csv(P / "recalls_us.csv", parse_dates=["report_date"])
RECALLS = RECALLS[RECALLS.year.between(*RECALL_YEARS)]
# Recall systems: one row per campaign × brand × vehicle system (a recall can involve several systems)
RECALL_SYS = pd.read_csv(P / "recall_systems_us.csv", usecols=["campaign", "brand", "system", "year"])
RECALL_SYS = RECALL_SYS[RECALL_SYS.year.between(*RECALL_YEARS)]
# Complaints: one row per owner complaint; usecols loads only the columns the dashboard needs (saves memory)
CMPL = pd.read_csv(P / "complaints_us.csv",
                   usecols=["complaint_id", "brand", "origin", "model", "year", "crash", "fire",
                            "any_injury", "any_death"])
# A complaint is "severe" if it reports a crash, fire, injury or death (| = element-wise OR)
CMPL["severe"] = CMPL.crash | CMPL.fire | CMPL.any_injury | CMPL.any_death
# Complaint systems: one row per complaint × system (~380k rows). "category" dtype stores each
# repeated text value once, which makes this table smaller and its group-bys much faster.
CMPL_SYS = pd.read_csv(P / "complaint_systems_us.csv", usecols=["complaint_id", "brand", "system", "year"],
                       dtype={"brand": "category", "system": "category"})
# Canadian recalls: one row per Canadian recall × brand (used for Q5)
CANADA = pd.read_csv(P / "recalls_canada.csv")
CANADA = CANADA[CANADA.year.between(*RECALL_YEARS)]
# US sales: one row per brand × year (2020–2024); the denominator for all "per vehicle sold" rates
SALES = pd.read_csv(P / "brand_year_us.csv", usecols=["brand", "origin", "year", "units_sold", "is_estimate"])

# Lookup tables derived from the data
BRAND_ORIGIN = SALES.drop_duplicates("brand").set_index("brand").origin   # brand -> origin (a pandas Series)
BRANDS = sorted(BRAND_ORIGIN.index)                                        # the 29 brands, A–Z
ESTIMATED = set(SALES.loc[SALES.is_estimate.astype(bool), "brand"])        # brands with estimated sales (Tesla)
# Systems ordered from most to least complained about, for the System dropdown
SYSTEMS = [s for s in CMPL_SYS.system.value_counts().index if s != "Other / unknown"]
# 15 best-selling brands (2020–2024), shown as the heatmap rows
TOP15 = SALES.groupby("brand").units_sold.sum().sort_values(ascending=False).index[:15].tolist()


# ---------------------------------------------------------------- filtering helpers
def keep_brands(origins, brands, ignore):
    """Brands that pass the Origin and Brand filters."""
    keep = set(BRANDS)                       # start with every brand
    if "origin" not in ignore and origins:   # an empty dropdown means "all", so only filter when something is picked
        keep &= set(BRAND_ORIGIN[BRAND_ORIGIN.isin(origins)].index)   # &= keeps the intersection of the two sets
    if "brand" not in ignore and brands:
        keep &= set(brands)
    return keep


def filtered(f, ignore=()):
    """Apply the filter bar to every table. A chart passes the dimensions it plots in `ignore`.

    Year applies to recalls directly and to complaints/sales only inside 2020–2024.
    System keeps recalls/complaints that involve at least one of the selected systems.
    """
    years, origins, brands, systems = f      # current values of the four filter controls
    keep = keep_brands(origins, brands, ignore)
    y0, y1 = years if "year" not in ignore else RECALL_YEARS
    # Complaints and sales only exist for 2020–2024, so clip the chosen year range to that window
    cy0, cy1 = max(y0, CMPL_YEARS[0]), min(y1, CMPL_YEARS[1])
    # Boolean masks: keep rows inside the year range AND belonging to a kept brand
    r = RECALLS[RECALLS.year.between(y0, y1) & RECALLS.brand.isin(keep)]
    c = CMPL[CMPL.year.between(cy0, cy1) & CMPL.brand.isin(keep)]
    ca = CANADA[CANADA.year.between(y0, y1) & CANADA.brand.isin(keep)]
    s = SALES[SALES.year.between(cy0, cy1) & SALES.brand.isin(keep)]
    if "system" not in ignore and systems:
        # Recalls/complaints have their systems in separate tables: look up the IDs that
        # mention a selected system, then keep only those rows
        r = r[r.campaign.isin(RECALL_SYS.loc[RECALL_SYS.system.isin(systems), "campaign"])]
        c = c[c.complaint_id.isin(CMPL_SYS.loc[CMPL_SYS.system.isin(systems), "complaint_id"])]
        ca = ca[ca.system.isin(systems)]     # Canada has one system per recall, stored on the row itself
        # (sales are not filtered by system: every vehicle sold has every system)
    return dict(recalls=r, complaints=c, canada=ca, sales=s)


def empty(message="No data for the current filters"):
    """Placeholder figure with a centred message, shown when the filters leave no data."""
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(color=MUTED, size=13))
    fig.update_layout(xaxis_visible=False, yaxis_visible=False, height=300)
    return fig


def brand_colors(brands, selected):
    """One colour per brand: its origin colour if nothing is selected or it is selected, otherwise gray.
    This is how charts "highlight, don't hide" the selected brands."""
    return [ORIGIN_COLORS[BRAND_ORIGIN[b]] if not selected or b in selected else NEUTRAL for b in brands]


def split_by_selection(g, selected):
    """Yield (legend name, rows, colour): one trace per origin, plus one gray trace for unselected brands.
    Keeps legend swatches in origin colours even when some brands are grayed out."""
    on = g if not selected else g[g.index.isin(selected)]   # brands drawn in colour
    for o in ORIGINS:
        s = on[on.origin == o]
        if not s.empty:
            yield o, s, ORIGIN_COLORS[o]   # "yield" makes this a generator: the caller loops over the traces
    off = g[~g.index.isin(on.index)]       # ~ = NOT: the brands that were not selected
    if not off.empty:
        yield "Other brands", off, NEUTRAL


def origin_legend(fig):
    """Legend entries for origin colours on charts drawn as a single trace."""
    for o in ORIGINS:
        # An invisible trace (no data points) whose only purpose is to add a legend entry
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=o,
                                 marker=dict(size=10, color=ORIGIN_COLORS[o], symbol="square")))


def brand_rates(d):
    """Complaints and recalls per vehicle sold, per brand, over the filtered window."""
    # One row per brand; pandas aligns the four Series on the brand name
    g = pd.DataFrame({
        "complaints": d["complaints"].groupby("brand").size(),          # number of complaints
        "severe": d["complaints"].groupby("brand").severe.sum(),        # number of severe complaints (True counts as 1)
        # recalls counted only inside 2020–2024, so the numerator covers the same years as the sales
        "recalls": d["recalls"][d["recalls"].year.between(*CMPL_YEARS)].groupby("brand").size(),
        "sold": d["sales"].groupby("brand").units_sold.sum(),           # vehicles sold
    }).fillna(0)                 # a brand with no complaints/recalls gets 0, not NaN
    g = g[g.sold > 0]            # avoid dividing by zero
    g["per_100k"] = g.complaints / g.sold * 1e5          # complaints per 100,000 vehicles sold
    g["recalls_per_m"] = g.recalls / g.sold * 1e6        # recalls per 1,000,000 vehicles sold
    g["origin"] = BRAND_ORIGIN.reindex(g.index)          # attach each brand's origin for colouring
    return g


# ---------------------------------------------------------------- Q1 figures
# Every fig_* function takes the filtered tables `d` (from filtered()) and returns a Plotly figure.

def fig_recalls_year(d):
    """Bar chart: number of recall campaigns per year."""
    # A campaign shared by two brands appears twice in RECALLS; count it once
    camp = d["recalls"].drop_duplicates("campaign")
    if camp.empty:
        return empty()
    g = camp.groupby("year").size()      # Series: year -> number of campaigns
    # text = value label above each bar; cliponaxis=False stops the top label from being cut off.
    # hovertemplate sets the tooltip text; <extra></extra> hides the default trace-name box.
    fig = go.Figure(go.Bar(x=g.index, y=g.values, marker_color=BLUE, text=g.astype(int), textposition="outside",
                           cliponaxis=False, textfont_color=MUTED,
                           hovertemplate="%{x}: %{y} recall campaigns<extra></extra>"))
    # dtick=1 shows every year on the x-axis; tickangle tilts the labels so they fit
    fig.update_layout(yaxis_title="Recall campaigns", xaxis=dict(dtick=1, tickangle=-45), height=340,
                      showlegend=False)
    return fig


def fig_units_year(d, airbag_ids):
    """Stacked bars: millions of vehicles covered by recalls per year, air-bag recalls in orange."""
    # units_affected is a campaign-level number, so drop duplicates to avoid counting it twice
    camp = d["recalls"].drop_duplicates("campaign").copy()
    if camp.empty:
        return empty()
    camp["airbag"] = camp.campaign.isin(airbag_ids)   # True if the campaign involves air bags
    # Sum vehicles per (year, airbag) and convert to millions; unstack turns airbag True/False into two columns
    g = camp.groupby(["year", "airbag"]).units_affected.sum().div(1e6).unstack(fill_value=0)
    fig = go.Figure()
    # One bar trace per group; barmode="stack" below puts them on top of each other
    for flag, name, color in [(False, "All other recalls", BLUE), (True, "Air-bag recalls", ORANGE)]:
        if flag in g.columns:
            fig.add_trace(go.Bar(x=g.index, y=g[flag], name=name, marker=dict(color=color, line=dict(color=SURFACE, width=1)),
                                 hovertemplate=f"{name}<br>%{{x}}: %{{y:.1f}}M vehicles<extra></extra>"))
    fig.update_layout(barmode="stack", yaxis_title="Vehicles covered (millions)",
                      xaxis=dict(dtick=1, tickangle=-45), height=340)
    return fig


def fig_software(d):
    """Line chart: share of campaigns per year that are software defects / fixed over the air."""
    camp = d["recalls"].drop_duplicates("campaign")
    if camp.empty:
        return empty()
    # The mean of a True/False column is the share of True values (e.g. 0.14 = 14%)
    g = camp.groupby("year").agg(sw=("is_software", "mean"), ota=("ota_remedy", "mean"), n=("campaign", "size"))
    fig = go.Figure()
    for col, name, color in [("sw", "Defect is in software", BLUE), ("ota", "Fixed over the air", ORANGE)]:
        # customdata passes extra values to the tooltip: here the number of campaigns that year
        fig.add_trace(go.Scatter(x=g.index, y=g[col], name=name, mode="lines+markers", customdata=g.n,
                                 line=dict(color=color, width=2), marker=dict(size=8, line=dict(color=SURFACE, width=2)),
                                 hovertemplate=f"{name}<br>%{{x}}: %{{y:.1%}} of %{{customdata}} campaigns<extra></extra>"))
    # tickformat ".0%" shows 0.14 as 14%; "x unified" shows both lines in one tooltip per year
    fig.update_layout(yaxis=dict(tickformat=".0%", rangemode="tozero", title="Share of campaigns"),
                      xaxis=dict(dtick=1, tickangle=-45), height=340, hovermode="x unified")
    return fig


# ---------------------------------------------------------------- Q2 figures
def fig_brand_rate(d, selected):
    """Horizontal bars: complaints per 100k vehicles sold for every brand, best at the bottom."""
    g = brand_rates(d).sort_values("per_100k")
    if g.empty:
        return empty("No complaint/sales data for the selected years (complaints cover 2020–2024)")
    # Pooled average of all brands shown (total complaints / total sold), drawn as a dashed line
    avg = g.complaints.sum() / g.sold.sum() * 1e5
    labels = [b + ("*" if b in ESTIMATED else "") for b in g.index]   # mark estimated-sales brands with *
    # np.c_ stacks two columns side by side so the tooltip can show complaints and sold together
    fig = go.Figure(go.Bar(
        y=labels, x=g.per_100k, orientation="h", marker_color=brand_colors(g.index, selected),
        text=g.per_100k.round(0).astype(int), textposition="outside", cliponaxis=False, textfont_color=MUTED,
        customdata=np.c_[g.complaints, g.sold], showlegend=False,
        hovertemplate="%{y}<br>%{x:.0f} complaints per 100k sold<br>"
                      "%{customdata[0]:,.0f} complaints / %{customdata[1]:,.0f} sold<extra></extra>"))
    origin_legend(fig)    # the bars are one trace, so add the origin legend separately
    # Dashed vertical line at the average, with a small label at the top of the chart (yref="paper" = chart height 0–1)
    fig.add_vline(x=avg, line_dash="dash", line_color=MUTED, line_width=1)
    fig.add_annotation(x=avg, y=1, yref="paper", text=f"All shown: {avg:.0f}", showarrow=False,
                       xanchor="left", xshift=4, yanchor="bottom", font=dict(color=MUTED, size=11))
    # x range has 15% headroom for the value labels; height grows with the number of brands (22 px per bar)
    fig.update_layout(xaxis=dict(title="Complaints per 100,000 vehicles sold", range=[0, g.per_100k.max() * 1.15]),
                      height=max(320, 22 * len(g) + 120), margin=dict(l=110, t=30), legend=dict(y=-0.06))
    return fig


def fig_origin_rate(d):
    """Bars: complaints per 100k sold for each brand origin."""
    g = brand_rates(d)
    if g.empty:
        return empty()
    # Pool all brands of an origin: sum complaints and sales first, then divide
    # (not the average of the brand rates, which would give small brands too much weight)
    o = g.groupby("origin")[["complaints", "sold", "recalls"]].sum().reindex(ORIGINS).dropna()
    o["per_100k"] = o.complaints / o.sold * 1e5
    fig = go.Figure(go.Bar(x=o.index, y=o.per_100k, marker_color=[ORIGIN_COLORS[i] for i in o.index],
                           text=o.per_100k.round(0).astype(int), textposition="outside", cliponaxis=False,
                           textfont_color=MUTED, customdata=np.c_[o.complaints, o.sold],
                           hovertemplate="%{x}<br>%{y:.0f} per 100k<br>%{customdata[0]:,.0f} complaints / "
                                         "%{customdata[1]:,.0f} sold<extra></extra>"))
    fig.update_layout(yaxis=dict(title="Complaints per 100k sold", range=[0, o.per_100k.max() * 1.2]),
                      showlegend=False, height=340)
    return fig


def fig_scatter(d, selected):
    """Bubble chart: recalls per million sold (x, log scale) vs complaints per 100k sold (y)."""
    g = brand_rates(d)
    g = g[g.recalls > 0]      # a log axis cannot show 0
    if g.empty:
        return empty()
    # Bubble diameter from the square root of sales, so bubble AREA is proportional to sales (6–46 px)
    size = np.sqrt(g.sold / g.sold.max()) * 40 + 6
    fig = go.Figure()
    hover = ("%{text}<br>%{x:.1f} recalls per million sold<br>%{y:.0f} complaints per 100k sold"
             "<br>%{customdata:,.0f} sold<extra></extra>")
    # One trace per origin (+ a gray one for unselected brands) so the legend shows origin colours
    for name, s, color in split_by_selection(g, selected):
        fig.add_trace(go.Scatter(
            x=s.recalls_per_m, y=s.per_100k, mode="markers+text", name=name, text=s.index,
            textposition="top center", textfont=dict(size=10, color=MUTED),
            marker=dict(size=size[s.index], color=color, line=dict(color=SURFACE, width=1.5), opacity=0.85),
            customdata=s.sold, hovertemplate=hover))
    fig.update_layout(xaxis=dict(type="log", title="Recall campaigns per million sold (log scale)"),
                      yaxis_title="Complaints per 100k sold", height=420)
    return fig


# ---------------------------------------------------------------- Q3 figures
def fig_system_mix(d, selected):
    """Grouped bars: share of recall vs complaint mentions per vehicle system."""
    # System rows belonging to the recalls/complaints that survived the filters
    rs = RECALL_SYS[RECALL_SYS.campaign.isin(d["recalls"].campaign) & RECALL_SYS.brand.isin(d["recalls"].brand)]
    cs = CMPL_SYS[CMPL_SYS.complaint_id.isin(d["complaints"].complaint_id)]
    # value_counts(normalize=True) gives shares that sum to 1; a campaign counts once per system
    r = rs.drop_duplicates(["campaign", "system"]).system.value_counts(normalize=True)
    c = cs.system.value_counts(normalize=True)
    m = pd.DataFrame({"Recalls": r, "Complaints": c}).drop("Other / unknown", errors="ignore").fillna(0)
    if m.empty:
        return empty()
    m = m.sort_values("Complaints")      # biggest complaint category ends up at the top
    fig = go.Figure()
    for col, color in [("Recalls", BLUE), ("Complaints", ORANGE)]:
        # Selected systems keep their colour, the rest turn gray
        colors = [color if not selected or s in selected else NEUTRAL for s in m.index]
        fig.add_trace(go.Bar(y=m.index, x=m[col], name=col, orientation="h", marker_color=colors,
                             hovertemplate=f"{col}<br>%{{y}}: %{{x:.1%}}<extra></extra>"))
    fig.update_layout(barmode="group", bargroupgap=0.08, xaxis=dict(tickformat=".0%", title="Share of mentions"),
                      height=480, margin=dict(l=150))
    return fig


def fig_heatmap(d):
    """Heatmap: for each brand (row), the share of its complaints in each system (column)."""
    cs = CMPL_SYS[CMPL_SYS.complaint_id.isin(d["complaints"].complaint_id) & (CMPL_SYS.system != "Other / unknown")]
    # Rows = best-selling brands still in view; if none of them are (e.g. only Porsche selected), use what is left
    brands = [b for b in TOP15 if b in set(cs.brand)] or sorted(cs.brand.unique())[:15]
    cs = cs[cs.brand.isin(brands)]
    if cs.empty:
        return empty()
    # Count complaints per brand × system and pivot into a brand-by-system table
    # (observed=True skips category combinations that never occur)
    counts = cs.groupby(["brand", "system"], observed=True).size().unstack(fill_value=0)
    # Divide each row by its total so every row sums to 100%, then order rows by sales
    mat = counts.div(counts.sum(axis=1), axis=0).reindex(brands)
    mat = mat[mat.mean().sort_values(ascending=False).index]   # most common systems on the left
    # xgap/ygap draw thin white lines between cells; texttemplate prints the % in each cell
    fig = go.Figure(go.Heatmap(
        z=mat.values, x=mat.columns, y=mat.index, colorscale=SEQ_SCALE, xgap=2, ygap=2,
        text=(mat.values * 100).round(0).astype(int), texttemplate="%{text}", textfont=dict(size=10),
        hovertemplate="%{y} · %{x}<br>%{z:.1%} of its complaints<extra></extra>",
        colorbar=dict(title="Share", tickformat=".0%", thickness=10)))
    # autorange="reversed" puts the first brand (best seller) at the top instead of the bottom
    fig.update_layout(height=520, xaxis=dict(tickangle=-35, showgrid=False),
                      yaxis=dict(autorange="reversed", showgrid=False), margin=dict(l=110, b=120))
    return fig


def fig_spotlight(d, brand):
    """Grouped bars: the spotlight brand's complaint mix by system vs all brands in view."""
    cs = CMPL_SYS[CMPL_SYS.complaint_id.isin(d["complaints"].complaint_id) & (CMPL_SYS.system != "Other / unknown")]
    mine = cs[cs.brand == brand]
    if mine.empty:
        return empty(f"No complaints for {brand} with the current filters")
    # Two columns of shares: this brand, and every brand together (the benchmark)
    m = pd.DataFrame({brand: mine.system.value_counts(normalize=True),
                      "All brands in view": cs.system.value_counts(normalize=True)}).fillna(0)
    # Drop systems with no complaints at all (category dtype lists every system, even empty ones)
    m = m[m.sum(axis=1) > 0].drop("Other / unknown", errors="ignore")
    m = m.sort_values(brand)          # the brand's biggest problem area ends up at the top
    fig = go.Figure()
    # Benchmark in gray, the brand in its origin colour
    for col, color in [("All brands in view", NEUTRAL), (brand, ORIGIN_COLORS[BRAND_ORIGIN[brand]])]:
        fig.add_trace(go.Bar(y=m.index, x=m[col], name=col, orientation="h", marker_color=color,
                             hovertemplate=f"{col}<br>%{{y}}: %{{x:.1%}}<extra></extra>"))
    fig.update_layout(barmode="group", bargroupgap=0.08, xaxis=dict(tickformat=".0%", title="Share of complaints"),
                      height=460, margin=dict(l=150), legend=dict(traceorder="reversed"))
    return fig


def fig_models(d, brand):
    """Horizontal bars: the spotlight brand's 10 models with the most complaints."""
    c = d["complaints"][d["complaints"].brand == brand]
    if c.empty:
        return empty(f"No complaints for {brand} with the current filters")
    # Per model: complaint count (n) and share that are severe; keep the top 10, smallest first so the largest is on top
    g = c.groupby("model").agg(n=("complaint_id", "size"), severe=("severe", "mean")).nlargest(10, "n").sort_values("n")
    fig = go.Figure(go.Bar(y=g.index, x=g.n, orientation="h", marker_color=ORIGIN_COLORS[BRAND_ORIGIN[brand]],
                           text=g.n, textposition="outside", cliponaxis=False, textfont_color=MUTED,
                           customdata=g.severe,
                           hovertemplate="%{y}: %{x:,} complaints<br>%{customdata:.1%} severe<extra></extra>"))
    fig.update_layout(xaxis=dict(title="Complaints (raw count)", range=[0, g.n.max() * 1.18]), showlegend=False,
                      height=460, margin=dict(l=130))
    return fig


# ---------------------------------------------------------------- Q4 figures
def fig_severe(d, selected):
    """Horizontal bars: share of each brand's complaints that report a crash, fire, injury or death."""
    g = brand_rates(d)
    g = g[g.complaints >= 100]       # shares from very few complaints are too noisy to compare
    if g.empty:
        return empty("Not enough complaints (need ≥ 100 per brand)")
    g["share"] = g.severe / g.complaints
    g = g.sort_values("share")
    fig = go.Figure(go.Bar(
        y=g.index, x=g.share, orientation="h", marker_color=brand_colors(g.index, selected),
        text=[f"{v:.1%}" for v in g.share], textposition="outside", cliponaxis=False, textfont_color=MUTED,
        customdata=np.c_[g.severe, g.complaints], showlegend=False,
        hovertemplate="%{y}: %{x:.1%} severe<br>%{customdata[0]:,.0f} of %{customdata[1]:,.0f} complaints<extra></extra>"))
    origin_legend(fig)
    fig.update_layout(xaxis=dict(tickformat=".0%", title="Share of complaints with crash, fire, injury or death",
                                 range=[0, g.share.max() * 1.18]),
                      height=max(320, 22 * len(g) + 120), margin=dict(l=110), legend=dict(y=-0.06))
    return fig


def fig_lag(d):
    """Box plots: years from start of production to the recall, manufacturer- vs regulator-initiated."""
    # One row per campaign, only campaigns with a valid production date (lag_years not missing)
    camp = d["recalls"].drop_duplicates("campaign").dropna(subset=["lag_years"])
    if camp.empty:
        return empty()
    fig = go.Figure()
    for who, color in [("Manufacturer", BLUE), ("Regulator", ORANGE)]:
        s = camp[camp.initiator == who]
        if s.empty:
            continue
        # Box = middle 50% of campaigns, line = median; boxpoints=False hides individual outlier dots.
        # The label (<br><sup>…) adds a small second line with the count and median.
        fig.add_trace(go.Box(x=s.lag_years, name=f"{who}<br><sup>n={len(s):,} · median {s.lag_years.median():.1f} yrs</sup>",
                             marker_color=color, boxpoints=False, line_width=1.5, orientation="h",
                             hovertemplate="%{x:.1f} years<extra></extra>"))
    fig.update_layout(xaxis=dict(title="Years from start of production to recall report", rangemode="tozero"),
                      showlegend=False, height=340, margin=dict(l=170))
    return fig


# ---------------------------------------------------------------- Q5 figures
def fig_canada(d, selected):
    """Scatter: recall count per brand in the US (x) vs Canada (y), one dot per brand."""
    us = d["recalls"].groupby("brand").size()
    ca = d["canada"].groupby("brand").size()
    g = pd.DataFrame({"us": us, "ca": ca}).fillna(0)
    g = g[(g.us > 0) | (g.ca > 0)]      # drop brands with no recalls in either country
    if len(g) < 2:                       # a correlation needs at least two points
        return empty()
    rho = g.us.rank().corr(g.ca.rank())  # Spearman = Pearson on ranks
    mx = g.max().max() * 1.08            # same range on both axes, with 8% headroom
    fig = go.Figure()
    # Dashed diagonal y = x: dots on it have the same count in both countries
    fig.add_trace(go.Scatter(x=[0, mx], y=[0, mx], mode="lines", line=dict(dash="dash", color=NEUTRAL, width=1),
                             hoverinfo="skip", showlegend=False))
    g["origin"] = BRAND_ORIGIN.reindex(g.index)
    # label only the larger brands (and any selected ones) so the crowded lower-left stays readable
    big = g.us >= g.us.quantile(0.75)
    for name, s, color in split_by_selection(g, selected):
        labels = [b if big[b] or (selected and b in selected) else "" for b in s.index]
        fig.add_trace(go.Scatter(
            x=s.us, y=s.ca, mode="markers+text", name=name, text=labels, textposition="top center",
            textfont=dict(size=10, color=MUTED), customdata=s.index,
            marker=dict(size=11, color=color, line=dict(color=SURFACE, width=1.5)),
            hovertemplate="%{customdata}<br>US %{x:,.0f} · Canada %{y:,.0f}<extra></extra>"))
    # Print the correlation in the top-left corner of the chart
    fig.add_annotation(x=0.02, y=0.98, xref="paper", yref="paper", showarrow=False, xanchor="left",
                       text=f"Rank correlation (Spearman ρ) = {rho:.2f}", font=dict(color=INK2, size=12))
    fig.update_layout(xaxis=dict(title="US recall campaigns", range=[0, mx]),
                      yaxis=dict(title="Canada recalls", range=[0, mx]), height=440)
    return fig


# ---------------------------------------------------------------- layout
# The page is built from Dash components that become HTML elements. className values
# refer to the CSS rules in dashboard/assets/style.css (Dash loads assets/ automatically).

def card(graph_id, title, subtitle, note=None, full=False, extra=None):
    """A white card holding one chart: title, subtitle, optional extra control, the graph, optional note.
    `full=True` makes the card span the whole row; `graph_id` is what the callback writes the figure into."""
    return html.Div(className="card full" if full else "card", children=[
        html.H3(title),
        html.P(subtitle, className="subtitle"),
        extra,   # e.g. the spotlight brand dropdown; None is simply not rendered
        # dcc.Loading shows a small animated "dot" spinner while the chart is being updated
        dcc.Loading(dcc.Graph(id=graph_id, config=GRAPH_CONFIG), type="dot", color=BLUE),
        html.P(note, className="note") if note else None,
    ])


def section(tag, question, finding, cards, wide=False):
    """One research question: a tag (Q1…Q5), the question, its written finding, then a grid of chart cards."""
    return html.Section(className="section", children=[
        html.Div(className="section-head", children=[
            html.Span(tag, className="tag"),
            html.H2(question),
            html.P([html.Strong("Finding: "), finding], className="finding"),
        ]),
        html.Div(className="grid wide" if wide else "grid", children=cards),
    ])


def kpi(kpi_id, label):
    """A KPI tile: a big number (filled in by the callback through `kpi_id`) and a label under it."""
    return html.Div(className="kpi", children=[html.Div(id=kpi_id, className="kpi-value"),
                                               html.Div(label, className="kpi-label")])


# The written answer shown under each question (numbers come from notebooks/02_eda.ipynb,
# for the default view with no filters)
FINDINGS = {
    "q1": "Recalls are becoming more frequent: about 2.5× more campaigns per year in 2025 than in 2010–2012. "
          "The number of vehicles covered peaked in 2014–2016 because of the Takata air-bag recalls. "
          "Software is the new growth area: about 13–14% of recalls in 2024–2025 were software defects, "
          "and a growing share are fixed with over-the-air updates.",
    "q2": "Lexus (117) and Toyota (164) have the fewest complaints per 100k vehicles sold, less than half the "
          "average of 376; Chrysler, Dodge and Ford have the most. By origin, Japanese brands lead (266) ahead of "
          "European (343), American (450) and Korean (488). Recalls rank brands differently: European premium brands "
          "recall far more per vehicle but are not complained about more.",
    "q3": "Engines are the #1 owner complaint (17%) but only 5% of recalls; air bags and seat belts are the reverse. "
          "Most brands have one clear weak spot: engines for Kia and Hyundai, windshields for Subaru, driver "
          "assistance for Tesla, transmissions for Nissan, brakes for Ram. Toyota's complaints are the most evenly spread.",
    "q4": "Lexus, Toyota, BMW and Tesla have the highest share of complaints involving a crash, fire or injury "
          "(although few complaints overall). Defects that the regulator forces into a recall surface 7.6 years after "
          "production starts, vs 1.3 years when the manufacturer acts, and cover ~27× more vehicles.",
    "q5": "Yes. Recall counts per brand in Canada closely track the US (Spearman ρ = 0.92), so the conclusions "
          "do not depend on one country's data.",
}

# Create the Dash app; `title` is the browser-tab title, the viewport tag makes the page scale on phones/tablets
app = Dash(__name__, title="Auto Quality by Brand",
           meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}])

# The whole page, top to bottom: header, filter bar, KPI tiles, Q1–Q5 sections, footer.
# Charts start empty here; the callback below fills them in when the page loads.
app.layout = html.Div(className="page", children=[
    # --- header: title and one-line description
    html.Header(className="header", children=[
        html.H1("Which Car Brands Build the Most Reliable Vehicles?"),
        html.P(f"US safety recalls (2010–2025), US owner complaints and sales (2020–2024) and Canadian recalls "
               f"for {len(BRANDS)} major brands. Brand comparisons are per vehicle sold.", className="lede"),
    ]),

    # --- filter bar (sticky at the top of the screen via CSS). Each control has an id the callback listens to.
    html.Div(className="filters", children=[
        html.Div(className="filter wide-filter", children=[
            html.Label("Year"),
            # Two-handle slider for a year range; labels only every 5 years to keep it uncluttered
            dcc.RangeSlider(id="f-year", min=RECALL_YEARS[0], max=RECALL_YEARS[1], step=1, value=list(RECALL_YEARS),
                            marks={y: (str(y) if y % 5 == 0 or y == RECALL_YEARS[1] else "")
                                   for y in range(RECALL_YEARS[0], RECALL_YEARS[1] + 1)},
                            allowCross=False, tooltip={"placement": "bottom"}),
        ]),
        # Multi-select dropdowns; leaving one empty means "no filter" (all values)
        html.Div(className="filter", children=[
            html.Label("Brand origin"),
            dcc.Dropdown(id="f-origin", options=ORIGINS, multi=True, placeholder="All origins"),
        ]),
        html.Div(className="filter", children=[
            html.Label("Brand"),
            dcc.Dropdown(id="f-brand", options=BRANDS, multi=True, placeholder="All brands"),
        ]),
        html.Div(className="filter", children=[
            html.Label("Vehicle system"),
            dcc.Dropdown(id="f-system", options=SYSTEMS, multi=True, placeholder="All systems"),
        ]),
    ]),

    # --- headline numbers for the current filters
    html.Div(className="kpis", children=[
        kpi("k-recalls", "US recall campaigns"),
        kpi("k-units", "Vehicles covered by recalls"),
        kpi("k-complaints", "Owner complaints (2020–2024)"),
        kpi("k-rate", "Complaints per 100k sold"),
    ]),

    # --- one section per research question; the first argument of card() is the graph id
    section("Q1", "Are recalls becoming more frequent or larger?", FINDINGS["q1"], [
        card("g-recalls-year", "Recall campaigns per year", "US NHTSA safety recalls, by report year"),
        card("g-units-year", "Vehicles covered by recalls", "Millions of vehicles; air-bag recalls highlighted"),
        card("g-software", "Software defects and over-the-air fixes", "Share of recall campaigns each year", full=True),
    ]),

    section("Q2", "Once size is removed, which brands generate the most complaints?", FINDINGS["q2"], [
        card("g-brand-rate", "Complaints per 100,000 vehicles sold, by brand",
             "Owner complaints ÷ US sales, years in view within 2020–2024. *Tesla sales are third-party estimates",
             "Selected brands are highlighted; this chart ignores the Brand filter."),
        # "stack" puts two smaller cards on top of each other next to the tall brand chart
        html.Div(className="stack", children=[
            card("g-origin-rate", "Complaints per 100k sold, by brand origin", "All brands of each origin pooled"),
            card("g-scatter", "Recalls vs complaints, both per vehicle sold",
                 "Bubble size = vehicles sold; lower-left is better on both",
                 "Ignores the Brand filter (selected brands highlighted)."),
        ]),
    ]),

    section("Q3", "Which systems fail, and does each brand have its own weak spot?", FINDINGS["q3"], [
        card("g-system-mix", "What owners complain about vs what gets recalled",
             "Share of mentions by vehicle system", "Ignores the System filter (selected systems highlighted)."),
        card("g-heatmap", "Each brand's weak spots", "Share of each brand's complaints by system (rows sum to 100%); "
             "15 best-selling brands in view", "Ignores the System filter."),
        card("g-spotlight", "Brand spotlight: complaint mix vs all brands", "Pick a brand",
             "Ignores the Brand and System filters.",
             # Single-choice dropdown inside the card; it drives both spotlight charts
             extra=dcc.Dropdown(id="spot-brand", options=BRANDS, value="Toyota", clearable=False,
                                className="inline-dd")),
        card("g-models", "Brand spotlight: models with the most complaints", "Raw complaint counts, top 10 models",
             "Ignores the Brand filter; follows the spotlight brand."),
    ]),

    section("Q4", "Which brands have the most serious problems, and who catches defects?", FINDINGS["q4"], [
        card("g-severe", "How serious are the complaints?",
             "Share of each brand's complaints reporting a crash, fire, injury or death (brands with ≥ 100 complaints)",
             "Ignores the Brand filter (selected brands highlighted)."),
        card("g-lag", "How long until a defect is recalled?",
             "Years from start of production to the recall, by who started it (campaigns with a known production date)"),
    ]),

    section("Q5", "Do brands look the same in Canada?", FINDINGS["q5"], [
        card("g-canada", "Recalls per brand: United States vs Canada",
             "Each dot is a brand; dashed line = same count in both countries",
             "Ignores the Brand filter (selected brands highlighted).", full=True),
    ]),

    # --- footer: data sources and caveats
    html.Footer(className="footer", children=[
        html.P(["Data: ",
                html.A("NHTSA recalls and complaints", href="https://www.nhtsa.gov/nhtsa-datasets-and-apis"), ", ",
                html.A("Transport Canada recalls database",
                       href="https://open.canada.ca/data/en/dataset/1ec92326-47ef-4110-b7ca-959fab03f96d"),
                ", US sales by brand compiled from manufacturer sales releases (data/external/us_sales_by_brand.csv). "
                "Complaints are self-reported by owners and are not verified defects. Same-year sales approximate fleet "
                "size. Cleaning and analysis: notebooks/01_cleaning.ipynb, notebooks/02_eda.ipynb."]),
    ]),
])

# Campaign numbers of all air-bag recalls, computed once (used by the "vehicles covered" chart)
AIRBAG_IDS = set(RECALL_SYS.loc[RECALL_SYS.system == "Air bags", "campaign"])


# ---------------------------------------------------------------- callback (interactivity)
# A Dash callback connects controls to outputs: whenever any Input changes (a filter or the
# spotlight dropdown), Dash calls update() and puts each returned value into the matching
# Output, in the same order: 4 KPI numbers, then 13 figures.
@app.callback(
    Output("k-recalls", "children"), Output("k-units", "children"),
    Output("k-complaints", "children"), Output("k-rate", "children"),
    Output("g-recalls-year", "figure"), Output("g-units-year", "figure"), Output("g-software", "figure"),
    Output("g-brand-rate", "figure"), Output("g-origin-rate", "figure"), Output("g-scatter", "figure"),
    Output("g-system-mix", "figure"), Output("g-heatmap", "figure"),
    Output("g-spotlight", "figure"), Output("g-models", "figure"),
    Output("g-severe", "figure"), Output("g-lag", "figure"),
    Output("g-canada", "figure"),
    Input("f-year", "value"), Input("f-origin", "value"), Input("f-brand", "value"), Input("f-system", "value"),
    Input("spot-brand", "value"),
)
def update(years, origins, brands, systems, spot):
    """Recompute the KPIs and every chart for the current filter values (arguments = the Inputs, in order)."""
    f = (years, origins, brands, systems)
    # Shortcut: flt("brand") = the data with every filter applied EXCEPT the Brand filter
    flt = lambda *ignore: filtered(f, ignore)
    d = flt()                                   # all filters applied
    # KPI values, formatted as text (:, adds thousands separators)
    camp = d["recalls"].drop_duplicates("campaign")
    sold = d["sales"].units_sold.sum()
    kpis = [f"{len(camp):,}", f"{camp.units_affected.sum() / 1e6:,.1f}M", f"{len(d['complaints']):,}",
            f"{len(d['complaints']) / sold * 1e5:,.0f}" if sold else "–"]   # "–" if no sales in the years chosen
    # Charts that compare brands ignore the Brand filter and instead highlight the selected brands,
    # so you still see where a brand ranks among all the others
    no_brand = flt("brand")
    # *kpis unpacks the list into four separate return values
    return (
        *kpis,
        fig_recalls_year(d), fig_units_year(d, AIRBAG_IDS), fig_software(d),
        fig_brand_rate(no_brand, brands), fig_origin_rate(d), fig_scatter(no_brand, brands),
        # System charts ignore the System filter (they plot all systems, highlighting the selected ones)
        fig_system_mix(flt("system"), systems), fig_heatmap(flt("system")),
        # Spotlight follows its own dropdown, so the Brand/Origin filters must not remove the chosen brand
        fig_spotlight(flt("brand", "system", "origin"), spot), fig_models(flt("brand", "origin"), spot),
        fig_severe(no_brand, brands), fig_lag(d),
        fig_canada(no_brand, brands),
    )


# Start the local web server when the file is run directly (python dashboard/app.py).
# debug=False: no auto-reload or error overlay; set True while developing.
if __name__ == "__main__":
    app.run(debug=False, port=8050)

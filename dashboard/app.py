"""Interactive dashboard: The Data & AI Job Market — What Drives Salaries? (2020–2025)

Run from the project root:
    python dashboard/app.py
then open http://127.0.0.1:8050 in a browser.

Reads data/processed/salaries_clean.csv (produced by notebooks/01_cleaning.ipynb).
Charts and thresholds follow notebooks/02_eda.ipynb.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from dash import Dash, Input, Output, dcc, html

DATA = Path(__file__).resolve().parent.parent / "data" / "processed" / "salaries_clean.csv"

# ---------------------------------------------------------------- style
# Same validated palette as 02_eda.ipynb
SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
NEUTRAL = "#c3c2b7"
EXP_ORDER = ["Entry", "Mid", "Senior", "Executive"]
EXP_COLORS = dict(zip(EXP_ORDER, ["#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]))
SEQ_SCALE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
ARR_COLORS = {"On-site": BLUE, "Remote": ORANGE, "Hybrid": AQUA}
TREND_HIGHLIGHT = {"ML / AI Engineering": BLUE, "Data Science & Quant": ORANGE, "Analytics & BI": AQUA}
COUNTRY_HIGHLIGHT = {"United States": BLUE, "Canada": ORANGE, "United Kingdom": AQUA}
TREND_YEARS = [2022, 2023, 2024, 2025]

pio.templates["dashboard"] = go.layout.Template(layout=dict(
    font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", size=12, color=INK2),
    paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
    colorway=[BLUE, ORANGE, AQUA],
    xaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks=""),
    yaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks=""),
    legend=dict(orientation="h", y=-0.14, yanchor="top", x=0, title_text=""),
    hoverlabel=dict(bgcolor="white", font_color=INK, bordercolor=AXIS),
    margin=dict(l=60, r=30, t=16, b=60),
    bargap=0.25,
))
pio.templates.default = "plotly_white+dashboard"

GRAPH_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def k(v):
    """Format a dollar amount as $123k."""
    return f"${v / 1000:,.0f}k"


# ---------------------------------------------------------------- data
DF = pd.read_csv(DATA)
ROLE_FAMILIES = sorted(f for f in DF["role_family"].unique() if f != "Other / Unspecified")
YEAR_MIN, YEAR_MAX = int(DF["work_year"].min()), int(DF["work_year"].max())


def filtered(years, location, exps, roles, ignore=()):
    """Apply the filter bar. A chart passes the dimensions it plots in `ignore`."""
    d = DF
    if "year" not in ignore:
        d = d[d["work_year"].between(*years)]
    if "location" not in ignore and location != "All":
        d = d[d["is_us_company"] == (location == "US")]
    if "experience" not in ignore and exps:
        d = d[d["experience"].isin(exps)]
    if "role" not in ignore and roles:
        d = d[d["role_family"].isin(roles)]
    return d


def empty(message="Not enough records for the current filters"):
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(color=MUTED, size=13))
    fig.update_layout(xaxis_visible=False, yaxis_visible=False, height=300)
    return fig


# ---------------------------------------------------------------- figures
def fig_distribution(d):
    if len(d) < 30:
        return empty()
    counts, edges = np.histogram(d["salary_usd"].clip(upper=499_999), bins=np.arange(0, 510_000, 10_000))
    median = d["salary_usd"].median()
    fig = go.Figure(go.Bar(
        x=edges[:-1] + 5_000, y=counts, width=9_000, marker_color=BLUE,
        customdata=np.c_[edges[:-1], edges[1:]],
        hovertemplate="$%{customdata[0]:,.0f} – $%{customdata[1]:,.0f}<br>%{y:,} records<extra></extra>",
    ))
    fig.add_vline(x=median, line_color=INK, line_width=1)
    fig.add_annotation(x=median, y=counts.max(), text=f"Median {k(median)}", showarrow=False,
                       xanchor="left", xshift=6, font_color=INK)
    fig.update_layout(xaxis=dict(title="Salary (USD)", tickformat="$~s"), yaxis_title="Records",
                      showlegend=False, height=320)
    return fig


def fig_roles(d, selected):
    d = d[d["role_family"] != "Other / Unspecified"]
    g = d.groupby("role_family")["salary_usd"].agg(median="median", n="size")
    g = g[g["n"] >= 30].sort_values("median")
    if g.empty:
        return empty()
    colors = [BLUE if not selected or r in selected else NEUTRAL for r in g.index]
    fig = go.Figure(go.Bar(
        y=g.index, x=g["median"], orientation="h", marker_color=colors,
        text=[k(v) for v in g["median"]], textposition="outside", cliponaxis=False,
        customdata=g["n"], hovertemplate="%{y}<br>Median %{x:$,.0f}<br>%{customdata:,} records<extra></extra>",
    ))
    fig.update_layout(xaxis=dict(title="Median salary (USD)", tickformat="$~s", range=[0, g["median"].max() * 1.18]),
                      showlegend=False, height=380, margin=dict(l=190))
    return fig


def fig_experience(d, selected):
    g = d.groupby("experience")["salary_usd"].agg(median="median", n="size").reindex(EXP_ORDER)
    g = g[g["n"] >= 30]
    if g.empty:
        return empty()
    colors = [EXP_COLORS[e] if not selected or e in selected else NEUTRAL for e in g.index]
    step = g["median"].pct_change()
    labels = [k(v) if pd.isna(s) else f"{k(v)}<br>{s:+.0%}" for v, s in zip(g["median"], step)]
    fig = go.Figure(go.Bar(
        x=g.index, y=g["median"], marker_color=colors,
        text=labels, textposition="outside", cliponaxis=False,
        customdata=g["n"], hovertemplate="%{x}<br>Median %{y:$,.0f}<br>%{customdata:,} records<extra></extra>",
    ))
    fig.update_layout(yaxis=dict(title="Median salary (USD)", tickformat="$~s", range=[0, g["median"].max() * 1.25]),
                      showlegend=False, height=380)
    return fig


def fig_heatmap(d):
    d = d[d["role_family"] != "Other / Unspecified"]
    med = d.pivot_table(index="role_family", columns="experience", values="salary_usd", aggfunc="median")
    n = d.pivot_table(index="role_family", columns="experience", values="salary_usd", aggfunc="size")
    cols = [e for e in EXP_ORDER if e in med.columns]
    if not cols:
        return empty()
    med, n = med[cols], n[cols].reindex(med.index)
    med = med.where(n >= 30)
    sort_col = "Senior" if "Senior" in cols else cols[-1]
    med = med.dropna(how="all").sort_values(sort_col)
    if med.empty:
        return empty()
    n = n.loc[med.index]
    fig = go.Figure(go.Heatmap(
        z=med.values, x=cols, y=med.index, colorscale=SEQ_SCALE, xgap=2, ygap=2,
        text=[[k(v) if pd.notna(v) else "" for v in row] for row in med.values], texttemplate="%{text}",
        customdata=n.fillna(0).values,
        hovertemplate="%{y} · %{x}<br>Median %{z:$,.0f}<br>%{customdata:,.0f} records<extra></extra>",
        colorbar=dict(title="Median", tickformat="$~s", thickness=10),
    ))
    fig.update_layout(height=420, xaxis=dict(showgrid=False), yaxis=dict(showgrid=False), margin=dict(l=190))
    return fig


def _line(fig, x, y, name, color, n=None, width=2.5):
    fig.add_trace(go.Scatter(
        x=x, y=y, name=name, mode="lines+markers",
        line=dict(color=color, width=width), marker=dict(size=8, line=dict(color=SURFACE, width=2)),
        customdata=n, hovertemplate=f"{name}<br>%{{x}}: %{{y:$,.0f}}" +
                                    ("<br>%{customdata:,} records" if n is not None else "") + "<extra></extra>",
    ))
    last = pd.Series(list(y), index=list(x)).dropna()
    if not last.empty:
        fig.add_annotation(x=last.index[-1], y=last.iloc[-1], text=f"{name}  {k(last.iloc[-1])}", showarrow=False,
                           xanchor="left", xshift=10, font=dict(color=INK, size=12))


def fig_trend(d):
    d = d[d["work_year"] >= 2022]
    fig = go.Figure()
    for name, sub, color in [("US companies", d[d["is_us_company"]], BLUE), ("All companies", d, ORANGE)]:
        g = sub.groupby("work_year")["salary_usd"].agg(median="median", n="size").reindex(TREND_YEARS)
        g.loc[g["n"] < 100, "median"] = np.nan
        _line(fig, g.index, g["median"], name, color, g["n"])
    if not fig.data or all(pd.isna(t.y).all() for t in fig.data):
        return empty()
    fig.update_layout(xaxis=dict(tickvals=TREND_YEARS, range=[2021.8, 2026.3]),
                      yaxis=dict(title="Median salary (USD)", tickformat="$~s"),
                      height=360, hovermode="x unified")
    return fig


def fig_role_trend(d):
    d = d[d["work_year"] >= 2022]
    med = d.pivot_table(index="work_year", columns="role_family", values="salary_usd", aggfunc="median")
    n = d.pivot_table(index="work_year", columns="role_family", values="salary_usd", aggfunc="size")
    med = med.where(n >= 100).reindex(TREND_YEARS).drop(columns="Other / Unspecified", errors="ignore")
    if med.dropna(how="all").empty:
        return empty()
    fig = go.Figure()
    for fam in med.columns:
        if fam not in TREND_HIGHLIGHT:
            fig.add_trace(go.Scatter(x=med.index, y=med[fam], name=fam, mode="lines", showlegend=False,
                                     line=dict(color=NEUTRAL, width=1.5),
                                     hovertemplate=f"{fam}<br>%{{x}}: %{{y:$,.0f}}<extra></extra>"))
    for fam, color in TREND_HIGHLIGHT.items():
        if fam in med.columns:
            fig.add_trace(go.Scatter(x=med.index, y=med[fam], name=fam, mode="lines+markers",
                                     line=dict(color=color, width=2.5), marker=dict(size=8, line=dict(color=SURFACE, width=2)),
                                     hovertemplate=f"{fam}<br>%{{x}}: %{{y:$,.0f}}<extra></extra>"))
            last = med[fam].dropna()
            if not last.empty:
                fig.add_annotation(x=last.index[-1], y=last.iloc[-1], text=fam, showarrow=False,
                                   xanchor="left", xshift=10, font=dict(color=INK, size=12))
    fig.update_layout(xaxis=dict(tickvals=TREND_YEARS, range=[2021.8, 2026.5]),
                      yaxis=dict(title="Median salary (USD)", tickformat="$~s"), height=360)
    return fig


def fig_remote_share(d):
    if d.empty:
        return empty()
    share = pd.crosstab(d["work_year"], d["work_arrangement"], normalize="index")
    share = share.reindex(columns=list(ARR_COLORS), fill_value=0)
    n = d.groupby("work_year").size()
    fig = go.Figure()
    for arr, color in ARR_COLORS.items():
        fig.add_trace(go.Bar(
            x=share.index, y=share[arr], name=arr, marker=dict(color=color, line=dict(color=SURFACE, width=2)),
            text=[f"{v:.0%}" if v >= 0.08 else "" for v in share[arr]], textposition="inside",
            insidetextfont_color="white", hovertemplate=f"{arr}<br>%{{x}}: %{{y:.1%}}<extra></extra>",
        ))
    fig.update_layout(
        barmode="stack", bargap=0.35, height=380,
        xaxis=dict(tickvals=share.index, ticktext=[f"{y}<br><span style='font-size:10px;color:{MUTED}'>n={c:,}</span>"
                                                   for y, c in n.items()]),
        yaxis=dict(tickformat=".0%", title=""), legend=dict(y=-0.22), margin=dict(b=90))
    return fig


def fig_remote_pay(d):
    d = d[d["is_us_company"] & d["work_arrangement"].isin(["On-site", "Remote"])]
    arrangements = ["On-site", "Remote"]
    med = d.pivot_table(index="experience", columns="work_arrangement", values="salary_usd", aggfunc="median")
    n = d.pivot_table(index="experience", columns="work_arrangement", values="salary_usd", aggfunc="size")
    med = med.reindex(index=EXP_ORDER, columns=arrangements)
    n = n.reindex(index=EXP_ORDER, columns=arrangements)
    med = med.where(n >= 30).dropna(how="all")
    n = n.loc[med.index]
    if med.empty:
        return empty()
    fig = go.Figure()
    for arr in ["On-site", "Remote"]:
        fig.add_trace(go.Bar(
            x=med.index, y=med[arr], name=arr, marker_color=ARR_COLORS[arr],
            text=[k(v) if pd.notna(v) else "" for v in med[arr]], textposition="outside", cliponaxis=False,
            customdata=n[arr],
            hovertemplate=f"{arr} · %{{x}}<br>Median %{{y:$,.0f}}<br>%{{customdata:,}} records<extra></extra>",
        ))
    fig.update_layout(barmode="group", bargroupgap=0.08, height=380,
                      yaxis=dict(title="Median salary (USD)", tickformat="$~s", range=[0, np.nanmax(med.values) * 1.18]))
    return fig


def _by_country(d):
    return (d.groupby(["company_country", "company_country_iso3"])["salary_usd"]
            .agg(median="median", n="size").reset_index())


def fig_map(d):
    g = _by_country(d)
    g = g[g["n"] >= 50]
    if g.empty:
        return empty()
    fig = go.Figure(go.Choropleth(
        locations=g["company_country_iso3"], z=g["median"], text=g["company_country"], customdata=g["n"],
        colorscale=SEQ_SCALE, marker_line_color="white", marker_line_width=0.5,
        colorbar=dict(title="Median", tickformat="$~s", thickness=10),
        hovertemplate="%{text}<br>Median %{z:$,.0f}<br>%{customdata:,} records<extra></extra>",
    ))
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                    projection_rotation=dict(lon=0), lataxis_range=[-58, 85],
                    showcountries=True, countrycolor="white", landcolor="#f0efec", bgcolor=SURFACE)
    fig.update_layout(height=380, margin=dict(l=0, r=0, t=0, b=0))
    return fig


def fig_countries(d):
    g = _by_country(d)
    g = g[g["n"] >= 100].sort_values("median")
    if g.empty:
        return empty()
    us = g.loc[g["company_country"] == "United States", "median"]
    vs_us = g["median"] / us.iloc[0] - 1 if not us.empty else pd.Series(np.nan, index=g.index)
    fig = go.Figure(go.Bar(
        y=g["company_country"], x=g["median"], orientation="h",
        marker_color=[BLUE if c == "United States" else NEUTRAL for c in g["company_country"]],
        text=[k(v) for v in g["median"]], textposition="outside", cliponaxis=False,
        customdata=np.c_[g["n"], vs_us],
        hovertemplate="%{y}<br>Median %{x:$,.0f}<br>%{customdata[0]:,} records<br>%{customdata[1]:+.0%} vs US<extra></extra>",
    ))
    fig.update_layout(xaxis=dict(title="Median salary (USD)", tickformat="$~s", range=[0, g["median"].max() * 1.18]),
                      height=max(260, 26 * len(g) + 80), showlegend=False, margin=dict(l=120))
    return fig


def fig_country_exp(d):
    d = d[d["company_country"].isin(COUNTRY_HIGHLIGHT)]
    med = d.pivot_table(index="experience", columns="company_country", values="salary_usd", aggfunc="median")
    n = d.pivot_table(index="experience", columns="company_country", values="salary_usd", aggfunc="size")
    med = med.where(n >= 30).reindex(EXP_ORDER)
    if med.dropna(how="all").empty:
        return empty()
    fig = go.Figure()
    for country, color in COUNTRY_HIGHLIGHT.items():
        if country in med.columns:
            _line(fig, med.index, med[country], country, color, n.reindex(EXP_ORDER)[country], width=2)
    fig.update_layout(yaxis=dict(title="Median salary (USD)", tickformat="$~s", rangemode="tozero"),
                      xaxis=dict(range=[-0.3, 4.2]), height=380, hovermode="x unified")
    return fig


# ---------------------------------------------------------------- layout
def card(graph_id, title, subtitle, note=None, full=False):
    return html.Div(className="card full" if full else "card", children=[
        html.H3(title),
        html.P(subtitle, className="subtitle"),
        dcc.Loading(dcc.Graph(id=graph_id, config=GRAPH_CONFIG), type="dot", color=BLUE),
        html.P(note, className="note") if note else None,
    ])


def section(tag, question, finding, cards, wide=False):
    return html.Section(className="section", children=[
        html.Div(className="section-head", children=[
            html.Span(tag, className="tag"),
            html.H2(question),
            html.P([html.Strong("Finding: "), finding], className="finding"),
        ]),
        html.Div(className="grid wide" if wide else "grid", children=cards),
    ])


def kpi(kpi_id, label):
    return html.Div(className="kpi", children=[html.Div(id=kpi_id, className="kpi-value"),
                                               html.Div(label, className="kpi-label")])


app = Dash(__name__, title="Data & AI Salaries",
           meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}])
app.layout = html.Div(className="page", children=[
    html.Header(className="header", children=[
        html.H1("What Drives Data & AI Salaries?"),
        html.P(f"{len(DF):,} full-time salary records from the ai-jobs.net salary survey, {YEAR_MIN}–{YEAR_MAX}. "
               "All salaries in USD; all comparisons use medians.", className="lede"),
    ]),

    html.Div(className="filters", children=[
        html.Div(className="filter wide-filter", children=[
            html.Label("Year"),
            dcc.RangeSlider(id="f-year", min=YEAR_MIN, max=YEAR_MAX, step=1, value=[YEAR_MIN, YEAR_MAX],
                            marks={y: str(y) for y in range(YEAR_MIN, YEAR_MAX + 1)}, allowCross=False),
        ]),
        html.Div(className="filter", children=[
            html.Label("Company location"),
            dcc.RadioItems(id="f-location", options=["All", "US", "Non-US"], value="All", inline=True,
                           className="radio"),
        ]),
        html.Div(className="filter", children=[
            html.Label("Experience"),
            dcc.Dropdown(id="f-exp", options=EXP_ORDER, multi=True, placeholder="All levels"),
        ]),
        html.Div(className="filter", children=[
            html.Label("Role family"),
            dcc.Dropdown(id="f-role", options=ROLE_FAMILIES, multi=True, placeholder="All roles"),
        ]),
    ]),

    html.Div(className="kpis", children=[
        kpi("k-median", "Median salary"),
        kpi("k-range", "Middle 50% of salaries"),
        kpi("k-remote", "Fully remote"),
        kpi("k-records", "Records in view"),
    ]),

    section("Overview", "How are salaries distributed?",
            "Most salaries fall between $100k and $200k, with a long tail of very high earners, "
            "which is why the dashboard compares medians rather than averages.",
            [card("g-dist", "Salary distribution", "Records per $10k band (above $500k grouped in the last bar)")],
            wide=True),

    section("Q1", "Which roles pay the most, and how much does experience add?",
            "ML/AI engineering has the highest median ($180k); analytics & BI and data governance have the lowest (~$100k). "
            "The first promotion (Entry → Mid, +49%) is the biggest raise, and later steps add less.",
            [card("g-roles", "Median salary by role family", "Groups with ≥ 30 records",
                  "Selected roles are highlighted; this chart ignores the Role filter."),
             card("g-exp", "Median salary by experience level", "% = increase over the previous level",
                  "Selected levels are highlighted; this chart ignores the Experience filter."),
             card("g-heat", "Role family × experience", "Median salary; cells with < 30 records left blank",
                  "Ignores the Role and Experience filters.", full=True)]),

    section("Q2", "How has the market changed since 2022?",
            "Salaries rose through 2024 and levelled off in 2025. ML/AI pay jumped in 2023 and has kept "
            "a ~$75k lead over analytics, but it is no longer rising.",
            [card("g-trend", "Median salary by year", "2022–2025; years with < 100 records hidden",
                  "Ignores the Year and Company location filters (both lines are shown)."),
             card("g-role-trend", "Median salary by role family", "Gray = other families; points with < 100 records hidden",
                  "Ignores the Year and Role filters.")]),

    section("Q3", "Does remote work pay more?",
            "No. At US companies, remote roles pay 3–10% less than on-site roles from Entry to Senior level. "
            "Remote jobs also became much rarer: from 53% of records in 2022 to about 20% in 2024–25.",
            [card("g-remote-share", "Work arrangement by year", "Share of records; 2020–2021 are small samples",
                  "Ignores the Year filter."),
             card("g-remote-pay", "On-site vs. remote pay at US companies", "Median salary; groups with ≥ 30 records",
                  "Always US companies only; ignores the Company location and Experience filters.")]),

    section("Q4", "How much does location matter?",
            "Location is the largest single driver: US companies pay about 2× the UK and 4× India, "
            "and the gap holds at every experience level.",
            [card("g-map", "Median salary by company country", "Countries with ≥ 50 records",
                  "Ignores the Company location filter."),
             card("g-countries", "Countries compared", "Countries with ≥ 100 records; US highlighted",
                  "Ignores the Company location filter."),
             card("g-country-exp", "US vs. Canada vs. UK by experience", "Points with < 30 records hidden",
                  "Ignores the Company location and Experience filters.", full=True)]),

    html.Footer(className="footer", children=[
        html.P(["Data: ai-jobs.net salary survey via ",
                html.A("foorilla/ai-jobs-net-salaries", href="https://github.com/foorilla/ai-jobs-net-salaries"),
                " (CC0). Self-reported and US-heavy (90% US companies); results describe survey respondents, "
                "not every data job worldwide. Cleaning and analysis: notebooks/01_cleaning.ipynb, notebooks/02_eda.ipynb."]),
    ]),
])


@app.callback(
    Output("k-median", "children"), Output("k-range", "children"),
    Output("k-remote", "children"), Output("k-records", "children"),
    Output("g-dist", "figure"),
    Output("g-roles", "figure"), Output("g-exp", "figure"), Output("g-heat", "figure"),
    Output("g-trend", "figure"), Output("g-role-trend", "figure"),
    Output("g-remote-share", "figure"), Output("g-remote-pay", "figure"),
    Output("g-map", "figure"), Output("g-countries", "figure"), Output("g-country-exp", "figure"),
    Input("f-year", "value"), Input("f-location", "value"), Input("f-exp", "value"), Input("f-role", "value"),
)
def update(years, location, exps, roles):
    f = lambda *ignore: filtered(years, location, exps, roles, ignore)
    d = f()
    if d.empty:
        kpis = ["–", "–", "–", "0"]
    else:
        kpis = [k(d["salary_usd"].median()),
                f"{k(d['salary_usd'].quantile(.25))} – {k(d['salary_usd'].quantile(.75))}",
                f"{(d['work_arrangement'] == 'Remote').mean():.0%}",
                f"{len(d):,}"]
    return (
        *kpis,
        fig_distribution(d),
        fig_roles(f("role"), roles), fig_experience(f("experience"), exps), fig_heatmap(f("role", "experience")),
        fig_trend(f("year", "location")), fig_role_trend(f("year", "role")),
        fig_remote_share(f("year")), fig_remote_pay(f("location", "experience")),
        fig_map(f("location")), fig_countries(f("location")), fig_country_exp(f("location", "experience")),
    )


if __name__ == "__main__":
    app.run(debug=False, port=8050)

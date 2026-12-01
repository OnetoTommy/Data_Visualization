# Data Visualization Course Project

> **Status:** 🚧 In progress — data cleaning and exploratory analysis are done (`notebooks/`). The Power BI dashboard is next.

## 1. Overview

**Topic: The Data & AI Job Market — What Drives Salaries? (2020–2025)**

This project applies the skills and techniques from the Data Visualization course to a real-world dataset. The goal is to **tell a story with data**: ask meaningful research questions, answer them through analysis and visualization, and present the findings in an interactive **dashboard**.

### The Story

Data and AI jobs are among the best-paid in tech, but pay varies widely from one job to the next. A Senior ML Engineer at a US company and an Entry-level Data Analyst elsewhere can differ by several hundred thousand dollars a year. This project uses **151k real salary records (2020–2025)** from the ai-jobs.net salary survey to find out which factors actually drive pay and how the market changed through the generative-AI boom. The factors examined are **job role, experience level, remote work, and geography**.

The intended audience is students and early-career professionals planning a move into data or AI. The dashboard should help them answer: *"Which path pays off, and what is the market rewarding right now?"*

### Project Goals

- Acquire a large, real-world dataset and turn the raw records into an analysis-ready table.
- Ask focused research questions and answer each one with evidence from the data.
- Explore the data with many chart types, then keep only the charts that are most informative.
- Build an interactive **Power BI dashboard** that tells the story and lets viewers filter by role, experience, year, and location.
- Draw conclusions the analysis supports, and state their limitations clearly (sampling skew, self-reported data).

### Skills Demonstrated

| Area | Skills & Techniques | Tools |
|------|---------------------|-------|
| **Data acquisition** | Finding and assessing an open dataset; checking license, provenance, and coverage | GitHub, CSV |
| **Data parsing & cleaning** | Profiling data quality; handling duplicate records with a justified strategy; mapping coded values (experience, country, company size) to readable labels; grouping 400+ free-text job titles into role families; detecting outliers; filtering to comparable subsets | Python, pandas |
| **Exploratory data analysis** | Summary statistics; distributions; group comparisons using medians and IQRs; time trends; checking sample sizes before comparing groups | pandas, Plotly |
| **Data visualization** | Choosing chart types for each question (box plots, bar charts, line charts, heatmaps, choropleth maps); color encoding; labeling; reducing clutter | Plotly |
| **Dashboard design** | Data modeling; DAX measures; interactive slicers and cross-filtering; layout and visual hierarchy; KPI cards | Power BI |
| **Data storytelling** | Framing research questions; turning findings into a narrative; supporting every claim with a visualization; communicating limitations | README, dashboard |

**Author:** Xing Chen
**Course:** Data Visualization, Northeastern University

## 2. Project Requirements

| # | Requirement | Status |
|---|-------------|--------|
| 1 | Find a real-world dataset online | ☑ |
| 2 | Parse, clean, and analyze the data | ☑ |
| 3 | Create a variety of visualizations (exploratory) | ☑ |
| 4 | Ask and answer interesting research questions | ☑ |
| 5 | Build a dashboard that conveys the findings and answers the questions | ☐ |
| 6 | Present only the informative graphs; conclusions supported by analysis | ☐ |

## 3. Dataset

- **Name:** AI/ML & Data Salaries (ai-jobs.net / foorilla)
- **Source / URL:** <https://github.com/foorilla/ai-jobs-net-salaries> (raw file: `salaries.csv`)
- **License / Terms of use:** CC0 1.0 (public domain)
- **Size:** 151,445 rows × 11 columns (snapshot downloaded 2026-11-20 → `data/raw/salaries.csv`)
- **Time span / Coverage:** 2020–2025, global (~89% of records are US-based companies)
- **Why this dataset:** It is a large, real, regularly updated salary survey for the exact field this course prepares us for. It has categorical, numeric, temporal, and geographic dimensions, which supports a variety of chart types.

### Key Variables

| Column | Type | Description |
|--------|------|-------------|
| `work_year` | int | Year the salary was paid |
| `experience_level` | category | `EN` Entry / `MI` Mid / `SE` Senior / `EX` Executive |
| `employment_type` | category | `FT` Full-time / `PT` Part-time / `CT` Contract / `FL` Freelance |
| `job_title` | text | Job title (422 distinct values) |
| `salary` | int | Gross salary in original currency |
| `salary_currency` | category | ISO 4217 currency code |
| `salary_in_usd` | int | Salary converted to USD |
| `employee_residence` | category | Employee's country of residence (ISO 3166 alpha-2) |
| `remote_ratio` | int | `0` on-site / `50` hybrid / `100` fully remote |
| `company_location` | category | Employer's country (ISO 3166 alpha-2) |
| `company_size` | category | `S` <50 / `M` 50–250 / `L` >250 employees |

### Initial Data-Quality Observations

- **No missing values**, but **~79.5k fully identical rows**. With no record ID, these may be distinct people with the same profile rather than true duplicates, so we need to decide on a deduplication strategy and justify it.
- **422 job titles**, including vague ones (`Engineer`, `Manager`, `Analyst`). These need to be grouped into role families (Data Science, Data Engineering, Analytics, ML/AI, Management, …).
- **Very uneven years:** 2020–2021 have fewer than 300 rows combined, while 2024–2025 have more than 140k. Trend analysis should focus on 2022–2025 or flag low sample sizes.
- **Geographic skew** toward the US, so country comparisons should only use countries with enough records.
- **Coded values** (experience level, country codes, company size) need to be mapped to readable labels.
- **Outliers:** salaries range from $15k to $800k. These need to be checked before averaging (prefer the median).

## 4. Research Questions

1. **Q1 — Role & experience:** Which job families pay the most, and how much does each step up in experience (Entry → Mid → Senior → Executive) add?
2. **Q2 — Market trend:** How have salaries changed from 2022 to 2025? Have ML/AI roles grown faster than traditional data roles during the generative-AI boom?
3. **Q3 — Remote work:** Is there a pay premium or penalty for remote work, and how has the share of remote jobs changed since the pandemic?
4. **Q4 — Geography:** How large is the pay gap between the US and other countries, and does it hold at every experience level?

Each question is tied to at least one visualization in the dashboard (see §6).

> **Scope change after cleaning:** Q4 originally also asked about company size and about people working remotely for foreign companies.
> Both were dropped because the data can't support them: 97% of records are medium-sized companies, and only 135 people live outside their employer's country.

## 5. Methodology

### 5.1 Data Cleaning & Preprocessing (`notebooks/01_cleaning.ipynb`)
- **Missing values:** none in the raw data; dtypes were already correct.
- **Duplicates:** 79,532 identical rows are **kept but flagged** (`is_exact_duplicate`). Only 2.4% of them sit next to an identical row, and they are mostly round salaries for very common profiles, so they look like different people rather than double entries. Dropping them changes medians by at most ~6%, and every key finding was re-checked without them.
- **Filtering:** kept full-time records only (removed 904 part-time, contract, and freelance rows) → **150,541 rows**.
- **Label mapping:** experience, company size, and remote ratio codes were mapped to readable labels with sort-order columns. ISO country codes were mapped to names and ISO-3 codes (for maps).
- **Job titles:** 419 free-text titles were grouped into **10 role families** with ordered keyword rules (`data/processed/job_title_mapping.csv`). Generic one-word titles (*Engineer*, *Analyst*, *Manager*, …; 22% of rows) are flagged with `title_is_generic`.
- **Outliers:** flagged (`is_outlier`) using 1.5 × IQR on log salary within each experience level, not removed. All comparisons use medians.
- **Output:** `data/processed/salaries_clean.csv` (24 columns; data dictionary at the end of the notebook).

### 5.2 Exploratory Data Analysis (`notebooks/02_eda.ipynb`)
- 14 interactive Plotly charts across the four questions: histogram, bar, box, heatmap, line, stacked bar, grouped bar, choropleth.
- Groups are only shown when they have enough records (thresholds are stated on each chart), and 2020–2021 are excluded from trend analysis (< 300 records).
- Robustness checks: findings were re-run without duplicate rows and without generic titles, and the trend was re-checked for Senior roles at US companies only (controlling for a shift in the experience mix).
- The notebook ends with a **chart inventory** saying which charts go to the dashboard and why the rest were left out.

### 5.3 Visualization & Dashboard
- **Tools:** Python (pandas, Plotly) for cleaning and exploratory charts. Two dashboards are built from the same cleaned CSV in `data/processed/`: an interactive **Plotly Dash** app (`dashboard/app.py`) and a **Power BI** report (`powerbi/`).
- **Design principles:** clear titles and labels, consistent color encoding, appropriate chart type for each question, minimal clutter, interactivity (filters, tooltips) where it adds insight.

## 6. Findings

| Question | Key Finding | Supporting Visualization |
|----------|-------------|--------------------------|
| **Q1** Role & experience | **ML/AI engineering pays the most** (\$180k median); analytics & BI (\$103k) and data governance (\$98k) pay the least. **Entry → Mid is the biggest raise (+49%)**, and later steps add less (+24%, +18%). Research roles start highest (\$145k at entry); software roles climb furthest (\$223k at executive level). | Median by role family (bar), median by experience (bar), role × experience heatmap |
| **Q2** Market trend | Salaries **rose through 2024 and levelled off in 2025** (US median \$142k → \$154k → \$151k). **ML/AI pay jumped in 2023** (\$142k → \$184k) and has kept a ~\$75k lead over analytics, but it is no longer rising. The same pattern holds for Senior roles at US companies. | Median trend, all vs US (line), role-family trend (line) |
| **Q3** Remote work | **No remote premium:** at US companies, remote pays 3–10% less than on-site at Entry–Senior level. **Remote jobs fell from 53% (2022) to ~20% (2024–25)**, and hybrid almost disappeared. | Work arrangement share by year (stacked bar), on-site vs remote by experience (grouped bar) |
| **Q4** Geography | **The US pays the most:** \$152k median vs Canada \$120k (−21%), UK \$76k (−50%), India \$39k (−74%). The UK gap is 43–50% from Entry to Senior and narrows at Executive level. | World map, median by country (bar), US / Canada / UK by experience (line) |

## 7. Conclusion

**The story:** in the data & AI job market, pay depends mostly on **where** you work and **what** you specialize in, and less on *how* you work.
Location is the largest single factor (a US job pays about twice as much as the same level in the UK). Role comes next: ML/AI engineering earns about 75% more than analytics.
Experience matters most early on: the first promotion is worth more than any later one.
The generative-AI boom shows up as a clear 2023 jump in ML/AI pay, but by 2025 the market as a whole has levelled off. Remote work has become rarer and doesn't pay more.

**Limitations:**
- The sample is self-reported and US-heavy (90% US companies), so results describe this survey's respondents rather than every data job worldwide.
- There is no respondent ID, so identical rows can't be verified as duplicates. They are kept, and findings were re-checked without them.
- Role families are rule-based groupings of free-text titles, and 22% of records have a generic one-word title.
- The comparisons are descriptive (medians) and show association, not causation.

**Future work:** add cost-of-living adjustment for country comparisons; track 2026 data as it is released; use job-posting data to check the remote-work trend.

## 8. Project Structure

```
Project/
├── README.md              # Project documentation (this file)
├── data/
│   ├── raw/               # Original downloaded data (unmodified)
│   │   └── salaries.csv
│   └── processed/         # Cleaned data used by the dashboard
│       ├── salaries_clean.csv
│       └── job_title_mapping.csv
├── notebooks/
│   ├── 01_cleaning.ipynb  # Data parsing & cleaning
│   └── 02_eda.ipynb       # Exploratory analysis & draft charts
├── dashboard/
│   ├── app.py             # Interactive Plotly Dash dashboard (Python version)
│   └── assets/style.css   # Dashboard styling (loaded automatically by Dash)
├── powerbi/               # Power BI version of the dashboard
│   ├── POWERBI_GUIDE.md   # Step-by-step build guide (mirrors dashboard/app.py)
│   ├── salary_theme.json  # Power BI theme with the dashboard palette
│   ├── measures.dax       # Calculated columns and DAX measures to paste in
│   └── dashboard.pbix     # Power BI Desktop file
├── figures/               # Exported static charts
└── requirements.txt       # Python dependencies
```

## 9. How to Run

```bash
# 1. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Run the notebooks in order: 01_cleaning → 02_eda
jupyter notebook notebooks/
# (in VS Code: open the notebook and select the .venv kernel)

# 3. Launch the Python dashboard, then open http://127.0.0.1:8050
python dashboard/app.py
```

The Dash dashboard has a sticky filter bar (year range, company location, experience, role family), four KPI tiles, and one section per research question, each starting with the finding in one sentence. Filters update every chart except the dimension a chart plots: for example, the role chart highlights the selected roles instead of hiding the others. Each card says which filters it ignores.

**Power BI dashboard:** open the `.pbix` file in `powerbi/` with Power BI Desktop (Windows). If the data source path doesn't match on your machine, point it to `data/processed/` via *Transform data → Data source settings*.

## 10. References

- Dataset source: ai-jobs.net salary survey, via <https://github.com/foorilla/ai-jobs-net-salaries> (CC0 1.0)
- Libraries / tools: [pandas](https://pandas.pydata.org/), [Plotly](https://plotly.com/python/), [pycountry](https://github.com/pycountry/pycountry), [Jupyter](https://jupyter.org/), [Power BI Desktop](https://powerbi.microsoft.com/desktop/)

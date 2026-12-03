# Data Visualization Course Project

## 1. Overview

**Topic: Automotive Quality — Which Car Brands Build the Most Reliable Vehicles?**
*Recalls and owner complaints for 29 global brands in the North American market*

This project applies the skills and techniques from the Data Visualization course to real-world government data. The goal is to **tell a story with data**: ask meaningful research questions, answer them through analysis and visualization, and present the findings in an interactive **dashboard**.

### The Story

Every year car makers recall hundreds of vehicle models for safety defects, and owners file tens of thousands of complaints with the US regulator. Brand reputations for quality ("Toyotas never break") are strong, but are they backed by the data? This project combines **4,848 US safety recalls (2010–2025)**, **279,045 owner complaints (2020–2024)**, **3,630 Canadian recalls** and **US sales for 29 brands** to compare Japanese, American, Korean and European brands on a fair, per-vehicle-sold basis. It also looks at what fails, how serious it is, and who catches the defects.

The intended audience is car buyers and quality/reliability professionals. The dashboard should help them answer: *"Which brands have the fewest problems, what goes wrong with each one, and is the industry getting better?"*

### Project Goals

- Combine several large public datasets (US recalls, US complaints, Canadian recalls, US sales) into analysis-ready tables.
- Ask focused research questions and answer each one with evidence from the data.
- Compare brands fairly by normalising counts by vehicles sold, so big brands are not penalised for their size.
- Build an interactive dashboard (Plotly Dash, plus a Power BI version) that tells the story and lets viewers filter by year, brand origin, brand and vehicle system.
- Draw conclusions the analysis supports, and state their limitations clearly.

### Skills Demonstrated

| Area | Skills & Techniques | Tools |
|------|---------------------|-------|
| **Data acquisition** | Finding government open data; reading field documentation; scripted, reproducible downloads; compiling a sourced reference table (sales) | Python, NHTSA & Transport Canada open data |
| **Data parsing & cleaning** | Parsing tab-delimited flat files with documented layouts; fixing data types and invalid codes (model year 9999, mileage 0, impossible dates); changing the grain (row → campaign × brand); harmonising three component taxonomies into one; keyword flags from free text | Python, pandas, regex |
| **Data integration** | Joining recalls, complaints and sales on brand and year; normalising counts per 100k vehicles sold; avoiding double counting of shared campaigns | pandas |
| **Exploratory data analysis** | Trends; rate comparisons; shares within groups; rank correlation; distributions (box plots) | pandas, Plotly |
| **Data visualization** | Choosing chart types per question (bar, stacked bar, line, scatter/bubble, heatmap, box plot); colour by job (categorical origin palette checked for colour-vision deficiency, single-hue sequential scale); direct labels; reducing clutter | Plotly |
| **Dashboard design** | Linked filters; "ignore the dimension you plot" filtering; highlight instead of hide; KPI tiles; brand drill-down | Plotly Dash, Power BI (DAX) |
| **Data storytelling** | Framing research questions; one finding per section; stating caveats next to the claim they affect | README, dashboard |

**Team:** Ke Zhang, Xingguang (Tom) Chen
**Course:** Data Visualization, Northeastern University

## 2. Project Requirements

| # | Requirement | Status |
|---|-------------|--------|
| 1 | Find a real-world dataset online | ☑ NHTSA recalls & complaints, Transport Canada recalls, public sales figures |
| 2 | Parse, clean, and analyze the data | ☑ `notebooks/01_cleaning.ipynb` |
| 3 | Create a variety of visualizations (exploratory) | ☑ 17 charts in `notebooks/02_eda.ipynb` |
| 4 | Ask and answer interesting research questions | ☑ Q1–Q5 below |
| 5 | Build a dashboard that conveys the findings and answers the questions | ☑ `dashboard/app.py` (Power BI guide in `powerbi/`) |
| 6 | Present only the informative graphs; conclusions supported by analysis | ☑ 11 of the 17 charts kept, plus a brand drill-down (see the chart inventory in `02_eda.ipynb`) |

## 3. Dataset

| Source | What it contains | Coverage used | Size (raw) |
|---|---|---|---|
| [NHTSA recalls flat file](https://www.nhtsa.gov/nhtsa-datasets-and-apis) (`FLAT_RCL_POST_2010`) | Every US safety recall: make, model, model year, component, units affected, who initiated it, production dates, defect text, consumer advisories | Report years 2010–2025 | 248,926 rows, 315 MB |
| [NHTSA consumer complaints](https://www.nhtsa.gov/nhtsa-datasets-and-apis) (`COMPLAINTS_RECEIVED_2020-2024`) | Owner-filed safety complaints: make, model, component, crash / fire / injury / death flags, narrative | Received 2020–2024 | 418,885 rows, 327 MB |
| [Transport Canada recalls database](https://open.canada.ca/data/en/dataset/1ec92326-47ef-4110-b7ca-959fab03f96d) | Canadian recalls: make, model, system, units affected, initiated by manufacturer or Transport Canada | 2010–2025 | 147,678 rows, 205 MB |
| US sales by brand (`data/external/us_sales_by_brand.csv`) | Annual US new-vehicle sales for the 29 brands, compiled from manufacturers' year-end sales releases (one source URL per row); Tesla figures are Kelley Blue Book / Cox Automotive estimates | 2020–2024 | 145 rows |

The raw files are too large for Git; `python src/download_data.py` downloads them into `data/raw/`.

**Scope:** 29 light-vehicle brands.
- **Japan:** Toyota, Lexus, Honda, Acura, Nissan, Infiniti, Subaru, Mazda, Mitsubishi
- **United States:** Ford, Lincoln, Chevrolet, GMC, Buick, Cadillac, Jeep, Ram, Dodge, Chrysler, Tesla
- **South Korea:** Hyundai, Kia, Genesis
- **Europe:** BMW, Mercedes-Benz, Volkswagen, Audi, Porsche, Volvo

RVs, trailers, buses, heavy trucks, motorcycles, tires and child seats are excluded.

### Key Variables

| Variable | Source | Meaning |
|---|---|---|
| `campaign` | Recalls | NHTSA recall number (e.g. `24V051000`) |
| `units_affected` | Recalls | Vehicles potentially affected (campaign-level) |
| `initiator` | Recalls | *Manufacturer* or *Regulator* (NHTSA ODI/OVSC, or Transport Canada) |
| `lag_years` | Recalls | Years from the start of production to the recall report |
| `is_software` / `ota_remedy` | Recalls | Software defect / fixed by over-the-air update |
| `system` | All | One of 13 harmonised vehicle systems (+ Other / unknown) |
| `crash`, `fire`, `any_injury`, `any_death` | Complaints | Severity flags reported by the owner |
| `phantom_braking` | Complaints | Narrative describes the car braking for no reason |
| `units_sold` | Sales | US sales of the brand in that year |
| `complaints_per_100k` | Derived | Complaints ÷ units sold × 100,000 |

### Initial Data-Quality Observations

- **Raw rows overstate recalls about 20×.** One raw recall row is campaign × make × model × model year × component, so we reshape to one row per campaign × brand.
- **Production dates are often missing or wrong.** About 40% of recall campaigns have no production start date, and a few have impossible ones (e.g. year 0209); lag statistics use only valid dates.
- **Some values are codes for "unknown".** Model year `9999` means unknown, and complaint mileage `0` means not reported (65% of rows).
- **The sources name components differently**, e.g. `SERVICE BRAKES, HYDRAULIC` vs `SERVICE BRAKES` vs `Brakes`, so all three are mapped to one shared list.
- **2026 is a partial year.** The files were downloaded in December 2026, so 2026 is excluded from trends.

## 4. Research Questions

| # | Question | Main charts |
|---|---|---|
| **Q1** | **Trend** – Are recalls becoming more frequent or larger, and are software defects a growing share? | campaigns per year; vehicles covered (air bags highlighted); software & OTA share |
| **Q2** | **Brand performance** – Once adjusted for sales, which brands generate the most complaints and recalls? Do Japanese, American, Korean and European brands differ? | complaints per 100k sold by brand; by origin; recalls vs complaints scatter |
| **Q3** | **Failure profile** – Which vehicle systems fail, and does each brand have its own weak spot? | complaints vs recalls by system; brand × system heatmap; brand spotlight (e.g. Toyota) |
| **Q4** | **Severity & response** – Which brands have the most serious problems, and who catches defects — the brand or the regulator — and how fast? | severe-complaint share; production-to-recall lag by initiator |
| **Q5** | **Second market** – Do brands look the same in Canada's recall data? | US vs Canada recalls per brand |

## 5. Methodology

### 5.1 Data Cleaning & Preprocessing (`notebooks/01_cleaning.ipynb`)

1. Load the tab-delimited NHTSA files with column names from the official field lists; read everything as text, then convert types.
2. Keep vehicle records of the 29 brands; tag each brand with origin and parent group.
3. Parse `YYYYMMDD` dates; set unknown codes to missing; drop production-to-recall lags outside 0–30 years.
4. Map every component label to 13 shared systems.
5. Derive these fields:
   - `is_software` and `ota_remedy` (a word-bounded regex, so "Toy**ota**" doesn't count as OTA);
   - `initiator` and `lag_years`;
   - the phantom-braking flag.
6. Reshape the tables:
   - recalls → one row per campaign × brand (units are never summed across brands of the same campaign);
   - complaints → one row per complaint;
   - plus long tables of systems for both.
7. Join with US sales to get `brand_year_us.csv` with complaints and recalls per vehicle sold.

### 5.2 Exploratory Data Analysis (`notebooks/02_eda.ipynb`)

Seventeen charts, at least two per question. Brand comparisons always use rates per vehicle sold, pooled over 2020–2024 to smooth year-to-year swings. Every claim in the findings is computed in the notebook.

### 5.3 Visualization & Dashboard

- **Python dashboard (`dashboard/app.py`, Plotly Dash):** one page, one section per question, each opening with its finding.
- **Power BI version (`powerbi/`):** step-by-step guide, theme and DAX measures that rebuild the same dashboard.
- **Colour:** the four brand origins keep the same colour everywhere (blue Japan, orange United States, aqua South Korea, yellow Europe). The palette was checked with a colour-vision-deficiency validator; light colours always come with labels.

## 6. Findings

| # | Answer |
|---|---|
| **Q1** | **More frequent, not larger.** Campaigns per year rose ~2.5× (136–189 in 2010–2013 → 426 in 2025). Vehicles covered peaked at ~48M a year in 2014–2016 (GM ignition switches, then Takata air bags) and settled at ~28–38M. Software defects grew from <2% to ~14% of recalls, and ~6% are now fixed over the air. |
| **Q2** | **Lexus (117) and Toyota (164) have the fewest complaints per 100k vehicles sold**, less than half the average of 376. Chrysler (909), Dodge (863) and Ford (576) have the most. By origin: Japan 266 < Europe 343 < US 450 < Korea 488. Recalls per vehicle sold rank brands differently (rank correlation ≈ 0.05): European premium brands recall 3–20× more per vehicle than mass-market brands but are not complained about more. |
| **Q3** | Engines are the #1 complaint (17%) but only 5% of recalls; air bags and seat belts are the reverse. Clear weak spots: Kia (40%) and Hyundai (33%) engines, Subaru windshields (31%), Tesla driver assistance (32%; phantom braking peaked in 2022, 74% Tesla), Nissan transmissions (22%), Ram brakes (24%). Toyota has no dominant weak spot. |
| **Q4** | Lexus (12.4%), Toyota (10.0%), BMW and Tesla (~9.6%) have the highest share of severe complaints (crash, fire, injury, death), though few complaints overall. Manufacturer-started recalls come 1.3 years after production starts; regulator-forced recalls 7.6 years after, and they cover ~27× more vehicles. |
| **Q5** | **Brands look the same in Canada.** Recalls per brand correlate with the US at ρ = 0.92; the system mix is similar (r = 0.81). |

## 7. Conclusion

On this evidence, Toyota and Lexus are the most reliable brands in North America:
- the fewest owner complaints per vehicle sold;
- the fewest recalls per vehicle sold of any high-volume brand;
- no single dominant weak spot.

Stellantis brands (Chrysler, Dodge, Jeep), Ford and the Hyundai–Kia pair generate the most complaints, and each has identifiable problem systems.

Industry-wide, three things stand out:
- Recalls are more frequent than in 2010 but not larger.
- Software is the fastest-growing defect category, and more of it is fixed over the air.
- Defects that manufacturers don't catch themselves stay on the road years longer and affect far more vehicles.

**Limitations.**
- Complaints are self-reported by owners and are not verified defects; brands with few complaints show a higher *share* of severe ones.
- Same-year US sales approximate each brand's fleet on the road; shrinking brands (Chrysler, Dodge) look worse than they are.
- Tesla sales are third-party estimates; the Mercedes-Benz 2024 sales figure uses a changed definition.
- All data is US except Q5. "Global" means global brands in the North American market.

## 8. Project Structure

```
Project/
├── README.md                  # Project documentation (this file)
├── requirements.txt           # Python dependencies
├── src/
│   └── download_data.py       # Downloads the raw data into data/raw/
├── data/
│   ├── raw/                   # Original data (not in Git; created by download_data.py)
│   │   ├── nhtsa/             # FLAT_RCL_POST_2010.txt, COMPLAINTS_RECEIVED_2020-2024.txt, RCL.txt, CMPL.txt
│   │   └── transport_canada/  # vrdb_full_monthly.csv
│   ├── external/
│   │   └── us_sales_by_brand.csv    # US sales by brand 2020–2024, with sources
│   └── processed/             # Clean tables used by the analysis and dashboards
│       ├── recalls_us.csv           # campaign × brand
│       ├── recall_systems_us.csv    # campaign × brand × system
│       ├── complaints_us.csv        # one row per complaint
│       ├── complaint_systems_us.csv # complaint × system
│       ├── recalls_canada.csv       # Canadian recall × brand
│       └── brand_year_us.csv        # brand × year with sales and rates
├── notebooks/
│   ├── 01_cleaning.ipynb      # Data parsing & cleaning
│   └── 02_eda.ipynb           # Exploratory analysis, findings, chart inventory
├── dashboard/
│   ├── app.py                 # Interactive Plotly Dash dashboard
│   └── assets/style.css       # Dashboard styling (loaded automatically by Dash)
└── powerbi/                   # Power BI version of the dashboard
    ├── POWERBI_GUIDE.md       # Step-by-step build guide (mirrors dashboard/app.py)
    ├── auto_quality_theme.json  # Power BI theme with the dashboard palette
    └── measures.dax           # Calculated tables, columns and DAX measures
```

## 9. How to Run

```bash
# 1. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Download the raw data (~90 MB download, ~850 MB unzipped)
python src/download_data.py

# 3. Run the notebooks in order: 01_cleaning → 02_eda
jupyter notebook notebooks/

# 4. Launch the dashboard, then open http://127.0.0.1:8050
python dashboard/app.py
```

The processed tables are committed, so you can skip steps 2–3 and open the dashboard directly.

How the dashboard works:
- **Filter bar** (stays at the top while scrolling): year range, brand origin, brand and vehicle system.
- **Layout:** four KPI tiles, then one section per research question.
- **Filtering:** filters update every chart except the dimension a chart plots. For example, the brand ranking highlights the selected brands instead of hiding the others. Each card says which filters it ignores.
- **Brand spotlight:** has its own brand picker (default: Toyota).

## 10. References

- NHTSA Office of Defects Investigation, recall and complaint flat files: <https://www.nhtsa.gov/nhtsa-datasets-and-apis> (field definitions: `RCL.txt`, `CMPL.txt`)
- Transport Canada, Motor Vehicle Safety Recalls Database: <https://open.canada.ca/data/en/dataset/1ec92326-47ef-4110-b7ca-959fab03f96d>
- US sales by brand: manufacturers' year-end US sales releases and best-selling-cars.com reproductions; Tesla estimates from Kelley Blue Book / Cox Automotive (per-row URLs in `data/external/us_sales_by_brand.csv`)
- Libraries / tools: [pandas](https://pandas.pydata.org/), [Plotly](https://plotly.com/python/), [Dash](https://dash.plotly.com/), [Jupyter](https://jupyter.org/), [Power BI Desktop](https://powerbi.microsoft.com/desktop/)

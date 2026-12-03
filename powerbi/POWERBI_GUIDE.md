# Power BI Dashboard: Step-by-Step Guide

Goal: use Power BI Desktop to rebuild the dashboard from `dashboard/app.py` (the Dash version) **as closely as possible**: the same filters, KPI cards, Q1–Q5 sections and findings.

Companion files in this folder:

| File | Purpose |
|------|---------|
| `auto_quality_theme.json` | Theme with the same colours as the Dash version (Step 4) |
| `measures.dax` | All calculated tables, columns and measures, ready to copy and paste (Steps 5–6) |
| `dashboard.pbix` | Your saved Power BI file (Step 13). *The existing file is from the old salary topic — build a new one and save over it.* |

> **Before you start:** Power BI Desktop only runs on Windows. On a Mac, use a Parallels virtual machine, a campus lab computer, or the online Power BI Service (fewer features).
> Menu names are from the English version of Power BI and are shown in **bold**.

---

## Step 1 · Import the six CSV files

1. **Home › Get data › Text/CSV**, select a file in `data/processed/` → **Transform Data** (not Load). Repeat for all six files (in Power Query: **Home › New Source › Text/CSV**).
2. Rename each query (**Query Settings › Name**):

   | File | Query name |
   |------|-----------|
   | `recalls_us.csv` | `Recalls` |
   | `recall_systems_us.csv` | `RecallSystems` |
   | `complaints_us.csv` | `Complaints` |
   | `complaint_systems_us.csv` | `ComplaintSystems` |
   | `recalls_canada.csv` | `Canada` |
   | `brand_year_us.csv` | `BrandYear` |

3. Check the column types (icon left of each column name):

   | Columns | Type |
   |---------|------|
   | `year`, `units_affected`, `n_models`, `campaign_brands`, `injured`, `deaths`, `complaints`, `recalls`, `units_sold`, `complaint_id`, `origin_order` | **Whole Number** |
   | `lag_years`, `miles`, `complaints_per_100k`, `recalls_per_million` | **Decimal Number** |
   | `report_date`, `production_start`, `received_date`, `recall_date` | **Date** |
   | `is_software`, `ota_remedy`, `do_not_drive`, `park_outside`, `crash`, `fire`, `any_injury`, `any_death`, `phantom_braking`, `is_estimate` | **True/False** |
   | everything else | **Text** |

4. **Drop the partial year 2026.** In `Recalls`, `RecallSystems` and `Canada`: click the arrow on the `year` column → **Number Filters › Less Than or Equal To** → `2025`.
5. **Create the Brands table.** Right-click `BrandYear` → **Reference**. In the new query keep only `brand`, `origin`, `origin_order` (**Home › Choose Columns**), then **Home › Remove Rows › Remove Duplicates**. Rename it `Brands` (29 rows).
6. **Home › Close & Apply**.

✅ Check: `Recalls` has 5,740 rows, `Complaints` 279,045, `Canada` 4,338, `BrandYear` 145, `Brands` 29.

---

## Step 2 · Calculated tables and the data model

1. **Modeling › New table**, paste `Years` and then `Systems` from the "CALCULATED TABLES" part of `measures.dax`.
2. **Modeling › New column**, paste the four calculated columns (`Recalls[recall_key]`, `RecallSystems[recall_key]`, `Complaints[severe]`, `Recalls[recall_group]`). Create each one on its own table: select the table in the **Data** pane first, then type only the part after the table name, e.g. `recall_key = Recalls[campaign] & "|" & Recalls[brand]`.
3. Open **Model view** (left sidebar) and delete any relationships Power BI created automatically. Then drag to create these (all *one-to-many*):

   | From (one side) | To (many side) | Cross filter |
   |-----------------|----------------|--------------|
   | `Brands[brand]` | `Recalls[brand]`, `Complaints[brand]`, `Canada[brand]`, `BrandYear[brand]` | Single |
   | `Years[year]` | `Recalls[year]`, `Complaints[year]`, `Canada[year]`, `BrandYear[year]` | Single |
   | `Recalls[recall_key]` | `RecallSystems[recall_key]` | **Both** |
   | `Complaints[complaint_id]` | `ComplaintSystems[complaint_id]` | **Both** |
   | `Systems[system]` | `RecallSystems[system]`, `ComplaintSystems[system]`, `Canada[system]` | Single |

   Do **not** connect `RecallSystems` or `ComplaintSystems` to `Brands` or `Years` — they are filtered through `Recalls` / `Complaints`.

> **Why "Both"?** A complaint can mention several systems. With *Both*, picking "Brakes" in the System slicer filters `ComplaintSystems`, which then filters `Complaints` to the complaints that mention brakes — the same rule as the Dash version.

---

## Step 3 · Sort orders

In **Table view**:
1. `Brands[origin]` → **Column tools › Sort by column › origin_order** (Japan, United States, South Korea, Europe).
2. `Systems[system]` → **Sort by column › system_order**.

---

## Step 4 · Import the theme

**View › Themes › Browse for themes** → `powerbi/auto_quality_theme.json`. The page turns light gray and each visual sits on a white card with a thin rounded border.

Origin colours used everywhere: **Japan** blue `#2A78D6` · **United States** orange `#EB6834` · **South Korea** aqua `#1BAF7A` · **Europe** yellow `#EDA100`.
For charts with `origin` in the **Legend**, set these under **Format › Columns/Markers › Colors** once; Power BI keeps them for the other charts.

---

## Step 5 · Create the measures

1. **Home › Enter data** → create an empty table named `_Measures` → Load.
2. Select `_Measures` → **Modeling › New measure** and paste each formula from the "MEASURES" part of `measures.dax`, one at a time.
3. Formats (**Measure tools › Format**):

   | Measures | Format |
   |----------|--------|
   | `Software Share`, `OTA Share`, `Regulator Share`, `Severe Share`, `… Mention Share…`, `Canada Regulator Share` | Percentage, 1 decimal |
   | `Complaints per 100k Sold`, `Recalls per Million Sold`, `Median Lag (years)` | Decimal, 0–1 decimals |
   | `Vehicles Covered (M)` | Decimal, 1 decimal |
   | counts (`Recall Campaigns`, `Complaints Count`, `Units Sold`, …) | Whole number, thousands separator |

> **Two traps the measures avoid:** (1) `Vehicles Covered` takes `units_affected` **once per campaign**, because a GM recall covering Chevrolet and GMC has two rows with the same total; (2) `Recalls per Million Sold` only counts recalls from 2020–2024, the years that have sales data.

---

## Step 6 · Page size and layout

Click an empty part of the canvas → **Format your report page** (paintbrush) → **Canvas settings** → Type **Custom**, width **1280**, height **3800**. Then **View › Page view › Fit to width**.

| Block | Y range | Contents |
|-------|---------|----------|
| Title | 20–90 | Title + subtitle |
| Filter bar | 100–170 | 4 slicers |
| KPIs | 185–265 | 4 cards |
| Q1 | 290–1060 | Header + 2 charts side by side + 1 full-width |
| Q2 | 1085–1900 | Header + brand ranking (left, tall) + origin bar and scatter stacked (right) |
| Q3 | 1925–2880 | Header + 2 × 2 grid (system mix, heatmap, spotlight mix, spotlight models) |
| Q4 | 2905–3420 | Header + 2 charts side by side |
| Q5 | 3445–3740 | Header + full-width scatter |
| Footer | 3750–3790 | Data source note |

Two side by side: left X=24, width 608; right X=648, width 608. Full width: X=24, width 1232.

---

## Step 7 · Title, filter bar and KPI cards

**Title** (**Insert › Text box**, at 24, 20, width 1232):
- `Which Car Brands Build the Most Reliable Vehicles?` (28pt, bold)
- `US safety recalls (2010–2025), US owner complaints and sales (2020–2024) and Canadian recalls for 29 major brands. Brand comparisons are per vehicle sold.` (12pt, gray `#52514E`)

**Four slicers** in one row at Y=100:

| Slicer | Field | Style |
|--------|-------|-------|
| Year | `Years[year]` | **Between** (slider) |
| Brand origin | `Brands[origin]` | **Dropdown**, multi-select |
| Brand | `Brands[brand]` | **Dropdown**, multi-select, search on |
| Vehicle system | `Systems[system]` | **Dropdown**, multi-select; in **Filters on this visual** exclude `Other / unknown` |

**KPI cards** (**Insert › Card**), 4 at Y=185, each 296 wide:

| Card | Field | Label |
|------|-------|-------|
| 1 | `Recall Campaigns` | US recall campaigns |
| 2 | `Vehicles Covered (M)` | Vehicles covered by recalls (millions) |
| 3 | `Complaints Count` | Owner complaints (2020–2024) |
| 4 | `Complaints per 100k Sold` | Complaints per 100k sold |

✅ Check (no filters): **4,848 | 480.0 | 279,045 | 376** — the same as the Dash KPIs.

---

## Step 8 · Section headers

Each section starts with a text box: a small blue tag (12pt bold `#2A78D6`), the question (18pt bold) and the finding (12pt gray). Copy the text:

| Tag | Question | Finding |
|-----|----------|---------|
| Q1 | Are recalls becoming more frequent or larger? | Recalls are becoming more frequent: about 2.5× more campaigns per year in 2025 than in 2010–2012. The number of vehicles covered peaked in 2014–2016 (GM ignition switches, then Takata air bags). Software is the new growth area: about 13–14% of recalls in 2024–2025 were software defects, and a growing share are fixed over the air. |
| Q2 | Once size is removed, which brands generate the most complaints? | Lexus (117) and Toyota (164) have the fewest complaints per 100k vehicles sold, less than half the average of 376; Chrysler, Dodge and Ford have the most. By origin, Japanese brands lead (266) ahead of European (343), American (450) and Korean (488). Recalls rank brands differently: European premium brands recall far more per vehicle but are not complained about more. |
| Q3 | Which systems fail, and does each brand have its own weak spot? | Engines are the #1 owner complaint (17%) but only 5% of recalls; air bags and seat belts are the reverse. Most brands have one clear weak spot: engines for Kia and Hyundai, windshields for Subaru, driver assistance for Tesla, transmissions for Nissan, brakes for Ram. Toyota's complaints are the most evenly spread. |
| Q4 | Which brands have the most serious problems, and who catches defects? | Lexus, Toyota, BMW and Tesla have the highest share of complaints involving a crash, fire or injury (although few complaints overall). Defects that the regulator forces into a recall surface 7.6 years after production starts, vs 1.3 years when the manufacturer acts, and cover ~27× more vehicles. |
| Q5 | Do brands look the same in Canada? | Yes. Recall counts per brand in Canada closely track the US (Spearman ρ = 0.92), so the conclusions do not depend on one country's data. |

---

## Step 9 · Build each chart

After building a chart, set its title/subtitle under **Format › General › Title** (text below) and turn on **Data labels** where noted.

### Q1-a · Recall campaigns per year
- **Clustered column chart.** X-axis `Years[year]` (set **X axis › Type › Categorical**), Y-axis `Recall Campaigns`. Data labels on. Colour blue.
- Title: *Recall campaigns per year* · Subtitle: *US NHTSA safety recalls, by report year*

### Q1-b · Vehicles covered by recalls
- **Stacked column chart.** X `Years[year]`, Y `Vehicles Covered (M)`, Legend `Recalls[recall_group]`. Colours: All other recalls blue, Air-bag recalls orange.
- Title: *Vehicles covered by recalls* · Subtitle: *Millions of vehicles; air-bag recalls highlighted*

### Q1-c · Software defects and over-the-air fixes (full width)
- **Line chart.** X `Years[year]`, Y `Software Share` and `OTA Share`. Markers on. Colours blue / orange.
- Title: *Software defects and over-the-air fixes* · Subtitle: *Share of recall campaigns each year*

### Q2-a · Complaints per 100k sold, by brand (left, tall: height ~780)
- **Clustered bar chart.** Y `Brands[brand]`, X `Complaints per 100k Sold`. Sort descending by the measure (… › **Sort axis**).
- Bar colour: **Format › Bars › Color › fx** → *Field value* → `Origin Color`. Data labels on.
- Reference line: **Analytics pane › Average line** isn't the pooled average, so add **Format › X-axis › Constant line** with value `376` (label "All brands").
- Title: *Complaints per 100,000 vehicles sold, by brand* · Subtitle: *Owner complaints ÷ US sales, 2020–2024. Tesla sales are third-party estimates*

### Q2-b · By brand origin (right, top)
- **Clustered column chart.** X `Brands[origin]`, Y `Complaints per 100k Sold`, colour by `Origin Color` (fx). Data labels on.
- Title: *Complaints per 100k sold, by brand origin*

### Q2-c · Recalls vs complaints (right, bottom)
- **Scatter chart.** Values/Details `Brands[brand]`, X `Recalls per Million Sold`, Y `Complaints per 100k Sold`, Size `Units Sold`, Legend `Brands[origin]`. **Format › X axis › Scale type › Log**. Turn on **Category label**.
- Title: *Recalls vs complaints, both per vehicle sold* · Subtitle: *Bubble size = vehicles sold; lower-left is better on both*

### Q3-a · What owners complain about vs what gets recalled
- **Clustered bar chart.** Y `Systems[system]`, X `Recall Mention Share` and `Complaint Mention Share`. Visual filter: `Systems[system]` is not `Other / unknown`. Sort by `Complaint Mention Share`. Colours blue / orange.
- Title: *What owners complain about vs what gets recalled* · Subtitle: *Share of mentions by vehicle system*

### Q3-b · Each brand's weak spots (heatmap)
- **Matrix.** Rows `Brands[brand]`, Columns `Systems[system]`, Values `Complaint Mention Share`.
- Visual filters: `Systems[system]` is not `Other / unknown`; `Brands[brand]` → **Top N** = 15 by `Units Sold`.
- **Format › Cell elements › Background color › fx** → *Gradient*, lowest `#E6F0FB`, highest `#0E3D7E`; turn on **Font color** with the rule white above 25%.
- Turn off row and column subtotals.
- Title: *Each brand's weak spots* · Subtitle: *Share of each brand's complaints by system (rows sum to 100%); 15 best-selling brands*

### Q3-c and Q3-d · Brand spotlight
1. Add a **second slicer** on `Brands[brand]` inside the Q3 area, style **Dropdown**, **Single select** on, default `Toyota`. Title it *Spotlight brand*.
2. **Q3-c: Clustered bar chart.** Y `Systems[system]`, X `Complaint Mention Share` (the brand) and `Complaint Mention Share (All Brands)`. Colours blue / gray `#C3C2B7`. Filter out `Other / unknown`.
   - Title: *Brand spotlight: complaint mix vs all brands*
3. **Q3-d: Clustered bar chart.** Y `Complaints[model]`, X `Complaints Count`, visual filter **Top N** = 10 models by `Complaints Count`. Data labels on.
   - Title: *Brand spotlight: models with the most complaints* · Subtitle: *Raw complaint counts, top 10 models*

✅ Check: with Toyota selected, Q3-c shows Brakes & stability 14.5% and Engine & cooling 12.1%; Q3-d starts with RAV4 (2,510) and Camry (2,148).

### Q4-a · How serious are the complaints?
- **Clustered bar chart.** Y `Brands[brand]`, X `Severe Share`, colour `Origin Color` (fx), sorted descending. Data labels on. (`Severe Share` is blank for brands with fewer than 100 complaints, so they drop out automatically.)
- Title: *How serious are the complaints?* · Subtitle: *Share of each brand's complaints reporting a crash, fire, injury or death*

### Q4-b · How long until a defect is recalled?
Power BI has no built-in box plot, so show the medians:
- **Clustered bar chart.** Y `Recalls[initiator]`, X `Median Lag (years)`. Tooltips: `Recall Campaigns`, `Median Vehicles per Campaign`. Data labels on. Colours: Manufacturer blue, Regulator orange.
- Title: *How long until a defect is recalled?* · Subtitle: *Median years from start of production to the recall, by who started it*
- (Optional) For a real box plot, get **Box and Whisker chart** from **Visualizations › … › Get more visuals** (AppSource), with Category `Recalls[initiator]`, Sampling `Recalls[campaign]`, Value `lag_years`.

### Q5 · Recalls per brand: United States vs Canada (full width)
- **Scatter chart.** Details `Brands[brand]`, X `Brand Recalls`, Y `Canada Recalls`, Legend `Brands[origin]`. Category labels on.
- Title: *Recalls per brand: United States vs Canada* · Subtitle: *Each dot is a brand. Spearman ρ = 0.92*

### Footer
Text box: *Data: NHTSA recalls and complaints; Transport Canada recalls database; US sales by brand compiled from manufacturer sales releases. Complaints are self-reported by owners and are not verified defects. Same-year sales approximate fleet size.*

---

## Step 10 · Edit interactions (makes filtering behave like the Dash version)

In the Dash version each chart **ignores the filter for the dimension it plots**, so you can still compare. Select a slicer → **Format › Edit interactions** → on each chart marked ✗ click the **🚫 (None)** icon. Repeat for every slicer.

| Chart | Year | Origin | Brand | System | Spotlight brand |
|-------|:----:|:------:|:-----:|:------:|:---------------:|
| KPI cards | | | | | ✗ |
| Q1-a, Q1-b, Q1-c | | | | | ✗ |
| Q2-a brand ranking | | | ✗ | | ✗ |
| Q2-b origin | | | | | ✗ |
| Q2-c scatter | | | ✗ | | ✗ |
| Q3-a system mix | | | | ✗ | ✗ |
| Q3-b heatmap | | | | ✗ | ✗ |
| Q3-c spotlight mix | | ✗ | ✗ | ✗ | |
| Q3-d spotlight models | | ✗ | ✗ | | |
| Q4-a severity | | | ✗ | | ✗ |
| Q4-b lag | | | | | ✗ |
| Q5 Canada | | | ✗ | | ✗ |

> The Dash version **highlights** selected brands in gray/colour; Power BI slicers can't do that, so these charts just keep showing all brands. Clicking a bar in a chart cross-highlights the others, which gives a similar effect.

---

## Step 11 · Polish

1. Align each row: Ctrl-select the visuals → **Format › Align › Align top** and **Distribute horizontally**.
2. Titles 13pt, axis labels 10pt (set by the theme).
3. Light gray Y gridlines `#E1E0D9`; no X gridlines.
4. **View › Lock objects** to avoid accidental dragging.

---

## Step 12 · Check the numbers (no filters)

| Where | Should show |
|-------|-------------|
| KPIs | 4,848 · 480.0 · 279,045 · 376 |
| Q1-a | 169 campaigns in 2010 → 426 in 2025 |
| Q2-a | Lexus 117 and Toyota 164 (lowest); Chrysler 909 and Dodge 863 (highest) |
| Q2-b | Japan 266 · United States 450 · South Korea 488 · Europe 343 |
| Q4-a | Lexus 12.4% (highest), Ford 4.2% (lowest) |
| Q4-b | Manufacturer 1.3 years · Regulator 7.6 years |

If something is off, the usual causes are:
1. 2026 rows were not filtered out (Step 1.4);
2. a relationship is missing or has the wrong direction (Step 2);
3. an interaction wasn't set correctly (Step 10).

---

## Step 13 · Save and export

1. **File › Save as** → `powerbi/dashboard.pbix` (replace the old salary file).
2. For submission or slides: **File › Export › Export to PDF**, or take screenshots.
3. If you re-run `01_cleaning.ipynb`: **Home › Refresh**.

---

## Step 14 · Troubleshooting

| Problem | Fix |
|---------|-----|
| Origins sort alphabetically | **Sort by column** from Step 3 isn't set |
| System slicer has no effect on complaint charts | `Complaints → ComplaintSystems` relationship must have cross filter **Both** |
| Vehicles covered is far too high | You used `SUM(units_affected)`; use the `Vehicles Covered` measure |
| "Circular dependency" when creating `recall_group` | Create `recall_key` columns and the relationships first, then `recall_group` |
| Brand bars all the same colour | **Bars › Color › fx** must use *Field value* → `Origin Color` |
| CSV can't be found when opening the file | **Home › Transform data › Data source settings › Change Source**, point to `data/processed/` |

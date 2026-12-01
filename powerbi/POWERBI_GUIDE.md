# Power BI Dashboard: Step-by-Step Guide

Goal: use Power BI Desktop to rebuild the dashboard from `dashboard/app.py` (the Dash version) **as closely as possible**, with the same filters, KPI cards, Q1–Q4 sections, and findings.

Companion files in this folder:

| File | Purpose |
|------|---------|
| `salary_theme.json` | Theme file with the same colors as the Dash version (imported in Step 3) |
| `measures.dax` | All calculated columns and measures, ready to copy and paste (Steps 4 and 5) |
| `dashboard.pbix` | Your saved Power BI file (Step 13) |

> **Before you start:** Power BI Desktop only runs on Windows. On a Mac, use a Parallels virtual machine, a campus lab computer, or the online Power BI Service (which has fewer features).
> Menu names are from the English version of Power BI and are shown in **bold**.

---

## Step 1 · Import the data

1. Open Power BI Desktop → **Home › Get data › Text/CSV**.
2. Select `data/processed/salaries_clean.csv` → click **Transform Data** (not Load).
3. In the Power Query Editor, check each column's type (the icon to the left of the column name):

   | Column | Should be |
   |--------|-----------|
   | `work_year`, `experience_order`, `salary_usd`, `salary_local`, `remote_ratio`, `company_size_order` | **Whole Number** (123) |
   | `is_us_company`, `title_is_generic`, `lives_in_company_country`, `is_exact_duplicate`, `is_outlier` | **True/False** |
   | All other columns | **Text** (ABC) |

   If a type is wrong, click the icon next to the column name and change it.
4. In **Query Settings › Name** on the right, rename the query to `Salaries`.
5. **Home › Close & Apply**.

✅ Check: the **Data** pane on the right shows a `Salaries` table with 24 columns.

---

## Step 2 · Set sort orders and data categories

Without this, experience levels sort alphabetically (Entry, Executive, Mid, Senior), which is wrong.

1. Switch to **Table view** on the left (the table icon).
2. Select the `experience` column → **Column tools › Sort by column › experience_order**.
3. Select the `company_size_label` column → **Sort by column › company_size_order**.
4. Select the `company_country` column → **Column tools › Data category › Country/Region** (needed for the map).
5. Select the `salary_usd` column → **Column tools › Format › Currency**, with 0 decimal places.

---

## Step 3 · Import the theme (colors)

**View › Themes › Browse for themes** → select `powerbi/salary_theme.json`.

After importing, the default chart colors are blue `#2A78D6`, orange `#EB6834`, and aqua `#1BAF7A`, the same as the Dash version. The page background is light gray, and each visual sits on a white card with a thin rounded border.

---

## Step 4 · Create calculated columns

Go to **Modeling › New column** and paste each of the three formulas from the "CALCULATED COLUMNS" part of `measures.dax` (one at a time, pressing Enter after each):

| Column | Purpose |
|--------|---------|
| `Location` | "US" / "Non-US", used by the Company location slicer |
| `Salary Band` | $10k salary bands, used by the salary distribution chart |
| `Arrangement Order` | Sort order for work arrangement (On-site, Remote, Hybrid) |

Then select the `work_arrangement` column → **Sort by column › Arrangement Order**.

---

## Step 5 · Create measures

1. (Recommended) **Home › Enter data** to create an empty table named `_Measures`, which keeps all measures in one place.
2. Select the `_Measures` table → **Modeling › New measure**, then paste each formula from the "MEASURES" part of `measures.dax`, one at a time.
3. Set the formats (select a measure → **Measure tools › Format**):

   | Measure | Format |
   |---------|--------|
   | `Median Salary`, `Median (n≥…)`, `Median US …`, `P25/P75 Salary` | Currency, 0 decimal places |
   | `Remote Share`, `Step Up %`, `vs US %` | Percentage, 0 decimal places |
   | `Records` | Whole number with thousands separator |

> **Why measures like `Median (n≥30)`?** When a group has fewer records than the threshold, the measure returns blank, so the chart hides that group automatically. This matches the Dash version's rule of hiding groups that are too small.

---

## Step 6 · Set the page size

The Dash version is one long scrolling page. In Power BI, use one tall canvas:

1. Click an empty part of the canvas (no visual selected) → in the **Visualizations** pane on the right, click the **paintbrush icon** (labelled **Format your report page** in newer versions) → expand **Canvas settings** → set Type to **Custom**, width **1280**, height **3400**.
   - If the right pane is missing: open it with **View › Visualizations**.
   - In newer Power BI versions, formatting is a separate pane: open it with **View › Format**.
2. **View › Page view › Fit to width**, so readers can scroll up and down.

Suggested layout (in px). Select any visual and enter the numbers in **Format › General › Properties › Size / Position** to place it exactly:

| Block | Y range | Contents |
|-------|---------|----------|
| Title | 20–90 | Title + subtitle |
| Filter bar | 100–170 | 4 slicers |
| KPIs | 185–265 | 4 cards |
| Overview | 290–655 | Section header + salary distribution chart |
| Q1 | 680–1540 | Section header + role bar chart and experience column chart (side by side) + heatmap (full width) |
| Q2 | 1565–1990 | Section header + two line charts (side by side) |
| Q3 | 2015–2440 | Section header + two column charts (side by side) |
| Q4 | 2465–3305 | Section header + map and country bar chart (side by side) + three-country line chart (full width) |
| Footer | 3320–3360 | Data source note |

For two visuals side by side: left X=24, width 608; right X=648, width 608. For a full-width visual: X=24, width 1232.

---

## Step 7 · Title and filter bar

### 7.1 Title
**Insert › Text box**, placed at (24, 20), width 1232, height 70:

- Line 1 (28pt, bold): `What Drives Data & AI Salaries?`
- Line 2 (12pt, gray `#52514E`): `150,541 full-time salary records from the ai-jobs.net salary survey, 2020–2025. All salaries in USD; all comparisons use medians.`

### 7.2 Four slicers
**Insert › Slicer** (or click the slicer icon in the Visualizations pane):

| Slicer | Field | Settings |
|--------|-------|----------|
| Year | `work_year` | **Format › Slicer settings › Style: Between** (slider) |
| Company location | `Location` | Style: **Tile**; turn off **Selection › Single select** to allow multiple; nothing selected = all |
| Experience | `experience` | Style: **Dropdown**; turn on **Multi-select with Ctrl** |
| Role family | `role_family` | Style: **Dropdown**; in **Filters on this visual**, exclude `Other / Unspecified` |

Place the four slicers in one row at Y=100. To mimic the Dash filter bar card, you can put a white rounded rectangle behind them first (**Insert › Shapes › Rounded rectangle**).

---

## Step 8 · KPI cards

**Insert › Card** (called **Card (new)** in newer versions). Make 4 cards at Y=185, each 296 wide with 16 px gaps:

| Card | Field | Label |
|------|-------|-------|
| 1 | `Median Salary` | Median salary |
| 2 | `Middle 50% Range` | Middle 50% of salaries |
| 3 | `Remote Share` | Fully remote |
| 4 | `Records` | Records in view |

Set the display units to **Thousands** or **None** so values show as `$147k` and `21%`.

✅ Check (with no filters applied): $147k | $106k – $198k | 21% | 150,541. These match the Dash version's KPIs.

---

## Step 9 · Section header template

Each section (Overview, Q1–Q4) starts with a text box containing three lines:

```
Q1                                   ← small tag, 12pt, blue #2A78D6, bold
Which roles pay the most, and how much does experience add?   ← 18pt bold
Finding: ML/AI engineering has the highest median ($180k)...  ← 12pt, gray
```

Text for all five sections (copy as is):

| Tag | Question | Finding |
|-----|----------|---------|
| Overview | How are salaries distributed? | Most salaries fall between $100k and $200k, with a long tail of very high earners, which is why the dashboard compares medians rather than averages. |
| Q1 | Which roles pay the most, and how much does experience add? | ML/AI engineering has the highest median ($180k); analytics & BI and data governance have the lowest (~$100k). The first promotion (Entry → Mid, +49%) is the biggest raise, and later steps add less. |
| Q2 | How has the market changed since 2022? | Salaries rose through 2024 and levelled off in 2025. ML/AI pay jumped in 2023 and has kept a ~$75k lead over analytics, but it is no longer rising. |
| Q3 | Does remote work pay more? | No. At US companies, remote roles pay 3–10% less than on-site roles from Entry to Senior level. Remote jobs also became much rarer: from 53% of records in 2022 to about 20% in 2024–25. |
| Q4 | How much does location matter? | Location is the largest single driver: US companies pay about 2× the UK and 4× India, and the gap holds at every experience level. |

For each visual's title and subtitle, turn on **Title** and **Subtitle** under **Format › General › Title**. The text for each chart is listed below.

---

## Step 10 · Build each chart

> After building each chart, fill in its title and subtitle under **Format › General › Title**, and turn on **Data labels**.

### Overview · Salary distribution
- Visual: **Clustered column chart**
- X-axis: `Salary Band`; Y-axis: `Records`
- **Format › X-axis › Type: Continuous**
- Median reference line: **Analytics › Constant line** (X-axis) → click **fx** next to Value → choose `Median Salary` → turn on **Data label**
- Title: `Salary distribution`; subtitle: `Records per $10k band (above $500k grouped in the last bar)`

### Q1-a · Median salary by role family
- Visual: **Clustered bar chart** (horizontal)
- Y-axis: `role_family`; X-axis: `Median (n≥30)`
- Sort: **⋯ (top right) › Sort axis › Median (n≥30)**, descending
- Filter: **Filters on this visual** → `role_family`, exclude `Other / Unspecified`
- Color: blue `#2A78D6`; set data label display units to Thousands
- Title: `Median salary by role family`; subtitle: `Groups with ≥ 30 records`

### Q1-b · Median salary by experience level
- Visual: **Clustered column chart**
- X-axis: `experience` (already sorted by experience_order); Y-axis: `Median (n≥30)`
- Step-up labels: put `Step Up %` in **Data labels › Detail** (shows +49% etc. under the amount), and also drag `Step Up %` into **Tooltips**
- Colors: **Columns › Color › fx** → set rules from light to dark blue (Entry `#86B6EF`, Mid `#3987E5`, Senior `#1C5CAB`, Executive `#0D366B`); or just use one blue for simplicity
- Title: `Median salary by experience level`; subtitle: `% = increase over the previous level`

### Q1-c · Role family × experience heatmap
- Visual: **Matrix**
- Rows: `role_family`; Columns: `experience`; Values: `Median (n≥30)`
- Filter: `role_family`, exclude `Other / Unspecified`
- Heatmap colors: **Values › right-click › Conditional formatting › Background color** → Gradient, minimum `#CDE2FB`, maximum `#0D366B`; then add a **Font color** rule so larger values use white text
- Turn off **Row subtotals** and **Column subtotals**
- Title: `Role family × experience`; subtitle: `Median salary; cells with < 30 records left blank`

### Q2-a · Median salary by year
- Visual: **Line chart**
- X-axis: `work_year` (**Format › X-axis › Type: Categorical**)
- Y-axis: `Median US Companies (n≥100)` and `Median All Companies (n≥100)`
- Filter: `work_year` ≥ 2022
- Colors: US = blue `#2A78D6`, All = orange `#EB6834`; turn on **Markers**
- Title: `Median salary by year`; subtitle: `2022–2025; years with < 100 records hidden`

### Q2-b · Salary trend by role family
- Visual: **Line chart**
- X-axis: `work_year`; Y-axis: `Median (n≥100)`; Legend: `role_family`
- Filters: `work_year` ≥ 2022; `role_family`, exclude `Other / Unspecified`
- Colors (**Format › Lines › Colors**, one series at a time): ML / AI Engineering = blue `#2A78D6`, Data Science & Quant = orange `#EB6834`, Analytics & BI = aqua `#1BAF7A`, **all other families gray `#C3C2B7`**, with a thinner **Stroke width** for the gray lines
- Title: `Median salary by role family`; subtitle: `Gray = other families; points with < 100 records hidden`

### Q3-a · Work arrangement share by year
- Visual: **100% stacked column chart**
- X-axis: `work_year`; Y-axis: `Records`; Legend: `work_arrangement`
- Colors: On-site = blue `#2A78D6`, Remote = orange `#EB6834`, Hybrid = aqua `#1BAF7A`
- Show data labels as percentages
- Title: `Work arrangement by year`; subtitle: `Share of records; 2020–2021 are small samples`

### Q3-b · On-site vs. remote pay at US companies
- Visual: **Clustered column chart**
- X-axis: `experience`; Y-axis: `Median (n≥30)`; Legend: `work_arrangement`
- Filters: `is_us_company` = True; `work_arrangement`, select only On-site and Remote
- Colors as above
- Title: `On-site vs. remote pay at US companies`; subtitle: `Median salary; groups with ≥ 30 records`

### Q4-a · World map
- Visual: **Filled map** (if the map doesn't appear, see Step 14, Troubleshooting)
- Location: `company_country`; Tooltips: `Median (n≥50)`, `Records`
- Colors: **Fill colors › fx** → Format style: Gradient → field `Median (n≥50)`, minimum `#CDE2FB`, maximum `#0D366B`
- Filter: **Filters on this visual** → `Records` ≥ 50
- Title: `Median salary by company country`; subtitle: `Countries with ≥ 50 records`

### Q4-b · Median salary by country (US highlighted)
- Visual: **Clustered bar chart**
- Y-axis: `company_country`; X-axis: `Median (n≥100)`; Tooltips: `vs US %`, `Records`
- Filter: `Records` ≥ 100; sort by median salary, descending
- Highlight the US: **Bars › Color › fx** → Format style: **Field value** → choose `Country Bar Color`
- Title: `Countries compared`; subtitle: `Countries with ≥ 100 records; US highlighted`

### Q4-c · US / Canada / UK by experience level
- Visual: **Line chart**
- X-axis: `experience`; Y-axis: `Median (n≥30)`; Legend: `company_country`
- Filter: `company_country`, select only United States, Canada, and United Kingdom
- Colors: US = blue, Canada = orange, UK = aqua; turn on Markers; set the Y-axis minimum to 0
- Title: `US vs. Canada vs. UK by experience`; subtitle: `Points with < 30 records hidden`

### Footer
Text box (10pt, gray): `Data: ai-jobs.net salary survey via github.com/foorilla/ai-jobs-net-salaries (CC0). Self-reported and US-heavy (90% US companies); results describe survey respondents, not every data job worldwide.`

---

## Step 11 · Edit interactions (key step: makes filtering behave like the Dash version)

In the Dash version, each chart **ignores the filter for the dimension it plots**. For example, the role chart ignores the Role family filter; otherwise, selecting one role would leave a single bar with nothing to compare. In Power BI, use **Edit interactions**:

1. Select a slicer (for example, Role family).
2. In the top menu, click **Format › Edit interactions**.
3. Small icons appear in the top-right corner of the other visuals. On each chart that should ignore this slicer, click the **🚫 (None)** icon.
4. Repeat for each slicer, then click **Edit interactions** again to exit.

Use this table (✗ = click 🚫, blank = keep the default filtering):

| Chart | Year | Company location | Experience | Role family |
|-------|:----:|:----------------:|:----------:|:-----------:|
| KPI cards, salary distribution | | | | |
| Q1-a role bar chart | | | | ✗ |
| Q1-b experience column chart | | | ✗ | |
| Q1-c heatmap | | | ✗ | ✗ |
| Q2-a yearly trend | ✗ | ✗ | | |
| Q2-b role-family trend | ✗ | | | ✗ |
| Q3-a work arrangement share | ✗ | | | |
| Q3-b on-site vs remote | | ✗ | ✗ | |
| Q4-a map | | ✗ | | |
| Q4-b country bar chart | | ✗ | | |
| Q4-c three-country comparison | | ✗ | ✗ | |

Click interactions **between charts** (click a bar and the other charts respond) are on by default. You can keep them; this is a feature Power BI has that the Dash version doesn't.

> One small difference from the Dash version: when you select roles in Dash, the role chart **highlights** the selected roles and grays out the rest. Power BI slicers can't highlight like that, so the role chart simply keeps showing all roles. Clicking a bar in the chart highlights the other charts, which gives a similar effect.

---

## Step 12 · Polish and check

1. **Alignment:** hold Ctrl to select the visuals in one row → **Format › Align › Align top** and **Distribute horizontally**.
2. **Consistent fonts:** titles 13pt, axis labels 10pt (the theme sets these; fix any chart that differs).
3. **Gridlines:** set Y-axis **Gridlines** to light gray `#E1E0D9`; no X-axis gridlines.
4. **Tooltips:** add `Records` to each chart's **Tooltips** so hovering shows the sample size.
5. **Lock the layout:** **View › Lock objects** to avoid accidental dragging.

✅ **Check the numbers** (no filters applied; compare with the Dash version and the notebooks):

| Where | Should show |
|-------|-------------|
| KPIs | $147k \| $106k – $198k \| 21% \| 150,541 |
| Q1-a | ML / AI Engineering $180k (highest), Data Governance & Management $98k (lowest) |
| Q1-b | Entry $88k → Mid $130k → Senior $161k → Executive $189k |
| Q2-a | US: 2022 $142k → 2024 $154k → 2025 $151k |
| Q3-a | Remote 53% in 2022 → 20% in 2025 |
| Q4-b | United States $152k, Canada $120k, United Kingdom $76k |

If something doesn't match, the usual causes are: ① wrong column types in Step 1; ② Other / Unspecified not excluded from Role family; ③ Edit interactions not set correctly.

---

## Step 13 · Save and export

1. **File › Save as** → save to `powerbi/dashboard.pbix`.
2. For submission or presenting: **File › Export › Export to PDF**, or take screenshots for the slides.
3. If you re-run `01_cleaning.ipynb` and the CSV changes: **Home › Refresh**.

---

## Step 14 · Troubleshooting

| Problem | Fix |
|---------|-----|
| Experience levels show as Entry, Executive, Mid, Senior | **Sort by column** from Step 2 isn't set |
| The map visual is gray or says it's disabled | **File › Options and settings › Options › Security** → check **Use Map and Filled Map visuals**, then restart Power BI |
| Some countries appear in the wrong place on the map | Make sure `company_country` has **Data category** set to Country/Region |
| `Step Up %` is blank | Expected for Entry, which has no previous level; the other levels should show a value |
| Some bars disappear after filtering | Expected: groups below the minimum record count (30/50/100) are hidden, using the same rules as the Dash version |
| Opening the file says the CSV can't be found | **Home › Transform data › Data source settings** → **Change Source**, and point it to `data/processed/salaries_clean.csv` again |

# Rooftop Solar Savings Estimator

An end-to-end analysis of rooftop solar in eight Indian cities using SQL and Python. It uses ten years of real daily sunshine and temperature data to estimate how much energy a home system produces, how steady that is from year to year, how much money it saves and how long it takes to pay for itself. The goal is to answer the question a home owner would ask, and to show which assumption matters most.

## Project Objectives

- Estimate the yearly energy of 1 kWp of panels in Ahmedabad, Bengaluru, Chennai, Delhi, Hyderabad, Jaipur, Kolkata and Mumbai
- Measure how steady the output is from year to year and give a typical-year (P50) and a bad-year (P90) figure
- Show how the monsoon and winter haze change the output through the year
- Work out savings, payback time, net present value and internal rate of return for a 3 kWp home system
- Test which assumption (tariff, price, sunshine, tariff growth, degradation, discount rate) changes the answer most
- Compare the effect of the city with the effect of the electricity tariff

## Repository Structure

```
Rooftop-Solar-Savings-Estimator/
├── dataset/
│   ├── cities.csv                   # The 8 cities with latitude and longitude
│   └── daily_weather.csv            # Daily sunshine and temperature, 2015-2024 (29,224 rows)
├── sql/
│   └── solar_analysis.sql           # 6 named queries used by the notebook
├── images/                          # Charts used in this README
├── .github/workflows/
│   └── fetch_weather.yml            # Manual GitHub Action that downloads the weather data
├── fetch_weather.py                 # Downloads the data from the Open-Meteo API
├── build_database.py                # Loads the CSVs into SQLite and creates the daily yield view
├── solar_model.py                   # Energy model and cash-flow model (payback, NPV, IRR)
├── solar_analysis.ipynb             # Analysis with outputs, charts and sensitivity tests
├── requirements.txt
├── .gitignore
└── README.md
```

## Dataset

The weather data comes from the [Open-Meteo Historical Weather API](https://open-meteo.com) (daily total sunshine in MJ per m2, maximum and mean temperature), which is built from weather-model reanalysis. It is not measured by a sensor on a roof. `fetch_weather.py` downloads it and the GitHub Action `fetch_weather.yml` ran that script and committed the result.

| Column | Description |
|--------|-------------|
| `city` | One of the 8 cities |
| `date` | Day, from 2015-01-01 to 2024-12-31 |
| `radiation_mj_m2` | Total sunshine energy on a flat surface that day (MJ per m2) |
| `temp_max_c` | Highest air temperature (C) |
| `temp_mean_c` | Average air temperature (C) |

Things to know about the data:
- Every city has 3,653 days and there are no missing values or duplicates
- Weather-model data is good for comparing cities, but it does not include shading, roof direction or local dust
- The money inputs (system cost, tariff, tariff growth) are illustrative defaults in `solar_analysis.ipynb`, and are not current prices, state tariff slabs or subsidies

## Methodology

**1. Database**: `build_database.py` loads the CSVs into SQLite and creates a view `daily_yield` with the energy produced per kWp on every day.

**2. Energy model**: `energy = sunshine (kWh per m2) x 1.05 tilt gain x 0.86 system efficiency x temperature factor`. Output falls 0.4% for every degree the panel is above 25 C, with the panel running 20 C hotter than the air. It is a simplified model in the style of the PVWatts calculator. The same model is written in SQL and in Python, and the notebook checks that they agree for every city and year.

**3. SQL analysis**: `sql/solar_analysis.sql` holds 6 queries using views, CTEs, window functions (`rank`), a correlated subquery and conditional aggregation: data coverage, monthly sunshine, yearly yield per city, share of energy by season and the share of low-output days.

**4. P50 and P90**: The typical year is the median of the ten yearly totals, and the bad year is their 10th percentile.

**5. Economics**: `solar_model.py` builds 25 years of cash flows (savings from the tariff growing each year, panel degradation, maintenance, an inverter replacement in year 12) and computes payback, NPV at an 8% discount rate and IRR.

**6. Sensitivity**: A payback grid for tariff and system price, and a tornado chart that changes one assumption at a time.

## Key Results

| KPI | Value |
|-----|-------|
| Weather data | 29,224 daily rows, 8 cities, 2015 to 2024 |
| Typical yearly energy per kWp | 1,374 kWh (Kolkata) to 1,615 kWh (Chennai) |
| Year-to-year variation | 1.9% (Chennai) to 3.8% (Jaipur) |
| Share of the year's energy made in June-September | 26.6% (Mumbai) to 34.3% (Delhi) |
| Payback of a 3 kWp system (illustrative prices) | 4.6 years (Chennai) to 5.4 years (Kolkata) |
| 25-year NPV of the system | Rs 2.3 lakh (Kolkata) to Rs 3.1 lakh (Chennai) |
| Payback spread across cities vs across tariffs | 0.8 years vs 2.6 years |

### Visuals

| Sunshine by city and month | Yearly energy per kWp |
|---|---|
| ![Monthly sunshine](images/monthly_sunshine_heatmap.png) | ![Annual yield](images/annual_yield_by_city.png) |

| Payback by city | Payback for different tariffs and prices |
|---|---|
| ![Payback by city](images/payback_by_city.png) | ![Payback sensitivity](images/payback_sensitivity.png) |

| What moves the project value most |
|---|
| ![NPV tornado](images/npv_tornado.png) |

### Insights

- Chennai and Bengaluru are the sunniest (5.4 kWh per m2 a day) and Kolkata the least sunny (4.6). A typical year of 1 kWp gives 1,615 kWh in Chennai and 1,374 kWh in Kolkata, so the best city is 17.5% ahead.
- The output is steady. A bad year (P90) is only 1.3% to 3.7% below a typical one.
- The monsoon is not a dead season. June to September still gives 27% to 34% of the year's energy. Mumbai is the exception: its July is half of its April and 19.8% of its monsoon days produce less than half of a normal day.
- Delhi's December and January are about half as sunny as its April and May.
- At the same price and tariff, payback is 4.6 years in Chennai and 5.4 years in Kolkata, and a bad year adds at most 0.2 years.
- The city matters less than the tariff. Across the 8 cities payback changes by 0.8 years, while a tariff between Rs 6 and Rs 10 changes it by 2.6 years in Hyderabad.
- The biggest swings in the project's value come from the tariff (plus or minus 20% moves the NPV by Rs 98,000) and from the two assumptions about the future, tariff growth and the discount rate (about Rs 180,000 each).

### Recommendations

1. Start from your own electricity bill and installer quotes, since they move the payback more than the city does.
2. Plan with the typical year and check a bad year as a downside case.
3. Expect seasonal swings: low July output in Mumbai and low winter output in Delhi, Jaipur and Kolkata.
4. Treat tariff growth as the weakest assumption and test a low-growth case.

> **Note:** The weather data is model-based and the energy model is simplified and not checked against measured output, so use a design tool and a site visit before buying. The cost (Rs 60,000 per kW), tariff (Rs 8 per kWh) and tariff growth (3% a year) are illustrative and use the same values in every city, which isolates the effect of sunshine. All energy is valued at the tariff, as under net metering. Subsidies, loans, taxes and shading are not included, and the P90 is based on only 10 years of data.

## Getting Started

```bash
# 1. Clone the repository
git clone https://github.com/nikhilasoliya00/Rooftop-Solar-Savings-Estimator.git
cd Rooftop-Solar-Savings-Estimator

# 2. (Optional) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) download the weather data again
python fetch_weather.py

# 5. Build the SQLite database from the CSV files
python build_database.py

# 6. Open the notebook
jupyter notebook solar_analysis.ipynb
```

The model can also be used on its own:

```python
import solar_model as sm

cash_flows = sm.project(1540, capacity_kw=3, cost_per_kw=60000, tariff=8)
print(sm.summary(cash_flows))
```

## Tech Stack

SQL (SQLite), Python, Pandas, NumPy, Matplotlib, Seaborn, Jupyter Notebook, GitHub Actions

## Data Source

Open-Meteo, *Historical Weather API*, https://open-meteo.com (CC BY 4.0).

## Author

**Nikhil Asoliya**: [GitHub](https://github.com/nikhilasoliya00)

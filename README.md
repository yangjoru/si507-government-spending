# Public Spending Explorer
A taxpayer-oriented comparative government spending transparency tool — SI 507 capstone, Olive (Yang Chiao Ju).

Explore 39 countries and four regional aggregates, with annual COFOG government expenditure from OECD and Eurostat. Compare expenditure shares or GDP-PPP-adjusted international dollars per resident; never compare unconverted currencies. Regional aggregates are excluded from country rankings.

## Run on your own computer

Python 3.10+ is recommended. From this project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The dashboard opens in your browser. Choose one of five exploration modes from the sidebar.

If you cannot install dependencies, the CLI uses only the Python standard library:

```bash
python3 main.py summary
python3 main.py breakdown --country USA --year 2024
python3 main.py compare --countries USA DEU JPN --year 2024 --category GF07
python3 main.py trends --country DEU --category GF07 --start 2019 --end 2024
python3 main.py ranking --year 2024 --category GF09
python3 main.py subcategories --country DEU --year 2024 --category GF09
```

GF07 means Health, GF09 Education. For missing Level 2 data, try USA instead of DEU in the last example.

## Test and reproduce evidence
```bash
python -m pytest -q
python -m unittest discover -s tests -v
python benchmark.py
python validate_sources.py
```

23 tests passed using the standard-library unittest runner during development. The pytest runner and Streamlit could not be installed in the build environment; run both locally before submitting. App syntax and all CLI modes were checked. Benchmark and overlap output are preserved as text files.

## Files
- spending.py — CSV ingestion, country code harmonization, immutable records, nested index, taxonomy tree and all five queries
- app.py — Streamlit interface
- ppp.py — indexed population and GDP PPP conversion
- main.py — dependency-free CLI
- tests/ — synthetic and real-data contract tests
- benchmark.py — measured flat-list versus hash lookup comparison
- validate_sources.py — percentage-based overlap audit
- SPEC.md — system contract, complexity discussion and falsification condition
- AI_LOG.md — AI assistance record; update it with your actual review and changes
- data/ — four compact CSV extracts, no external runtime access needed
- benchmark_results.txt, source_validation.txt — reproducible evidence
- DEMO_GUIDE.md — suggested video outline and submission checks (not a recorded video)

## Data and limitations
OECD [Annual government expenditure by function (COFOG)](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_NASEC10%40DF_TABLE11&df[ag]=OECD.SDD.NAD&df[vs]=1.1), and Eurostat [gov_10a_exp](https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table?lang=en). Both are general government annual total expenditure. OECD is preferred for a complete country-year, Eurostat fills additional country-years. The sources are not summed; amounts are in millions of their reported currencies. Recent observations may be provisional. Some countries lack Level 2, and reported zero is distinct from unavailable data. See SPEC.md for details.

## PPP measurement
In the sidebar, choose **PPP-adjusted USD per capita** or the original share metric. The new measurement works in all five dashboard views; the CLI retains its original share-based behavior. Inputs: OECD Historical population data (DF_POP_HIST, 1.0; total age, total sex, historical, persons), and Annual Purchasing Power Parities and exchange rates (DF_TABLE4, 2.0; PPP_B1GQ, national currency per US dollar, annual). The compact inputs contain 3,080 population and 1,905 PPP records. GDP growth rates were not used. Formula: amount in millions × 1,000,000 / GDP PPP / population. Currency must match exactly. No conversion is attempted with a missing factor, population, nonmatching currency or aggregate. 948 country-years are convertible; 33 countries have convertible 2024 health data. This is current international dollars per resident, not constant-price spending, not PPP for the specific sector, and not the amount paid by an individual taxpayer.

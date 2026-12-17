# System specification — Public Spending Explorer

## Purpose and contract

This tool helps citizens understand and compare how general governments allocate public expenditure. It receives local CSV extracts of annual COFOG government expenditure and returns reported amounts, spending shares, comparisons, time series, rankings and available child-category observations. It does not estimate missing spending, measure individual tax liabilities, or evaluate government effectiveness.

## Data contract

- OECD: [Annual government expenditure by function (COFOG), table 11](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_NASEC10%40DF_TABLE11&df[ag]=OECD.SDD.NAD&df[vs]=1.1). Compact extract: 67,666 rows, 34 countries and two aggregates, annual 1990–2025 (coverage varies). SECTOR=S13, TRANSACTION=OTE, UNIT_MULT=6, national currency at current prices. Retained fields: country code and name, year, expenditure code and label, observation, currency, multiplier, observation status, sector, transaction and consolidation. Original broader extract obtained by Olive.
- Eurostat: [General government expenditure by function, gov_10a_exp](https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table?lang=en). Compact extract: 71,079 rows. sector=S13, na_item=TE, unit=MIO_EUR. Retained fields: geographic code/name, year, COFOG code/label, observation, unit, flag, sector and indicator. Annual 1990–2025, varying coverage. 
- The two compact extracts were created by selecting columns without dropping rows or changing the retained values. Raw data can be retrieved from their respective official data explorers.
- Eurostat alpha-2 codes are mapped explicitly to OECD country codes, including EL to GRC. Aggregate codes remain unchanged. OECD _T and Eurostat TOTAL become TOTAL. GF01–GF10 are first-level functions; six-character GF codes have the first four characters as their parent.
- Each source-country-year-code must be unique; duplicates raise an error. Empty or explicitly missing observations are excluded. Numeric zero and negative values are preserved. Source-specific flags are retained verbatim. No interpolation is performed; original amounts remain unchanged. Optional GDP PPP conversion is a separate analytical measure.
- Select one source for an entire country-year: OECD first when all ten Level 1 categories plus positive TOTAL are available, otherwise Eurostat when complete. Exclude incomplete top-level groups. Never add or average overlapping sources. Never fill absent OECD Level 2 values from Eurostat individually because this would mix denominators/sources. The selected source is shown with results.
- Data coverage after ingestion: 138,745 input rows, 615 missing Eurostat observations, 1,160 selected country-year groups (980 OECD / 180 Eurostat), 80,800 selected records, 39 countries and 4 aggregates. All 1,160 groups meet the completeness rule. Coverage is not uniform across years or Level 2 categories.
- Cross-source check: validate_sources.py matched 7,680 Level 1 shares across 768 overlapping country-years. Maximum absolute gap ~0.020174 percentage points; none exceeded 0.1 percentage point (see source_validation.txt). This supports comparing these extracts at Level 1; it does not establish perfect methodological equivalence.
- The original share-based comparisons and historical trends use percentage of the same country-year reported total, not unconverted nominal amounts. Level 2 shares use the reported parent amount, not the sum of children. If the denominator is nonpositive or an observation is unavailable, share is None. The top-level shares may differ slightly from 100 due to rounding; child shares can be incomplete and negative observations are valid. Source revisions and provisional values may affect comparisons.

## Interface and five interaction contracts

| Operation | Input | Output / invariant |
|---|---|---|
| Spending breakdown | country, year | Ten first-level shares, no total or children counted a second time |
| Country comparison | area list, year, function | Same function relative to each country's own total; missing is None |
| Historical trends | country, function, inclusive year range | One value per year including missing years as None |
| Country ranking | year, function | Descending valid shares, ties by country code; no regional aggregates by default |
| Subcategory explorer | country, year, Level 1 code | Observed descendant codes only; shares of reported parent; empty list if absent |

Amounts are in millions of stated currency. Share is a percentage, not a fraction. Unknown lookups return None; invalid subcategory parent raises ValueError. The Streamlit interface is optional; a standard-library CLI exposes all five operations.

## Data structure and algorithm decision

The flat CSV record list is suitable for one-pass import, but interactive queries repeat the same country-year-category lookups. SpendingDatabase builds a nested hash-based index: country -> year -> category -> Observation. All records in a country-year are from the same source and currency. Observation is immutable; CategoryTree holds a single taxonomy with root TOTAL, ten Level 1 nodes, and their Level 2 children. Children are derived from category codes rather than fragile label matching. Depth-first traversal visits only descendants of a requested branch, not unrelated rows. Python's built-in stable sorting orders rank results using (-share, country code), giving deterministic ties.

Let n be the number of selected observations, c the number of queried countries, k the ten top-level categories, y the number of requested years, g the number of taxonomy nodes, and s the descendant count. The expected costs after index construction are:

| Operation | Index/tree | Straightforward flat list |
|---|---|---|
| Build/import | O(n + g) expected for indexing (source-group key sorting also O(h log h) for h country-years) | O(n) import |
| Single lookup | O(1) average | O(n) |
| Breakdown | O(k) | O(n) with a single group scan |
| Compare c countries for one function | O(c) | O(n + c) with one scan collecting matches |
| Historical trend | O(y) | O(n + y) with one scan and year map |
| Ranking | O(c log c) | O(n + c log c) |
| Explore children | O(s) | O(n) scan for matching prefix |

The indexed design uses O(n + g) storage plus dictionary overhead; build cost is amortized across repeated queries. For ranking, sorting is necessary on either representation; comparing a flat scan is fairer than asserting the flat implementation must repeatedly scan for every result. A taxonomy tree is useful for hierarchical output and avoiding double-counting, not a claim that recursion is faster than every possible prefix lookup. A flat representation can be correct, but a naive sum across all rows double-counts parents and children. A dictionary alone can accomplish the same lookups; the tree expressly represents parent-child semantics.

### Evidence

benchmark.py measures five repeated timings for 300 exact lookups on 1,000, 10,000, and 80,800-record subsets, checking both methods return identical results before measuring. It reports median elapsed milliseconds; see benchmark_results.txt for this environment. Index construction, UI rendering, and full-scan group queries are not included. Timings vary by hardware. The data is modest; repeated lookups benefit from indexing but flat scanning is feasible for occasional use.

## Falsification line

If any indexed share differs from the same source-country-year-category amount divided by its reported TOTAL (or reported parent for a child), if a missing child is returned as zero, or if a ranking is not descending over available non-aggregate countries, the system violates its contract.

## Evaluation and limitations

Tests include a fixture with intentionally conflicting totals and child sums, a zero denominator, reported zero versus missing records, tied rankings, aggregates, a missing year, absent subcategories, and comparisons against a flat list; real data tests reconcile all Level 1 shares to within 0.02 percentage points and check source selection and known USA health share. The tests use unittest classes and are discoverable by pytest. 
The US extract reports zero environmental protection for some years; this must not be interpreted as proof of no environmental spending. USA, Korea and Chile lack Level 2 coverage in the supplied OECD extract; additional countries or years have partial detail. COFOG is internationally standardized but national implementation and flags can differ. No causal inference, constant-price inflation adjustment, GDP-share normalization, tax-revenue mapping, or budget-versus-actual comparison is claimed.

## Extension: GDP PPP-adjusted per-capita measurement (December 17)
Two additional local compact OECD extracts: Historical population (OECD.ELS.SAE:DSD_POPULATION@DF_POP_HIST(1.0), AGE=_T, SEX=_T, TIME_HORIZ=H, MEASURE=POP, unit PS, multiplier 0; 3,080 rows) and annual GDP PPP (OECD.SDD.NAD:DSD_NAMAIN10@DF_TABLE4(2.0), TRANSACTION=PPP_B1GQ, UNIT_MEASURE=XDC_USD, FREQ=A, multiplier 0; 1,905 rows). Both were provided by Olive. GDP growth and average exchange rate rows are not used. The CSVs preserve source status.
PPPIndex maps (country, year) to population and (country, year, currency) to GDP PPP. Per-capita spending = COFOG amount × 1,000,000 / PPP / population, in current international dollars per resident. A missing or nonpositive input, absent observation, currency mismatch or regional aggregate yields None. Reported zero and negative expenditures are retained. This conservative policy leaves some Eurostat-only countries unavailable rather than mixing currencies. Construction is expected O(p+q), storage O(p+q) and conversion is average O(1), where p and q count population and PPP observations. Ranking uses descending converted amounts with country code tie breaks. All five dashboard views use the selected measurement; the CLI retains original share queries. Falsification: a mismatch with the stated formula, a missing conversion presented as zero, or an unmatched currency accepted invalidates the extension. GDP PPP approximates general purchasing power, not sector-specific costs; current international dollars across years are not real spending growth.

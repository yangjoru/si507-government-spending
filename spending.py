"""COFOG spending index, hierarchy, and analytical queries."""
import csv
import math
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FUNCTIONS = {f"GF{i:02d}": name for i, name in enumerate([
    "General public services", "Defence", "Public order and safety",
    "Economic affairs", "Environmental protection",
    "Housing and community amenities", "Health",
    "Recreation, culture and religion", "Education", "Social protection"], 1)}
TOTAL = "TOTAL"
AGGREGATES = {"EU27_2020", "EA19", "EA20", "EA21"}
EU_CODES = dict(zip(
    "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK".split(),
    "AUT BEL BGR CHE CYP CZE DEU DNK EST GRC ESP FIN FRA HRV HUN IRL ISL ITA LTU LUX LVA MLT NLD NOR POL PRT ROU SWE SVN SVK".split()))


@dataclass(frozen=True)
class Observation:
    """One reported amount in millions of the stated currency; status is source-specific."""
    amount: float
    currency: str
    source: str
    status: str = ""


class CategoryTree:
    """Each valid Level 2 code has exactly one Level 1 parent (its first four characters)."""
    def __init__(self, labels):
        self.labels = {TOTAL: "Total expenditure", **labels, **FUNCTIONS}
        self.children = {TOTAL: list(FUNCTIONS)}
        for code in FUNCTIONS:
            self.children[code] = sorted(k for k in labels if len(k) == 6 and k.startswith(code))

    def descendants(self, code):
        """Depth-first traversal, excluding the starting node."""
        result = []
        for child in self.children.get(code, []):
            result.append(child)
            result.extend(self.descendants(child))
        return result


class SpendingDatabase:
    """Index: country -> year -> category -> Observation.

    All observations within one country-year come from one source/currency.
    Missing observations are absent, never manufactured as zero.
    """
    def __init__(self, index, names, labels, audit=None):
        self.index = index
        self.names = names
        self.tree = CategoryTree(labels)
        self.audit = audit or {}

    @classmethod
    def load(cls, data_dir=ROOT / "data"):
        """Read both compact extracts, select one complete source per country-year."""
        candidates = {"OECD": {}, "Eurostat": {}}
        names, labels = {}, {}
        audit = {"rows": {}, "missing": {}, "selected": {}, "overlap_groups": 0,
                 "excluded_incomplete_groups": 0}
        configs = [
            ("OECD", "oecd_cofog_compact.csv", "REF_AREA", "Reference area",
             "EXPENDITURE", "Expenditure", "OBS_STATUS"),
            ("Eurostat", "eurostat_cofog_compact.csv", "geo", "Geopolitical entity (reporting)",
             "cofog99", "Classification of the functions of government (COFOG 1999)", "OBS_FLAG"),
        ]
        for source, filename, geo, name, category, label, status in configs:
            audit["rows"][source] = audit["missing"][source] = 0
            with (Path(data_dir) / filename).open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    audit["rows"][source] += 1
                    if source == "OECD":
                        if (row["SECTOR"], row["TRANSACTION"], row["UNIT_MULT"]) != ("S13", "OTE", "6"):
                            raise ValueError("Unexpected OECD scope, transaction or unit")
                        country, currency = row[geo], row["CURRENCY"]
                    else:
                        if (row["sector"], row["na_item"], row["unit"]) != ("S13", "TE", "MIO_EUR"):
                            raise ValueError("Unexpected Eurostat scope, transaction or unit")
                        country, currency = EU_CODES.get(row[geo], row[geo]), "EUR"
                    names.setdefault(country, row[name])
                    year = int(row["TIME_PERIOD"])
                    code = TOTAL if row[category] in ("_T", "TOTAL") else row[category]
                    if code not in (TOTAL, *FUNCTIONS) and not (
                        len(code) == 6 and code[:4] in FUNCTIONS and code[4:].isdigit()
                    ):
                        raise ValueError(f"Unknown category: {code}")
                    labels.setdefault(code, row[label])
                    raw = row["OBS_VALUE"].strip()
                    if not raw or raw == ":" or (source == "Eurostat" and row[status] == "m"):
                        audit["missing"][source] += 1
                        continue
                    amount = float(raw)
                    if not math.isfinite(amount):
                        raise ValueError("Non-finite observation")
                    records = candidates[source].setdefault((country, year), {})
                    if code in records:
                        raise ValueError(f"Duplicate {source} {country} {year} {code}")
                    records[code] = Observation(amount, currency, source, row[status])
        index = {}
        required = {TOTAL, *FUNCTIONS}
        for country, year in sorted(candidates["OECD"].keys() | candidates["Eurostat"].keys()):
            groups = [candidates[s].get((country, year), {}) for s in ("OECD", "Eurostat")]
            audit["overlap_groups"] += bool(groups[0] and groups[1])
            # Prefer OECD, but use Eurostat if OECD has no complete top-level data.
            selected = next((g for g in groups if required <= g.keys() and g[TOTAL].amount > 0), None)
            if selected is None:
                audit["excluded_incomplete_groups"] += 1
                continue
            if len({(o.source, o.currency) for o in selected.values()}) != 1:
                raise ValueError("Inconsistent source/currency within country-year")
            index.setdefault(country, {})[year] = selected
            key = selected[TOTAL].source
            audit["selected"][key] = audit["selected"].get(key, 0) + 1
        return cls(index, names, labels, audit)

    def countries(self, include_aggregates=False):
        return sorted((c for c in self.index if include_aggregates or c not in AGGREGATES),
                      key=lambda c: self.names[c])

    def years(self, country):
        return sorted(self.index.get(country, {}))

    def get(self, country, year, code):
        """Expected O(1) indexed lookup; absent observation returns None."""
        return self.index.get(country, {}).get(year, {}).get(code)

    def share(self, country, year, code, denominator=TOTAL):
        obs, total = self.get(country, year, code), self.get(country, year, denominator)
        if obs is None or total is None or total.amount <= 0:
            return None
        return 100 * obs.amount / total.amount

    def breakdown(self, country, year):
        """Exactly the ten top-level functions, never counting subcategories twice."""
        return [(code, self.share(country, year, code)) for code in FUNCTIONS]

    def comparison(self, countries, year, code):
        return [(c, self.share(c, year, code)) for c in countries]

    def trends(self, country, code, start=None, end=None):
        # Include gaps as None so missing years are not silently joined.
        years = self.years(country)
        if not years:
            return []
        start = years[0] if start is None else start
        end = years[-1] if end is None else end
        return [(y, self.share(country, y, code)) for y in range(start, end + 1)]

    def ranking(self, year, code, countries=None):
        """Descending share; ties by country code; missing data and aggregates omitted by default."""
        countries = self.countries() if countries is None else countries
        available = [(c, v) for c, v in self.comparison(countries, year, code) if v is not None]
        return sorted(available, key=lambda item: (-item[1], item[0]))

    def subcategories(self, country, year, parent):
        """Traverse the COFOG subtree; return only observed descendants and their parent shares."""
        if parent not in FUNCTIONS:
            raise ValueError("Choose a Level 1 function")
        return [(code, self.get(country, year, code), self.share(country, year, code, parent))
                for code in self.tree.descendants(parent) if self.get(country, year, code) is not None]

    def source(self, country, year):
        observation = self.get(country, year, TOTAL)
        return observation.source if observation else None

    def observations(self):
        """Flat baseline for the benchmark."""
        return [(c, y, k, o) for c, years in self.index.items()
                for y, records in years.items() for k, o in records.items()]

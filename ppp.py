"""GDP-PPP per-capita conversion, using matching country, year and currency."""
import csv
import math
from pathlib import Path
from spending import ROOT, AGGREGATES


class PPPIndex:
    """Hash indexes for population and GDP PPP (currency units per international dollar)."""
    def __init__(self, population, factors):
        self.population = population
        self.factors = factors

    @classmethod
    def load(cls, data_dir=ROOT / "data"):
        def read(filename, key):
            result = {}
            with (Path(data_dir) / filename).open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    if not row["OBS_VALUE"].strip():
                        continue
                    value = float(row["OBS_VALUE"])
                    if not math.isfinite(value) or value <= 0:
                        continue
                    k = key(row)
                    if k in result:
                        raise ValueError(f"Duplicate conversion key: {k}")
                    result[k] = value
            return result
        pop = read("oecd_population_compact.csv", lambda r: (r["REF_AREA"], int(r["TIME_PERIOD"])))
        ppp = read("oecd_ppp_compact.csv", lambda r: (r["REF_AREA"], int(r["TIME_PERIOD"]), r["CURRENCY"]))
        return cls(pop, ppp)

    def per_capita(self, db, country, year, code):
        """Current international dollars/person, or None when a required input is missing."""
        if country in AGGREGATES:
            return None
        obs = db.get(country, year, code)
        if obs is None:
            return None
        pop = self.population.get((country, year))
        factor = self.factors.get((country, year, obs.currency))
        if not pop or not factor or pop <= 0 or factor <= 0:
            return None
        return obs.amount * 1_000_000 / factor / pop

    def ranking(self, db, year, code):
        values = [(c, self.per_capita(db, c, year, code)) for c in db.countries()]
        return sorted(((c, v) for c, v in values if v is not None), key=lambda x: (-x[1], x[0]))

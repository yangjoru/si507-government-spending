"""Reproduce the overlap audit without comparing currencies directly."""
import csv
from collections import defaultdict
from statistics import median
from spending import ROOT, EU_CODES, TOTAL, FUNCTIONS

def load_shares(filename, geo, category):
    groups = defaultdict(dict)
    with (ROOT / "data" / filename).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            code = TOTAL if row[category] in ("TOTAL", "_T") else row[category]
            if code not in (TOTAL, *FUNCTIONS) or not row["OBS_VALUE"].strip():
                continue
            country = EU_CODES.get(row[geo], row[geo])
            groups[(country, int(row["TIME_PERIOD"]))][code] = float(row["OBS_VALUE"])
    return groups

def main():
    a = load_shares("oecd_cofog_compact.csv","REF_AREA","EXPENDITURE")
    b = load_shares("eurostat_cofog_compact.csv","geo","cofog99")
    differences=[]
    overlap=a.keys() & b.keys()
    for key in overlap:
        if a[key].get(TOTAL,0)<=0 or b[key].get(TOTAL,0)<=0:
            continue
        for code in FUNCTIONS:
            if code in a[key] and code in b[key]:
                gap=abs(100*a[key][code]/a[key][TOTAL]-100*b[key][code]/b[key][TOTAL])
                differences.append((gap,key,code))
    worst=max(differences)
    print(f"Overlapping country-years: {len(overlap):,}")
    print(f"Matched Level 1 shares: {len(differences):,}")
    print(f"Median absolute gap: {median(x[0] for x in differences):.8f} percentage points")
    print(f"Maximum absolute gap: {worst[0]:.8f} percentage points ({worst[1]}, {worst[2]})")
    print(f"Gaps greater than 0.1 percentage point: {sum(x[0]>0.1 for x in differences)}")

if __name__=="__main__":
    main()

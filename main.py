"""Standard-library CLI: works without third-party UI dependencies."""
import argparse
from spending import SpendingDatabase, FUNCTIONS, TOTAL

def pct(value):
    return "Unavailable" if value is None else f"{value:.2f}%"

def main():
    parser = argparse.ArgumentParser(description="Explore general government spending (COFOG).")
    parser.add_argument("mode", choices=["summary", "breakdown", "compare", "trends", "ranking", "subcategories"])
    parser.add_argument("--country", default="DEU")
    parser.add_argument("--countries", nargs="+", default=["DEU", "USA", "JPN"])
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--category", choices=list(FUNCTIONS), default="GF07")
    parser.add_argument("--start", type=int, default=2000)
    parser.add_argument("--end", type=int, default=2024)
    args = parser.parse_args()
    db = SpendingDatabase.load()
    if args.mode == "summary":
        print(f"Loaded {sum(db.audit['rows'].values()):,} source rows")
        print(f"{len(db.countries())} countries; {len(db.index)-len(db.countries())} regional aggregates")
        print(f"{len(db.observations()):,} selected observations; {db.audit}")
    elif args.mode == "breakdown":
        print(f"{db.names.get(args.country,args.country)} · {args.year} · {db.source(args.country,args.year)}")
        for k, v in db.breakdown(args.country,args.year):
            print(f"{FUNCTIONS[k]:40} {pct(v)}")
    elif args.mode == "compare":
        for c, v in db.comparison(args.countries,args.year,args.category):
            print(f"{db.names.get(c,c):25} {pct(v)}")
    elif args.mode == "trends":
        for y, v in db.trends(args.country,args.category,args.start,args.end):
            print(f"{y}: {pct(v)}")
    elif args.mode == "ranking":
        for i,(c,v) in enumerate(db.ranking(args.year,args.category),1):
            print(f"{i:2}. {db.names[c]:25} {pct(v)}")
    elif args.mode == "subcategories":
        rows = db.subcategories(args.country,args.year,args.category)
        if not rows:
            print("Level 2 data unavailable for this selection.")
        for k,o,v in rows:
            print(f"{k} {db.tree.labels[k]}: {o.amount:,.2f} million {o.currency}; {pct(v)} of parent")
if __name__ == "__main__":
    main()

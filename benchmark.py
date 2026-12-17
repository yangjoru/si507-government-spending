"""Compare identical repeated queries using a flat list versus the indexed database."""
import random
import time
from statistics import median
from spending import SpendingDatabase

def run():
    db=SpendingDatabase.load()
    flat=db.observations()
    rng=random.Random(507)
    for size in (1000, 10000, len(flat)):
        subset=flat[:size]
        local={}
        for c,y,k,o in subset:
            local.setdefault(c,{}).setdefault(y,{})[k]=o
        sample=[row[:3] for row in rng.sample(subset,min(300,size))]
        def slow():
            return [next((o for a,b,f,o in subset if (a,b,f)==q),None) for q in sample]
        def fast():
            return [local.get(c,{}).get(y,{}).get(k) for c,y,k in sample]
        assert slow()==fast()
        def timed(fn):
            ts=[]
            for _ in range(5):
                start=time.perf_counter();fn();ts.append(time.perf_counter()-start)
            return median(ts)*1000
        a,b=timed(slow),timed(fast)
        print(f"{size:>6,} observations | {len(sample)} lookups | flat {a:.3f} ms | index {b:.3f} ms | {a/b:.1f}x")
if __name__=="__main__":
    run()

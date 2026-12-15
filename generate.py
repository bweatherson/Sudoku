"""Generate pools of candidate puzzles, in parallel.

usage: python generate.py OUTFILE MAXLEVEL MIN_CLUES COUNT SEEDBASE
"""
import json, sys
from collections import Counter
from multiprocessing import Pool
import samurai as S

def job(args):
    seed, maxlevel, min_clues = args
    p = S.make_puzzle(seed, maxlevel, min_clues)
    p["target"] = maxlevel
    return p

if __name__ == "__main__":
    out, maxlevel, min_clues, n, base = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    tasks = [(base + k, maxlevel, min_clues) for k in range(n)]
    with Pool(15) as pool:
        res = pool.map(job, tasks, chunksize=4)
    json.dump(res, open(out, "w"))
    print(out, Counter(r["level"] for r in res))

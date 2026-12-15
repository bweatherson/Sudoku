"""Pick puzzles for the book, re-verify each one, and write puzzles.json."""
import json, glob
import samurai as S

PER_TIER = 50
TIERS = [  # name, description, predicate on pool entries
    ("Gentle", "Plenty of givens; every step is a simple single.",
     lambda p: p["level"] == 1 and p["clues"] >= 135),
    ("Easy", "Fewer givens, but still solvable by singles alone.",
     lambda p: p["level"] == 1 and p["clues"] < 120),
    ("Medium", "Needs locked candidates (pointing / claiming).",
     lambda p: p["level"] == 2),
    ("Hard", "Needs naked or hidden pairs and triples.",
     lambda p: p["level"] == 3),
    ("Expert", "Needs X-wings, swordfish, XY-wings or quads.",
     lambda p: p["level"] == 4),
]
W = {1: 1, 2: 3, 3: 8, 4: 20}

def score(p):
    return sum(W[int(k)] * v for k, v in p["uses"].items())

def verify(p):
    g, s = p["puzzle"], p["solution"]
    assert len(g) == S.N and len(s) == S.N
    for u in S.UNITS:
        assert sorted(s[i] for i in u) == list(range(1, 10)), "bad solution"
    assert all(x == 0 or x == s[i] for i, x in enumerate(g)), "givens disagree"
    out = []
    n = S.count_solutions(g, limit=2, out=out)
    assert n == 1, f"{n} solutions"
    assert out[0] == s, "unique solution differs"
    L = S.Logic(g)
    assert L.solve() == p["level"]
    assert L.v == s, "logic solver reached a different grid"

pool, seen = [], set()
for f in sorted(glob.glob("pools/*.json")):
    for p in json.load(open(f)):
        if p["seed"] not in seen:
            seen.add(p["seed"]); pool.append(p)

book, num = [], 1
for name, desc, pred in TIERS:
    cand = sorted((p for p in pool if pred(p)), key=score)
    assert len(cand) >= PER_TIER, (name, len(cand))
    # spread picks evenly across the tier's difficulty range
    picks = [cand[round(k * (len(cand) - 1) / (PER_TIER - 1))] for k in range(PER_TIER)]
    for p in picks:
        verify(p)
        book.append({"number": num, "tier": name, "tier_desc": desc,
                     "clues": p["clues"], "score": score(p), "seed": p["seed"],
                     "puzzle": p["puzzle"], "solution": p["solution"]})
        num += 1
    print(f"{name:7s} pool={len(cand):4d} clues={[p['clues'] for p in picks]} scores={[score(p) for p in picks]}")

json.dump({"rc": S.RC, "puzzles": book}, open("puzzles.json", "w"))
print("verified and wrote", len(book), "puzzles")

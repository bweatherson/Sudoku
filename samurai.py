"""Samurai Sudoku engine: geometry, brute-force solution counter, human-style
logic grader, and puzzle generator.

The board is a 21x21 square on which five 9x9 grids sit: four in the corners
and one in the centre, the centre grid sharing one 3x3 box with each corner
grid. Cells are indexed 0..368 in reading order over the used squares only.
"""
import random
from itertools import combinations

SIZE = 21
ORIGINS = [(0, 0), (0, 12), (6, 6), (12, 0), (12, 12)]  # TL, TR, centre, BL, BR
ALL = 0x1FF


def _build():
    used = set()
    for R, C in ORIGINS:
        for i in range(9):
            for j in range(9):
                used.add((R + i, C + j))
    rc = sorted(used)
    idx = {p: k for k, p in enumerate(rc)}
    units, seen = [], set()
    rows_by_grid, cols_by_grid = [], []
    for R, C in ORIGINS:
        g_rows, g_cols = [], []
        for i in range(9):
            g_rows.append(tuple(idx[(R + i, C + j)] for j in range(9)))
            g_cols.append(tuple(idx[(R + j, C + i)] for j in range(9)))
        boxes = []
        for br in range(3):
            for bc in range(3):
                boxes.append(tuple(sorted(idx[(R + br * 3 + a, C + bc * 3 + b)]
                                          for a in range(3) for b in range(3))))
        rows_by_grid.append(g_rows)
        cols_by_grid.append(g_cols)
        for u in g_rows + g_cols + boxes:
            if u not in seen:
                seen.add(u)
                units.append(u)
    n = len(rc)
    cell_units = [[] for _ in range(n)]
    for ui, u in enumerate(units):
        for c in u:
            cell_units[c].append(ui)
    peers = []
    for c in range(n):
        s = set()
        for ui in cell_units[c]:
            s.update(units[ui])
        s.discard(c)
        peers.append(tuple(sorted(s)))
    # unit pairs whose intersection has >= 2 cells (locked candidates)
    usets = [set(u) for u in units]
    inter = []
    for a in range(len(units)):
        for b in range(len(units)):
            if a == b:
                continue
            I = usets[a] & usets[b]
            if len(I) >= 2:
                inter.append((a, frozenset(I), tuple(sorted(usets[b] - I))))
    sym = [idx[(SIZE - 1 - r, SIZE - 1 - c)] for r, c in rc]
    return rc, idx, units, cell_units, peers, inter, rows_by_grid, cols_by_grid, sym


RC, IDX, UNITS, CELL_UNITS, PEERS, INTER, GRID_ROWS, GRID_COLS, SYM = _build()
N = len(RC)  # 369
PEERSETS = [set(p) for p in PEERS]
BIT = [1 << d for d in range(9)]
POP = [bin(m).count("1") for m in range(512)]
DIGITS_OF = [[d for d in range(9) if m >> d & 1] for m in range(512)]


# ---------------------------------------------------------------- brute force

def _propagate(cands):
    """Naked + hidden singles to fixpoint on a candidate list (in place).
    Returns False on contradiction."""
    changed = True
    while changed:
        changed = False
        for c in range(N):
            m = cands[c]
            if m == 0:
                return False
            if POP[m] == 1:
                for p in PEERS[c]:
                    if cands[p] & m:
                        cands[p] &= ~m
                        if cands[p] == 0:
                            return False
                        changed = True
        for u in UNITS:
            for d in range(9):
                b = BIT[d]
                where = [c for c in u if cands[c] & b]
                if not where:
                    return False
                if len(where) == 1 and cands[where[0]] != b:
                    cands[where[0]] = b
                    changed = True
    return True


def count_solutions(grid, limit=2, rng=None, out=None):
    """grid: list of N ints (0 = empty, 1..9). Counts solutions up to limit.
    If out is a list, the first solution found is appended to it."""
    cands = [ALL] * N
    for c, v in enumerate(grid):
        if v:
            cands[c] = BIT[v - 1]
    # quick validity check of givens
    for c, v in enumerate(grid):
        if v:
            for p in PEERS[c]:
                if grid[p] == v:
                    return 0
    found = [0]

    def rec(cands):
        if not _propagate(cands):
            return
        best, bc = 10, -1
        for c in range(N):
            k = POP[cands[c]]
            if 1 < k < best:
                best, bc = k, c
                if k == 2:
                    break
        if bc < 0:
            found[0] += 1
            if out is not None and not out:
                out.append([DIGITS_OF[m][0] + 1 for m in cands])
            return
        ds = DIGITS_OF[cands[bc]][:]
        if rng:
            rng.shuffle(ds)
        for d in ds:
            nc = cands[:]
            nc[bc] = BIT[d]
            rec(nc)
            if found[0] >= limit:
                return

    rec(cands)
    return found[0]


def random_solution(rng):
    while True:
        out = []
        # seed the centre grid's first row randomly to diversify
        g = [0] * N
        perm = list(range(1, 10))
        rng.shuffle(perm)
        for j, v in enumerate(perm):
            g[GRID_ROWS[2][0][j]] = v
        try:
            count_solutions(g, limit=1, rng=rng, out=out)
        except RecursionError:
            continue
        if out:
            return out[0]


# --------------------------------------------------------------- logic grader

LEVEL_NAMES = {1: "singles", 2: "locked candidates", 3: "pairs/triples",
               4: "advanced (X-wing, swordfish, XY-wing, quads)"}


class Logic:
    def __init__(self, grid):
        self.v = list(grid)
        self.c = [0 if x else ALL for x in grid]
        for i, x in enumerate(grid):
            if x:
                for p in PEERS[i]:
                    self.c[p] &= ~BIT[x - 1]
        self.uses = {}

    def place(self, i, d):
        self.v[i] = d + 1
        self.c[i] = 0
        b = ~BIT[d]
        for p in PEERS[i]:
            self.c[p] &= b

    def remove(self, cells, mask):
        hit = False
        for i in cells:
            if self.c[i] & mask:
                self.c[i] &= ~mask
                hit = True
        return hit

    # level 1 -------------------------------------------------------------
    def singles(self):
        v, c = self.v, self.c
        progress = False
        for u in UNITS:
            for d in range(9):
                b = BIT[d]
                where = None
                cnt = 0
                for i in u:
                    if c[i] & b:
                        cnt += 1
                        where = i
                        if cnt > 1:
                            break
                if cnt == 1:
                    self.place(where, d)
                    progress = True
        for i in range(N):
            if not v[i] and POP[c[i]] == 1:
                self.place(i, DIGITS_OF[c[i]][0])
                progress = True
        return progress

    # level 2 -------------------------------------------------------------
    def locked(self):
        c = self.c
        for a, I, rest in INTER:
            u = UNITS[a]
            for d in range(9):
                b = BIT[d]
                inI = False
                outside = False
                for i in u:
                    if c[i] & b:
                        if i in I:
                            inI = True
                        else:
                            outside = True
                            break
                if inI and not outside and self.remove(rest, b):
                    return True
        return False

    # level 3/4 -----------------------------------------------------------
    def subsets(self, k):
        c = self.c
        for u in UNITS:
            empt = [i for i in u if c[i]]
            if len(empt) <= k:
                continue
            # naked
            pool = [i for i in empt if POP[c[i]] <= k]
            for combo in combinations(pool, k):
                m = 0
                for i in combo:
                    m |= c[i]
                if POP[m] == k:
                    others = [i for i in empt if i not in combo]
                    if self.remove(others, m):
                        return True
            # hidden
            pos = {}
            for d in range(9):
                w = [i for i in empt if c[i] & BIT[d]]
                if 2 <= len(w) <= k:
                    pos[d] = w
            for ds in combinations(pos, k):
                cells = set()
                for d in ds:
                    cells.update(pos[d])
                if len(cells) == k:
                    keep = 0
                    for d in ds:
                        keep |= BIT[d]
                    hit = False
                    for i in cells:
                        if c[i] & ~keep:
                            c[i] &= keep
                            hit = True
                    if hit:
                        return True
        return False

    def fish(self, k):
        c = self.c
        for g in range(5):
            for base, cover in ((GRID_ROWS[g], GRID_COLS[g]), (GRID_COLS[g], GRID_ROWS[g])):
                for d in range(9):
                    b = BIT[d]
                    lines = []
                    for li, line in enumerate(base):
                        pos = frozenset(j for j, i in enumerate(line) if c[i] & b)
                        if 2 <= len(pos) <= k:
                            lines.append((li, pos))
                    for combo in combinations(lines, k):
                        cols = frozenset().union(*(p for _, p in combo))
                        if len(cols) == k:
                            rows = {li for li, _ in combo}
                            targets = [cover[j][li] for j in cols for li in range(9) if li not in rows]
                            if self.remove(targets, b):
                                return True
        return False

    def xywing(self):
        c = self.c
        bivalue = [i for i in range(N) if POP[c[i]] == 2]
        bset = set(bivalue)
        for p in bivalue:
            pm = c[p]
            wings = [q for q in PEERS[p] if q in bset and POP[c[q] & pm] == 1]
            for q, r in combinations(wings, 2):
                mq, mr = c[q], c[r]
                if (mq & pm) == (mr & pm):
                    continue
                z = mq & mr & ~pm
                if POP[z] != 1 or (mq | mr | pm) != (pm | z):
                    continue
                common = PEERSETS[q] & PEERSETS[r]
                common.discard(p)
                if self.remove(common, z):
                    return True
        return False

    def solve(self, maxlevel=4):
        steps = [
            (1, self.singles),
            (2, self.locked),
            (3, lambda: self.subsets(2)),
            (3, lambda: self.subsets(3)),
            (4, lambda: self.fish(2)),
            (4, self.xywing),
            (4, lambda: self.fish(3)),
            (4, lambda: self.subsets(4)),
        ]
        hardest = 1
        while True:
            if all(self.v):
                return hardest
            for lvl, fn in steps:
                if lvl > maxlevel:
                    return 0
                if fn():
                    if lvl > hardest:
                        hardest = lvl
                    self.uses[lvl] = self.uses.get(lvl, 0) + 1
                    break
            else:
                return 0


def grade(grid, maxlevel=4):
    """Returns (level, uses) where level 0 means not solvable by these
    techniques (needs guessing)."""
    L = Logic(grid)
    lvl = L.solve(maxlevel)
    return lvl, L.uses


# ------------------------------------------------------------------ generator

def make_puzzle(seed, maxlevel, min_clues=0):
    """Dig holes in symmetric pairs as long as the puzzle stays solvable using
    techniques up to maxlevel (which implies a unique solution)."""
    rng = random.Random(seed)
    sol = random_solution(rng)
    grid = sol[:]
    order = [i for i in range(N) if i <= SYM[i]]
    rng.shuffle(order)
    clues = N
    for i in order:
        j = SYM[i]
        drop = 1 if i == j else 2
        if clues - drop < min_clues:
            continue
        a, b = grid[i], grid[j]
        grid[i] = grid[j] = 0
        if grade(grid, maxlevel)[0]:
            clues -= drop
        else:
            grid[i], grid[j] = a, b
    lvl, uses = grade(grid, 4)
    return {"seed": seed, "puzzle": grid, "solution": sol, "level": lvl,
            "uses": uses, "clues": sum(1 for x in grid if x)}

"""Tiny checkers engine."""
import json, os
from urllib import request as R
ENV = os.environ["MAKEFUN_ENV_URL"]
NODES = 12000
def fr(i):
    return (i % 4) * 2 + (i // 4) % 2, i // 4
def idx(f, r):
    return r * 4 + (f - r % 2) // 2 if 0 <= f < 8 and 0 <= r < 8 and (f + r) % 2 == 0 else None
NB = [[idx(f - 1, r + 1), idx(f + 1, r + 1), idx(f - 1, r - 1), idx(f + 1, r - 1)]
      for i in range(32) for f, r in [fr(i)]]
OWN = {"b": "bB", "w": "wW"}
FWD = {"b": (0, 1), "w": (2, 3)}
OPP = {"b": "w", "w": "b"}
def jumps(bd, i, piece, side):
    out = []
    for d in (range(4) if piece.isupper() else FWD[side]):
        mid = NB[i][d]
        if mid is None or bd[mid] not in OWN[OPP[side]]:
            continue
        land = NB[mid][d]
        if land is None or bd[land] != ".":
            continue
        taken = bd[mid]
        bd[i], bd[mid], bd[land] = ".", ".", piece
        crowned = not piece.isupper() and fr(land)[1] in (0, 7)
        tails = [] if crowned else jumps(bd, land, piece, side)
        out += [[i] + t for t in tails] if tails else [[i, land]]
        bd[i], bd[mid], bd[land] = piece, taken, "."
    return out
def moves(bd, side):
    caps, steps = [], []
    for i, p in enumerate(bd):
        if p in OWN[side]:
            caps += jumps(bd, i, p, side)
            for d in (range(4) if p.isupper() else FWD[side]):
                j = NB[i][d]
                if j is not None and bd[j] == ".":
                    steps.append([i, j])
    return (caps, True) if caps else (steps, False)
def apply(bd, mv):
    bd = bd[:]
    piece = bd[mv[0]]
    bd[mv[0]] = "."
    for a, b in zip(mv, mv[1:]):
        fa, ra = fr(a)
        fb, rb = fr(b)
        if abs(fa - fb) == 2:
            bd[idx((fa + fb) // 2, (ra + rb) // 2)] = "."
    if piece.islower() and fr(mv[-1])[1] in (0, 7):
        piece = piece.upper()
    bd[mv[-1]] = piece
    return bd
MAN = [int(c, 36) for c in "0000233246647997bddbgiigmoomuuuu"]
KING = [int(c, 36) for c in "0220266266a606a606a626a626620220"]
def evaluate(bd, side):
    s = total = 0
    for i, p in enumerate(bd):
        if p != ".":
            total += 1
            man = p.islower()
            v = (100 if man else 175) + (MAN if man else KING)[i if p in "bB" else 31 - i]
            s += v if p in "bB" else -v
    if total <= 14 and s:
        s += s * (14 - total) // 14
    return s if side == "b" else -s
TT = {}
nodes = 0
def search(bd, side, depth, alpha, beta):
    global nodes
    nodes += 1
    if nodes > NODES:
        return evaluate(bd, side)
    legal, caps = moves(bd, side)
    if not legal:
        return -100000 - depth
    if depth <= 0 and not caps:
        return evaluate(bd, side)
    key = "".join(bd) + side + str(depth)
    if key in TT:
        return TT[key]
    legal.sort(key=lambda mv: -len(mv))
    best = -1e9
    for mv in legal:
        v = -search(apply(bd, mv), OPP[side], depth - 1, -beta, -alpha)
        if v > best:
            best = v
        if best > alpha:
            alpha = best
        if alpha >= beta:
            break
    TT[key] = best
    return best
def choose(position):
    parts = position.split()
    bd, side = list(parts[0]), parts[1]
    legal, _ = moves(bd, side)
    if len(legal) == 1:
        return legal[0]
    global nodes
    best, depth = legal[0], 2
    while depth <= 24:
        nodes = 0
        v = -1e9
        for mv in legal:
            sc = -search(apply(bd, mv), OPP[side], depth - 1, -1e9, 1e9)
            if sc > v:
                v, cur = sc, mv
        if nodes > NODES:
            break
        best, depth = cur, depth + 2
    return best
SQ = ["abcdefgh"[fr(i)[0]] + str(fr(i)[1] + 1) for i in range(32)]
def post(path, body):
    req = R.Request(ENV + path, data=json.dumps(body).encode(),
                    headers={"content-type": "application/json"})
    return json.load(R.urlopen(req))
while True:
    g = post("/game", {})
    if g["status"] == "done":
        break
    while g["status"] == "your_move":
        g = post("/move", {"game": g["game"], "move": "".join(SQ[i] for i in choose(g["position"]))})

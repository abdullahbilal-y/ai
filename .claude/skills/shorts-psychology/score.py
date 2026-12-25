"""Rank ideas in formats.json (0-3 per test) and show how fragile the ranking is.
usage: python3 score.py [file.json]"""
import json, random, sys, pathlib
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("formats.json")))
W, G = d["weights"], d["ideas"]
top = 3 * sum(W.values())
def total(s, w): return sum(w[k] * s[k] for k in w)
rng, N = random.Random(1), 20000
wins = dict.fromkeys(G, 0)
for _ in range(N):  # weights move +/-50%, every score may be off by one
    w = {k: v * rng.uniform(.5, 1.5) for k, v in W.items()}
    t = {g: total({k: min(3, max(0, v + rng.choice((-1, 0, 0, 1)))) for k, v in s.items()}, w) for g, s in G.items()}
    wins[max(t, key=t.get)] += 1
for g in sorted(G, key=lambda g: -total(G[g], W)):
    print(f"{total(G[g], W):3d}/{top}  {100*total(G[g], W)/top:3.0f}%  first in {100*wins[g]/N:3.0f}% of stress tests  {g}")

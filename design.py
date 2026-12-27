"""Puts homes into groups and places one splitter for each group."""
import json
import math
from pathlib import Path

import networkx as nx
import numpy as np

RULES = json.loads((Path(__file__).resolve().parent / "rules.json").read_text(encoding="utf-8"))


def place_splitters(graph, dug, exchange, homes, most=RULES["homes_per_splitter"], extra=RULES["extra_splitters"]):
    """Walks along the trenches and cuts the row of homes into groups of up to `most`. It chooses the cuts that
    need the least fiber. `extra` splitters above the smallest possible number let groups stay close together.
    Homes are given back as positions in the `homes` list."""
    trench = graph.edge_subgraph([tuple(street) for street in dug])
    walk = list(nx.dfs_preorder_nodes(trench, exchange, sort_neighbors=sorted))
    position = {d: i for i, d in enumerate(walk)}
    order = sorted(range(len(homes)), key=lambda i: position[homes[i]])
    count = min(math.ceil(len(homes) / most) + extra, len(homes))

    def distances(start):
        reach = nx.single_source_dijkstra_path_length(trench, start, weight="metres")
        return np.array([reach[d] for d in walk])

    to_exchange = distances(exchange)
    to_home = np.array([distances(homes[i]) for i in order])
    running = np.vstack([np.zeros(len(walk)), np.cumsum(to_home, axis=0)])

    def fiber(a, b):
        """Least fiber for homes a to b, and the best place: one fiber to the splitter, then one to each home."""
        total = to_exchange + running[b] - running[a]
        return total.min(), int(total.argmin())

    # best[b] = least fiber to serve the first b homes with the splitters used so far.
    cost = {(a, b): fiber(a, b)[0] for b in range(1, len(order) + 1) for a in range(max(0, b - most), b)}
    best, cuts = {0: 0.0}, []
    for _ in range(count):
        new, cut = {}, {}
        for (a, b), metres in cost.items():
            if a in best and best[a] + metres < new.get(b, math.inf):
                new[b], cut[b] = best[a] + metres, a
        best = new
        cuts.append(cut)

    splitters, end = [], len(order)
    for cut in reversed(cuts):
        start = cut[end]
        metres, place = fiber(start, end)
        group = range(start, end)
        splitters.insert(0, {"place": walk[place], "homes": [order[i] for i in group], "fiber": float(metres),
                             "to_home": {order[i]: float(to_home[i][place]) for i in group},
                             "light_travels": {order[i]: float(to_exchange[place] + to_home[i][place]) for i in group}})
        end = start
    return splitters, float(sum(to_exchange[position[home]] for home in homes))

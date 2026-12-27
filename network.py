"""Turns the saved streets and homes into a graph: dots joined by lines, with lengths in metres."""
from pathlib import Path

import geopandas as gpd
import networkx as nx
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
EXCHANGE_AT = ("South Public Road", "East Emma Street")  # assumed: a main-street corner, not a real exchange


def dot(x, y):
    return round(x, 2), round(y, 2)


def load_network():
    """Returns the graph, the exchange, and one dot on the street for each home."""
    streets = gpd.read_file(HERE / "data" / "streets.gpkg")
    streets["name"] = streets["name"].fillna("unnamed")
    homes = gpd.read_file(HERE / "data" / "homes.gpkg")

    # Each home joins its nearest street at the closest point.
    stops = {i: [] for i in streets.index}
    home_dots, drops = [], []
    for home in homes.geometry:
        i = streets.distance(home).idxmin()
        line = streets.geometry[i]
        along = line.project(home)
        stops[i].append(along)
        point = line.interpolate(along)
        home_dots.append(dot(point.x, point.y))
        drops.append(home.distance(point))

    # Cut every street at its bends and at the homes, so each home sits on a dot.
    graph = nx.Graph()
    for i, street in streets.iterrows():
        line = street.geometry
        along = sorted({0.0, line.length, *stops[i], *(line.project(Point(c)) for c in line.coords[1:-1])})
        dots = [line.interpolate(a) for a in along]
        for a, b in zip(dots, dots[1:]):
            start, end = dot(a.x, a.y), dot(b.x, b.y)
            if start != end:
                graph.add_edge(start, end, metres=a.distance(b), street=street["name"])

    main, side = (streets[streets["name"] == name].geometry.union_all() for name in EXCHANGE_AT)
    corner = main.intersection(side).representative_point()
    exchange = min(graph, key=lambda d: Point(d).distance(corner))
    return graph, exchange, home_dots, homes, drops

"""Finds which streets to dig."""
import networkx as nx


def digging(graph, streets):
    """Total metres to dig. A shared street is counted once."""
    return sum(graph.edges[tuple(street)]["metres"] for street in streets)


def streets_on(path):
    """[A, B, C] becomes the streets A-B and B-C."""
    return {frozenset(pair) for pair in zip(path, path[1:])}


def simple_plan(graph, exchange, homes):
    """The shortest way to each home, one home at a time."""
    paths = nx.single_source_dijkstra_path(graph, exchange, weight="metres")
    dug = set()
    for home in homes:
        dug |= streets_on(paths[home])
    return dug


def connect_homes(graph, exchange, homes):
    """Keep joining the nearest home to what is already connected."""
    connected = {exchange}             # dots that already have cable
    waiting = set(homes) - connected   # homes still without cable
    dug = set()                        # streets we have dug

    while waiting:
        # Distance and path from the connected dots to every other dot.
        distance, path = nx.multi_source_dijkstra(graph, connected, weight="metres")

        # The waiting home that is nearest to what is already connected.
        nearest = min(waiting, key=distance.get)

        # Dig the streets on the way to it.
        dug |= streets_on(path[nearest])

        # Every dot on that path now has cable.
        connected |= set(path[nearest])

        waiting -= connected
    return dug

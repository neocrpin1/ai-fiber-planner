"""Closes a street, so the planner can't dig there."""
import networkx as nx


def avoid_street(graph, name):
    """A copy of the map without one street. The original map is not changed."""
    allowed = graph.copy()
    for a, b, info in graph.edges(data=True):
        names = info["street"].split(" / ")  # some streets have two names
        if name in names:
            allowed.remove_edge(a, b)
    return allowed


def homes_cut_off(graph, exchange, homes):
    """The homes that no open street joins to the exchange."""
    reached = nx.node_connected_component(graph, exchange)  # every dot we can still get to
    return [i for i, home in enumerate(homes) if home not in reached]

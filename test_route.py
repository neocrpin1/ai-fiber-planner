"""Checks the routes.  Run: python -m unittest -v"""
import itertools
import random
import unittest

import networkx as nx

from network import load_network
from route import connect_homes, digging, simple_plan

LESSON = [("E", "A", 50), ("E", "B", 60), ("A", "B", 20), ("B", "C", 40), ("E", "J", 40), ("J", "C", 50), ("J", "D", 60), ("C", "D", 30)]


def small_map(streets):
    graph = nx.Graph()
    graph.add_weighted_edges_from(streets, weight="metres")
    return graph


def reaches_all(graph, dug, exchange, homes):
    trench = nx.Graph([tuple(s) for s in dug])
    trench.add_node(exchange)
    return all(graph.has_edge(*s) for s in dug) and set(homes) <= nx.node_connected_component(trench, exchange)


def least_possible(graph, exchange, homes):
    """The true best answer, found by trying every group of streets."""
    streets = [frozenset(e) for e in graph.edges]
    return min(digging(graph, group) for n in range(1, len(streets) + 1)
               for group in itertools.combinations(streets, n) if reaches_all(graph, group, exchange, homes))


class RouteTest(unittest.TestCase):
    def test_1_lesson_map(self):
        graph = small_map(LESSON)
        self.assertEqual(digging(graph, simple_plan(graph, "E", "ABCD")), 260)
        self.assertEqual(digging(graph, connect_homes(graph, "E", "ABCD")), 140)

    def test_2_against_the_true_best(self):
        """On random small maps: every home is reached, and digging is never more than twice the best."""
        rng = random.Random(7)
        for _ in range(40):
            graph = nx.gnm_random_graph(7, 10, seed=rng.randrange(10**6))
            if not nx.is_connected(graph):
                continue
            for a, b in graph.edges:
                graph.edges[a, b]["metres"] = rng.randint(10, 100)
            homes = rng.sample(range(1, 7), 4)
            dug = connect_homes(graph, 0, homes)
            best = least_possible(graph, 0, homes)
            self.assertTrue(reaches_all(graph, dug, 0, homes))
            self.assertGreaterEqual(digging(graph, dug), best)
            self.assertLessEqual(digging(graph, dug), 2 * best)

    def test_3_real_town(self):
        graph, exchange, homes, *_ = load_network()
        self.assertEqual(len(homes), 409)
        simple, shared = simple_plan(graph, exchange, homes), connect_homes(graph, exchange, homes)
        self.assertTrue(reaches_all(graph, simple, exchange, homes))
        self.assertTrue(reaches_all(graph, shared, exchange, homes))
        self.assertLessEqual(digging(graph, shared), digging(graph, simple))


if __name__ == "__main__":
    unittest.main()

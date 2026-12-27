"""Checks the splitters.  Run: python -m unittest -v"""
import unittest

import networkx as nx

from design import place_splitters
from network import load_network
from route import connect_homes


class DesignTest(unittest.TestCase):
    def test_lesson_2_street(self):
        street = nx.Graph()
        street.add_weighted_edges_from([("E", "A", 100), ("A", "B", 10), ("B", "C", 10), ("C", "D", 10)], weight="metres")
        splitters, without = place_splitters(street, street.edges, "E", "ABCD", extra=0)
        self.assertEqual((len(splitters), splitters[0]["fiber"], without), (1, 150, 460))
        self.assertEqual(splitters[0]["place"], "B")

    def test_real_town(self):
        graph, exchange, homes, *_ = load_network()
        dug = connect_homes(graph, exchange, homes)
        fiber = []
        for extra in (0, 2):
            splitters, _ = place_splitters(graph, dug, exchange, homes, extra=extra)
            self.assertEqual(len(splitters), 13 + extra)
            self.assertLessEqual(max(len(s["homes"]) for s in splitters), 32)
            self.assertEqual(sorted(i for s in splitters for i in s["homes"]), list(range(409)))  # each home exactly once
            fiber.append(sum(s["fiber"] for s in splitters))
        self.assertLess(fiber[1], fiber[0])  # more splitters, less fiber


if __name__ == "__main__":
    unittest.main()

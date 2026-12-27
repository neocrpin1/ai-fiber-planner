"""Checks closing streets, and Claude's tools.  Run: python -m unittest test_agent -v"""
import asyncio
import json
import unittest

import networkx as nx
from mcp import Client

from avoid import avoid_street, homes_cut_off


async def use(*calls):
    """Uses the tools the way Claude does, on a fresh planner."""
    import server
    server.planner.plans.clear()
    async with Client(server.server) as claude:
        names = {t.name for t in (await claude.list_tools()).tools}
        return names, [json.loads((await claude.call_tool(name, given)).content[0].text) for name, given in calls]


class AgentTest(unittest.TestCase):
    def test_1_close_a_small_street(self):
        town = nx.Graph()
        for a, b, street in [("E", "A", "Main"), ("A", "B", "Hill / Park"), ("A", "C", "Lake")]:
            town.add_edge(a, b, street=street)
        allowed = avoid_street(town, "Hill")
        self.assertFalse(allowed.has_edge("A", "B"))
        self.assertTrue(allowed.has_edge("A", "C"))
        self.assertTrue(town.has_edge("A", "B"))  # the old map must stay the same
        self.assertEqual(homes_cut_off(allowed, "E", ["A", "B", "C"]), [1])

    def test_2_lesson_4_example(self):
        names, (first, second, change, why) = asyncio.run(use(
            ("make_plan", {}), ("avoid_street", {"street": "kimbark street"}),
            ("compare_plans", {"first": 1, "second": 2}), ("explain_problem", {"home": 0})))
        self.assertEqual(names, {"make_plan", "avoid_street", "set_rules", "compare_plans", "explain_problem"})
        self.assertEqual((first["homes_with_internet"], first["digging_along_streets_m"]), (409, 6198))
        self.assertEqual((second["homes_with_internet"], second["homes_cut_off"], second["digging_along_streets_m"]), (390, 19, 6224))
        self.assertIn("19 homes", second["warning"])
        self.assertEqual(change["change"]["digging_along_streets_m"], 26)
        self.assertIn("answer", why)

    def test_3_rules_and_unclear_requests(self):
        _, (rules, too_many, unclear, unknown, nothing) = asyncio.run(use(
            ("set_rules", {"homes_per_splitter": 16}), ("set_rules", {"homes_per_splitter": 64}),
            ("avoid_street", {"street": "Emma"}), ("avoid_street", {"street": "Baker Street"}), ("set_rules", {})))
        self.assertEqual((rules["plan"], rules["homes_with_internet"], rules["splitters"]), (2, 409, 28))
        self.assertIn("1 to 32", too_many["problem"])
        self.assertIn("more than one street", unclear["problem"])
        self.assertIn("No street called", unknown["problem"])
        self.assertIn("which rule", nothing["problem"])


if __name__ == "__main__":
    unittest.main()

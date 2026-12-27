"""Counts what must be bought and what it costs.  Run: python materials.py
The prices in prices.csv are made-up examples in US dollars. Change them to real quotes before trusting a cost.
"""
import csv
from pathlib import Path

from design import place_splitters
from network import load_network
from route import connect_homes, digging

HERE = Path(__file__).resolve().parent
SPARE = 0.10  # buy 10% more fiber than measured, for joints and mistakes


def with_spare(metres):
    """The metres of fiber to buy."""
    return metres + metres * SPARE


def material_list(quantities, prices):
    """One row for each item, and the total cost."""
    rows, total = [], 0
    for item, quantity in quantities.items():
        cost = quantity * prices[item]
        total += cost
        rows.append({"item": item, "quantity": quantity, "price": prices[item], "cost": cost})
    return rows, total


def count_items():
    graph, exchange, home_dots, homes, drops = load_network()
    dug = connect_homes(graph, exchange, home_dots)
    splitters, _ = place_splitters(graph, dug, exchange, home_dots)
    to_homes = sum(sum(s["to_home"].values()) for s in splitters)
    to_splitters = sum(s["fiber"] for s in splitters) - to_homes
    return {"Trench along streets": round(digging(graph, dug)),
            "Trench from street to home": round(sum(drops)),
            "Fiber from exchange to splitters": round(with_spare(to_splitters)),
            "Fiber from splitters to homes": round(with_spare(to_homes + sum(drops))),
            "Splitter 1:32": len(splitters),
            "Home box (ONT)": len(homes)}


def load_prices():
    with open(HERE / "prices.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    return {r["item"]: float(r["price"]) for r in rows}, {r["item"]: r["unit"] for r in rows}


if __name__ == "__main__":
    prices, units = load_prices()
    rows, total = material_list(count_items(), prices)
    (HERE / "output").mkdir(exist_ok=True)
    with open(HERE / "output" / "materials.csv", "w", encoding="utf-8", newline="") as file:
        out = csv.writer(file)
        out.writerow(["Item", "Quantity", "Unit", "Example price (USD)", "Example cost (USD)"])
        for r in rows:
            out.writerow([r["item"], r["quantity"], units[r["item"]], r["price"], round(r["cost"])])
            print(f"{r['item']:<34}{r['quantity']:>8,} {units[r['item']]:<5}${r['cost']:>10,.0f}")
        out.writerow(["Total", "", "", "", round(total)])
    print(f"{'Total, with example prices':<48}${total:>10,.0f}")

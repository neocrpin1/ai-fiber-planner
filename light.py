"""Checks that every home gets enough light.  Run: python light.py"""
from design import RULES, place_splitters
from network import load_network
from route import connect_homes


def signal_loss(km):
    """Light lost on the way to a home, in dB, with the safety margin."""
    splitter = RULES["splitter_db"]
    connectors = RULES["connectors"] * RULES["connector_db"]
    splices = RULES["splices"] * RULES["splice_db"]
    margin = RULES["margin_db"]

    # The glass itself takes a little light on every kilometre.
    fiber = km * RULES["fiber_db_per_km"]

    # Losses in dB can simply be added.
    return fiber + splitter + connectors + splices + margin


def will_work(km):
    """True if the home gets enough light."""
    limit = RULES["limit_db"]
    return signal_loss(km) <= limit


def check_all_homes():
    """Kilometres of fiber to each home: along the trenches, then from the street to the house."""
    graph, exchange, home_dots, _, drops = load_network()
    splitters, _ = place_splitters(graph, connect_homes(graph, exchange, home_dots), exchange, home_dots)
    return {i: (metres + drops[i]) / 1000 for s in splitters for i, metres in s["light_travels"].items()}


if __name__ == "__main__":
    homes = check_all_homes()
    good = sum(will_work(km) for km in homes.values())
    farthest = max(homes.values())
    print(f"{good} of {len(homes)} homes get enough light.")
    print(f"The farthest home is {farthest:.2f} km away and loses {signal_loss(farthest):.1f} dB. The limit is {RULES['limit_db']:.0f} dB.")

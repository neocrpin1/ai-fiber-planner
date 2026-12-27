"""Works out a plan for every street that can be closed, and saves them for the web demo.  Run: python make_demo.py"""
import json
from pathlib import Path

import geopandas as gpd
from shapely import line_merge
from shapely.geometry import MultiLineString

from export import lines_of
from plans import START, Planner

HERE = Path(__file__).resolve().parent


def main():
    planner = Planner()
    streets = gpd.read_file(HERE / "data" / "streets.gpkg")
    west, south, east, north = streets.total_bounds

    def spot(x, y):
        return [round(x - west), round(north - y)]  # whole metres from the top left corner

    def path(shape):
        return "".join("M" + "L".join("{} {}".format(*spot(*c)) for c in line.coords) for line in lines_of(shape))

    def small(plan):
        return {"trench": path(line_merge(MultiLineString([tuple(s) for s in plan["dug"]]))),
                "splitters": [spot(*s["place"]) for s in plan["splitters"]], "cutOff": plan["cut_off"],
                "online": plan["summary"]["homes_with_internet"], "digging": plan["summary"]["digging_along_streets_m"],
                "farthest": plan["summary"]["farthest_home_km"]}

    demo = {"width": round(east - west), "height": round(north - south), "exchange": spot(*planner.exchange),
            "homes": [spot(h.x, h.y) for h in planner.homes.geometry],
            "streets": [{"names": (n if isinstance(n, str) else "").split(" / "), "path": path(g)} for n, g in zip(streets["name"], streets.geometry)],
            "start": small(planner.make(START)), "closed": {}}
    for street in planner.streets:
        demo["closed"][street] = small(planner.make({**START, "avoid": [street]}))
    (HERE / "output").mkdir(exist_ok=True)
    out = HERE / "output" / "demo.json"
    out.write_text(json.dumps(demo, separators=(",", ":")), encoding="utf-8")
    print(f"{len(demo['closed'])} streets, {out.stat().st_size / 1000:.0f} KB")
    return demo


if __name__ == "__main__":
    demo = main()
    for name, plan in demo["closed"].items():
        print(f"{name:<24} online {plan['online']:>3}  digging {plan['digging']:>5}  farthest {plan['farthest']}")

"""Draws both plans on a map and saves results.json.  Run: python show_map.py   Then open map.html."""
import json
from pathlib import Path

import folium
import geopandas as gpd
from shapely.geometry import LineString, Point

from design import place_splitters
from network import load_network
from route import connect_homes, digging, simple_plan

HERE = Path(__file__).resolve().parent
EMPTY = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="  # no background pictures needed
LEAFLET = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min"  # the map code
JQUERY = "https://cdnjs.cloudflare.com/ajax/libs/jquery/3.7.1/jquery.min.js"  # needed for pop-ups


def main():
    graph, exchange, home_dots, homes, drops = load_network()
    plans = {"Simple plan: shortest way to each home": (simple_plan(graph, exchange, home_dots), "#b45309", False),
             "Shared plan: join the nearest home": (connect_homes(graph, exchange, home_dots), "#1d4ed8", True)}

    def on_map(shapes):
        return gpd.GeoSeries(shapes, crs=homes.crs).to_crs(4326)

    start = on_map([Point(exchange)]).iloc[0]
    page = folium.Map([start.y, start.x], zoom_start=16, tiles=None, control_scale=True)
    folium.TileLayer(EMPTY, attr="Map data © OpenStreetMap contributors", control=False).add_to(page)
    page.default_js, page.default_css = [("leaflet", LEAFLET + ".js"), ("jquery", JQUERY)], [("leaflet_css", LEAFLET + ".css")]
    streets = gpd.read_file(HERE / "data" / "streets.gpkg").to_crs(4326)[["name", "geometry"]].fillna("unnamed")
    folium.GeoJson(streets.to_json(), style_function=lambda _: {"color": "#c3cad3", "weight": 11}, control=False,
                   tooltip=folium.GeoJsonTooltip(["name"], labels=False)).add_to(page)
    for name, (dug, colour, show) in plans.items():
        layer = folium.FeatureGroup(f"{name} ({digging(graph, dug):,.0f} m)", show=show).add_to(page)
        folium.GeoJson(on_map([LineString(tuple(s)) for s in dug]).to_json(),
                       style_function=lambda _, c=colour: {"color": c, "weight": 5}).add_to(layer)
    layer = folium.FeatureGroup(f"Homes ({len(homes)})").add_to(page)
    for home in on_map(list(homes.geometry)):
        folium.CircleMarker([home.y, home.x], radius=3, color="#111827", weight=1, fill=True, fill_opacity=0.8).add_to(layer)
    folium.CircleMarker([start.y, start.x], radius=11, color="#ffffff", weight=3, fill=True, fill_color="#dc2626",
                        fill_opacity=1, tooltip="Exchange (assumed place)").add_to(page)
    dug = plans["Shared plan: join the nearest home"][0]
    splitters, without = place_splitters(graph, dug, exchange, home_dots)
    layer = folium.FeatureGroup(f"Splitters ({len(splitters)}), with a line to each home").add_to(page)
    for number, splitter in enumerate(splitters, 1):
        lines = on_map([LineString([splitter["place"], homes.geometry[i]]) for i in splitter["homes"]])
        folium.GeoJson(lines.to_json(), style_function=lambda _: {"color": "#0f766e", "weight": 1}).add_to(layer)
        spot = on_map([Point(splitter["place"])]).iloc[0]
        folium.CircleMarker([spot.y, spot.x], radius=13, color="#ffffff", weight=2, fill=True, fill_color="#0f766e", fill_opacity=1,
                            popup=f"Splitter {number}: {len(splitter['homes'])} homes",
                            tooltip=folium.Tooltip(str(number), permanent=True, direction="center", class_name="number")).add_to(layer)
    page.get_root().header.add_child(folium.Element(
        "<style>.number{background:none;border:0;box-shadow:none;color:#fff;font:700 13px system-ui}</style>"))

    folium.LayerControl(collapsed=False).add_to(page)
    west, south, east, north = on_map(list(homes.geometry)).total_bounds
    page.fit_bounds([[south, west], [north, east]])
    page.save(HERE / "map.html")

    simple, shared = (round(digging(graph, dug)) for dug, *_ in plans.values())
    results = {"homes": len(homes), "simple_plan_metres": simple, "shared_plan_metres": shared,
               "saved_percent": round(100 * (simple - shared) / simple, 1), "splitters": len(splitters),
               "fiber_without_splitters_metres": round(without), "fiber_with_splitters_metres": round(sum(s["fiber"] for s in splitters)),
               "longest_splitter_to_home_metres": round(max(max(s["to_home"].values()) for s in splitters)),
               "farthest_light_travels_metres": round(max(max(s["light_travels"].values()) for s in splitters))}
    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(results)


def save_plan_map(planner, plan):
    """A map of one plan, for the AI agent: red dots are homes without internet."""
    def on_map(shapes):
        return gpd.GeoSeries(shapes, crs=planner.homes.crs).to_crs(4326)

    page = folium.Map(tiles=None, control_scale=True)
    folium.TileLayer(EMPTY, attr="Map data © OpenStreetMap contributors", control=False).add_to(page)
    page.default_js, page.default_css = [("leaflet", LEAFLET + ".js")], [("leaflet_css", LEAFLET + ".css")]
    streets = gpd.read_file(HERE / "data" / "streets.gpkg").to_crs(4326)[["name", "geometry"]].fillna("unnamed")
    streets["closed"] = streets["name"].map(lambda n: bool(set(n.split(" / ")) & set(plan["settings"]["avoid"])))
    folium.GeoJson(streets.to_json(), tooltip=folium.GeoJsonTooltip(["name"], labels=False), style_function=lambda f: {
        "color": "#f5a3a3" if f["properties"]["closed"] else "#c3cad3", "weight": 11}).add_to(page)
    folium.GeoJson(on_map([LineString(tuple(s)) for s in plan["dug"]]).to_json(),
                   style_function=lambda _: {"color": "#1d4ed8", "weight": 5}).add_to(page)
    cut_off = set(plan["cut_off"])
    for i, home in enumerate(on_map(list(planner.homes.geometry))):
        folium.CircleMarker([home.y, home.x], radius=5 if i in cut_off else 3, color="#dc2626" if i in cut_off else "#111827",
                            weight=1, fill=True, fill_opacity=0.9, tooltip=f"Home {i}").add_to(page)
    for number, spot in enumerate(on_map([Point(s["place"]) for s in plan["splitters"]]), 1):
        folium.CircleMarker([spot.y, spot.x], radius=8, color="#ffffff", weight=2, fill=True, fill_color="#0f766e",
                            fill_opacity=1, tooltip=f"Splitter {number}").add_to(page)
    west, south, east, north = on_map(list(planner.homes.geometry)).total_bounds
    page.fit_bounds([[south, west], [north, east]])
    path = HERE / "output" / "plans" / f"plan-{plan['number']}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)
    return path


if __name__ == "__main__":
    main()

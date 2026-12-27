"""Saves the plan as an AutoCAD drawing (DXF), a PDF picture of it, and Shapefiles for QGIS.  Run: python export.py"""
from pathlib import Path

import ezdxf
import geopandas as gpd
from ezdxf.enums import TextEntityAlignment
from shapely import line_merge
from shapely.geometry import LineString, MultiLineString, Point

from design import place_splitters
from light import signal_loss, will_work
from network import load_network
from route import connect_homes, digging

HERE = Path(__file__).resolve().parent
LAYERS = {  # name: (AutoCAD colour number, line thickness in 1/100 mm, what it shows)
    "STREETS": (8, 13, "Street centre lines"),
    "TRENCH": (5, 50, "Trench to dig"),
    "DROPS": (151, 9, "Cable from the street to a home"),
    "HOMES": (30, 18, "Home"),
    "SPLITTERS": (94, 50, "Splitter (number, homes served)"),
    "EXCHANGE": (1, 35, "Exchange (assumed place)"),
    "NOTES": (7, 18, None),
}


def lines_of(shape):
    return list(shape.geoms) if isinstance(shape, MultiLineString) else [shape]


def square(page, x, y, half, layer):
    page.add_lwpolyline([(x - half, y - half), (x + half, y - half), (x + half, y + half), (x - half, y + half)],
                        close=True, dxfattribs={"layer": layer})


def draw():
    graph, exchange, home_dots, homes, drops = load_network()
    dug = connect_homes(graph, exchange, home_dots)
    splitters, _ = place_splitters(graph, dug, exchange, home_dots)
    streets = gpd.read_file(HERE / "data" / "streets.gpkg")

    drawing = ezdxf.new("R2010", setup=True)
    drawing.units = ezdxf.units.M  # one unit = one metre, at real map positions (UTM zone 13N)
    for name, (colour, thickness, _) in LAYERS.items():
        drawing.layers.add(name, color=colour, lineweight=thickness)
    page = drawing.modelspace()

    def write(text, x, y, size, layer="NOTES", align=TextEntityAlignment.MIDDLE_LEFT):
        page.add_text(text, height=size, dxfattribs={"layer": layer, "style": "OpenSans"}).set_placement((x, y), align=align)

    for street in streets.geometry:
        page.add_lwpolyline(street.coords, dxfattribs={"layer": "STREETS"})
    for line in lines_of(line_merge(MultiLineString([tuple(s) for s in dug]))):
        page.add_lwpolyline(line.coords, dxfattribs={"layer": "TRENCH"})
    for home, street_dot in zip(homes.geometry, home_dots):
        page.add_line((home.x, home.y), street_dot, dxfattribs={"layer": "DROPS"})
        page.add_circle((home.x, home.y), 2.5, dxfattribs={"layer": "HOMES"})
    labels = []
    for number, splitter in enumerate(splitters, 1):
        x, y = splitter["place"]
        square(page, x, y, 5, "SPLITTERS")
        labels.append((f"S{number} ({len(splitter['homes'])})", x + 8, y + 8))
    for text, x, y in labels:  # drawn last, on a plain background, so the lines don't hide them
        label = page.add_mtext(text, dxfattribs={"layer": "SPLITTERS", "style": "OpenSans", "char_height": 9,
                                                 "insert": (x, y), "attachment_point": 7})
        label.set_bg_color("canvas", scale=1.2)
    page.add_circle(exchange, 8, dxfattribs={"layer": "EXCHANGE"})
    write("EXCHANGE", exchange[0] + 11, exchange[1] + 9, 9, "EXCHANGE")

    # Title, key and totals, to the right of the map.
    west, south, east, north = streets.total_bounds
    x, y = east + 40, north - 10
    write("FIBER PLAN: LAFAYETTE, COLORADO", x, y, 14)
    write("Personal project. Not for construction.", x, y - 24, 8)
    for i, (name, (_, _, meaning)) in enumerate((n, v) for n, v in LAYERS.items() if v[2]):
        row = y - 60 - i * 20
        if name in ("HOMES", "EXCHANGE"):
            page.add_circle((x + 12, row), 2.5 if name == "HOMES" else 7, dxfattribs={"layer": name})
        elif name == "SPLITTERS":
            square(page, x + 12, row, 5, name)
        else:
            page.add_line((x, row), (x + 24, row), dxfattribs={"layer": name})
        write(meaning, x + 36, row, 8)
    km = [(metres + drops[i]) / 1000 for s in splitters for i, metres in s["light_travels"].items()]
    facts = [f"Homes: {len(homes)}", f"Trench along streets: {digging(graph, dug):,.0f} m",
             f"Splitters (1:32): {len(splitters)}", f"Farthest home: {max(km):.2f} km of fiber",
             f"Highest signal loss, with margin: {signal_loss(max(km)):.1f} dB",
             f"Homes with enough light: {sum(map(will_work, km))} of {len(homes)}"]
    for i, fact in enumerate(facts):
        write(fact, x, y - 200 - i * 18, 8)
    write("Units: metres, UTM zone 13N (EPSG:32613)", x, y - 330, 7)
    write("Map data (c) OpenStreetMap contributors", x, y - 346, 7)
    page.add_lwpolyline([(west - 20, south - 20), (x + 400, south - 20), (x + 400, north + 20), (west - 20, north + 20)],
                        close=True, dxfattribs={"layer": "NOTES"})
    return drawing


def save_shapefiles(folder):
    """One Shapefile for each layer. Column names are short because Shapefiles allow only 10 letters."""
    graph, exchange, home_dots, homes, drops = load_network()
    dug = connect_homes(graph, exchange, home_dots)
    splitters, _ = place_splitters(graph, dug, exchange, home_dots)
    served_by = {i: number for number, s in enumerate(splitters, 1) for i in s["homes"]}
    km = {i: (metres + drops[i]) / 1000 for s in splitters for i, metres in s["light_travels"].items()}
    ids = list(range(len(homes)))
    streets = gpd.read_file(HERE / "data" / "streets.gpkg")
    pieces = [tuple(s) for s in dug]
    layers = {
        "streets": ({"name": streets["name"].fillna("unnamed")}, streets.geometry),
        "trench": ({"street": [graph.edges[p]["street"] for p in pieces], "metres": [round(graph.edges[p]["metres"], 2) for p in pieces]},
                   [LineString(p) for p in pieces]),
        "drops": ({"home": ids, "metres": [round(d, 2) for d in drops]}, [LineString([h, d]) for h, d in zip(homes.geometry, home_dots)]),
        "homes": ({"home": ids, "splitter": [served_by[i] for i in ids], "fiber_km": [round(km[i], 3) for i in ids],
                   "loss_db": [round(signal_loss(km[i]), 2) for i in ids]}, homes.geometry),
        "splitters": ({"splitter": range(1, len(splitters) + 1), "homes": [len(s["homes"]) for s in splitters]},
                      [Point(s["place"]) for s in splitters]),
        "exchange": ({"name": ["Exchange (assumed)"]}, [Point(exchange)]),
    }
    folder.mkdir(parents=True, exist_ok=True)
    for name, (columns, shapes) in layers.items():
        gpd.GeoDataFrame(columns, geometry=list(shapes), crs=homes.crs).to_file(folder / f"{name}.shp")


def save_pdf(drawing, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    figure = plt.figure(figsize=(16.5, 11.7))  # A3
    axes = figure.add_axes([0.01, 0.01, 0.98, 0.98])
    settings = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR)
    Frontend(RenderContext(drawing), MatplotlibBackend(axes), config=settings).draw_layout(drawing.modelspace())
    figure.savefig(path)
    figure.savefig(path.with_suffix(".png"), dpi=130)
    plt.close(figure)


if __name__ == "__main__":
    folder = HERE / "output"
    folder.mkdir(exist_ok=True)
    drawing = draw()
    drawing.saveas(folder / "fiber_plan.dxf")
    save_pdf(drawing, folder / "fiber_plan.pdf")
    save_shapefiles(folder / "shapefiles")
    print(f"Saved the Shapefiles, fiber_plan.dxf and fiber_plan.pdf in {folder}")

"""Downloads streets and homes for one area from OpenStreetMap and saves them in data/.
Run once: python get_data.py     Everything else works offline.
"""
from pathlib import Path

import geopandas as gpd
import osmnx as ox
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
CENTRE = (39.9936, -105.0897)  # Lafayette, Colorado
DOWNLOAD = 450                 # metres from the centre to download
KEEP = 330                     # metres from the centre to plan
HOMES = ["house", "detached", "semidetached_house", "terrace", "residential", "apartments", "bungalow"]


def main():
    ox.settings.cache_folder = str(HERE / "cache")
    ox.settings.requests_timeout = 40
    buildings = ox.features_from_point(CENTRE, {"building": True}, dist=DOWNLOAD)
    streets = ox.graph_from_point(CENTRE, dist=DOWNLOAD, network_type="drive")

    # Longitude and latitude are angles. Change them to metres so lengths can be added up.
    buildings = buildings.to_crs(buildings.estimate_utm_crs())
    streets = ox.graph_to_gdfs(ox.convert.to_undirected(streets), nodes=False).to_crs(buildings.crs)
    centre = gpd.GeoSeries([Point(CENTRE[1], CENTRE[0])], crs=4326).to_crs(buildings.crs).iloc[0]
    x, y = centre.x, centre.y

    shape = buildings.geom_type.isin(["Polygon", "MultiPolygon"])
    homes = buildings[shape & buildings["building"].isin(HOMES) & (buildings.area >= 40)]
    homes = gpd.GeoDataFrame(geometry=homes.centroid, crs=homes.crs).cx[x - KEEP:x + KEEP, y - KEEP:y + KEEP]
    homes = homes.reset_index(drop=True)  # position only: no addresses or names are kept

    streets = streets.reset_index()[["u", "v", "name", "highway", "geometry"]]
    for column in ("name", "highway"):  # some streets have more than one name
        streets[column] = streets[column].map(lambda s: " / ".join(s) if isinstance(s, list) else s)

    (HERE / "data").mkdir(exist_ok=True)
    homes.to_file(HERE / "data" / "homes.gpkg")
    streets.to_file(HERE / "data" / "streets.gpkg")
    print(f"Saved {len(homes)} homes and {len(streets)} pieces of street")


if __name__ == "__main__":
    main()

"""Opens the saved drawing again and checks it.  Run: python -m unittest -v"""
import tempfile
import unittest
from pathlib import Path

import ezdxf
import geopandas as gpd
from shapely.geometry import LineString

from export import LAYERS, draw, save_shapefiles
from network import load_network
from route import connect_homes, digging


class ExportTest(unittest.TestCase):
    def test_drawing_matches_the_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plan.dxf"
            draw().saveas(path)
            drawing = ezdxf.readfile(path)
        self.assertEqual(drawing.audit().errors, [])
        self.assertEqual(drawing.units, ezdxf.units.M)
        for name in LAYERS:
            self.assertIn(name, drawing.layers)
        page = drawing.modelspace()
        self.assertEqual(len(page.query('LINE[layer=="DROPS"]')), 409 + 1)      # one more in the key
        self.assertEqual(len(page.query('CIRCLE[layer=="HOMES"]')), 409 + 1)
        self.assertEqual(len(page.query('LWPOLYLINE[layer=="SPLITTERS"]')), 15 + 1)
        graph, exchange, homes, *_ = load_network()
        drawn = sum(LineString(p.get_points("xy")).length for p in page.query('LWPOLYLINE[layer=="TRENCH"]'))
        self.assertAlmostEqual(drawn, digging(graph, connect_homes(graph, exchange, homes)), delta=1)

    def test_shapefiles_match_the_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            save_shapefiles(Path(folder))
            saved = {p.stem: gpd.read_file(p) for p in Path(folder).glob("*.shp")}
        self.assertEqual({n: len(saved[n]) for n in ("homes", "drops", "splitters", "exchange")},
                         {"homes": 409, "drops": 409, "splitters": 15, "exchange": 1})
        self.assertTrue(all(layer.crs.to_epsg() == 32613 for layer in saved.values()))
        self.assertAlmostEqual(saved["trench"].length.sum(), saved["trench"]["metres"].sum(), delta=5)
        self.assertEqual(saved["homes"].groupby("splitter").size().to_dict(), dict(saved["splitters"][["splitter", "homes"]].values.tolist()))
        self.assertLessEqual(saved["homes"]["loss_db"].max(), 28)


if __name__ == "__main__":
    unittest.main()

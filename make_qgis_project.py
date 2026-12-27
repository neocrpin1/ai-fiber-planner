"""Makes a coloured QGIS project from the Shapefiles. Run it with QGIS's own Python:
python-qgis-ltr.bat make_qgis_project.py
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsLineSymbol, QgsMarkerSymbol, QgsPalLayerSettings,
                       QgsProject, QgsReferencedRectangle, QgsSingleSymbolRenderer, QgsVectorLayer, QgsVectorLayerSimpleLabeling)

FOLDER = Path(__file__).resolve().parent / "output"
LAYERS = [  # bottom to top
    ("streets", QgsLineSymbol, {"color": "#c3cad3", "width": "2"}),
    ("drops", QgsLineSymbol, {"color": "#7fb2e5", "width": "0.3"}),
    ("trench", QgsLineSymbol, {"color": "#1d4ed8", "width": "0.9"}),
    ("homes", QgsMarkerSymbol, {"name": "circle", "color": "#e8833a", "outline_color": "#7c2d12", "size": "1.8"}),
    ("splitters", QgsMarkerSymbol, {"name": "square", "color": "#0f766e", "outline_color": "#ffffff", "size": "4"}),
    ("exchange", QgsMarkerSymbol, {"name": "circle", "color": "#dc2626", "outline_color": "#ffffff", "size": "6"}),
]

app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()
project.setTitle("Fiber plan: Lafayette, Colorado")
project.setCrs(QgsCoordinateReferenceSystem("EPSG:32613"))
for name, kind, look in LAYERS:
    layer = QgsVectorLayer(str(FOLDER / "shapefiles" / f"{name}.shp"), name, "ogr")
    assert layer.isValid(), name
    layer.setRenderer(QgsSingleSymbolRenderer(kind.createSimple(look)))
    if name == "splitters":
        label = QgsPalLayerSettings()
        label.fieldName, label.isExpression = "'S' || \"splitter\" || ' (' || \"homes\" || ')'", True
        layer.setLabeling(QgsVectorLayerSimpleLabeling(label))
        layer.setLabelsEnabled(True)
    project.addMapLayer(layer)
    if name == "streets":
        project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(layer.extent(), layer.crs()))
print("saved", project.write(str(FOLDER / "fiber_plan.qgz")), len(project.mapLayers()), "layers")
app.exitQgis()

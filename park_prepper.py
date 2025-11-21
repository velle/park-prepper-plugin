import os
from pathlib import Path
import zipfile
import shutil

from qgis.PyQt.QtWidgets import QAction, QMessageBox, QLineEdit
from qgis.core import (
    Qgis,
    QgsProject,
    QgsVectorFileWriter,
    QgsVectorLayer,
)

DST_ROOT = '/home/velle/a/park-prepper-plugin/dumps'

LAYER_NAMES = [
    'BEL7_mast_og_armatur',
]


def _dump_layer(layer: QgsVectorLayer | str, dstdir: str) -> None:
    """
    Export the SELECTED features of the vector layer with the given name
    to a Shapefile inside a subdir of `dstdir`.

    args:
        layer: QgsVectorLayer instance or str (layerid or layer name)
        dstdir: destination directory path
    """
    prj = QgsProject.instance()
    if isinstance(layer, str):
        lyr = prj.mapLayer(layer)  # try by layerid first
        if lyr is None:
            matches = prj.mapLayersByName(layer)
            if len(matches) > 1:
                raise ValueError(f"Multiple layers found with name {layer!r}")
            if not matches:
                raise ValueError(f"No layer found with name {layer!r}")
            lyr = matches[0]
    else:
        lyr = layer

    if not isinstance(lyr, QgsVectorLayer):
        raise TypeError(f"Layer {layername!r} is not a vector layer")

    layername = lyr.name()

    selected_ids = lyr.selectedFeatureIds()
    if not selected_ids:
        raise ValueError(f"Layer {layername!r} has no selected features")

    shpdir = Path(os.path.join(dstdir, layername))
    shutil.rmtree(shpdir, ignore_errors=True)
    shpdir.mkdir(parents=True, exist_ok=True)

    shp_path = shpdir / f"{layername}.shp"

    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.fileEncoding = "UTF-8"
    options.onlySelected = True


    error, new_path = QgsVectorFileWriter.writeAsVectorFormatV2(
        lyr,
        str(shp_path),
        prj.transformContext(),
        options,
    )

    if error != QgsVectorFileWriter.NoError:
        raise RuntimeError(f"Failed to create shapefile: {error}")


    zip_path = Path(dstdir) / f"{layername}.zip"
    if zip_path.exists():
        zip_path.unlink()

    # collect the shapefile component files (put more extensions here if needed)
    exts = [".shp", ".shx", ".dbf", ".prj", ".cpg", ".qpj"]

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ext in exts:
            f = shpdir / f"{layername}{ext}"
            if f.exists():
                # arcname=f.name ensures they are at the root of the zip
                zf.write(f, arcname=f.name)

    shutil.rmtree(shpdir, ignore_errors=True)

class ParkPrepper:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.line_edit = None

    def initGui(self):
        self.action = QAction("Dump", self.iface.mainWindow())
        self.action.setToolTip("Dump selected features")
        self.action.triggered.connect(self.dump_current_layer)
        self.iface.addToolBarIcon(self.action)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText("Destination folder…")
        self.iface.addToolBarWidget(self.line_edit)

    def unload(self):
        if self.action:
            self.iface.removeToolBarIcon(self.action)
        if self.line_edit is not None:
            self.line_edit.setParent(None)

    def dump_current_layer(self) -> None:
        """
        Dump selected features from the currently active layer in QGIS.
        The destination directory is DST_ROOT / <text in line edit>.
        To dump somewhere completely different, just set an absolute path.
        """
        layer = self.iface.activeLayer()
        if layer is None:
            QMessageBox.critical(self.iface.mainWindow(), "Park Prepper", "No active layer selected")
            return

        sub = self.line_edit.text().strip() if self.line_edit else ""
        dstdir = os.path.join(DST_ROOT, sub) if sub else DST_ROOT
        os.makedirs(dstdir, exist_ok=True)

        try:
            _dump_layer(layer, dstdir)
            self.iface.messageBar().pushMessage(
                "Park Prepper",
                f"Dumped selected features from {layer.name()!r} to:\n{dstdir}",
                level=Qgis.Info,
                duration=5,  # seconds
            )
        except Exception as e:
            QMessageBox.critical(self.iface.mainWindow(), "Park Prepper – error", str(e))

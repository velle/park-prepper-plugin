from qgis.PyQt.QtWidgets import QAction, QMessageBox
from qgis.PyQt.QtGui import QIcon
from qgis.core import QgsMessageLog, Qgis

class ParkPrepper:
    def __init__(self, iface):
        self.iface = iface
        self.action = None

    def initGui(self):
        icon = QIcon()  # you can load a real icon later
        self.action = QAction(icon, "Bundle for GMPark", self.iface.mainWindow())
        self.action.triggered.connect(self.do_bundle)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("&Park Prepper", self.action)
        QgsMessageLog.logMessage("ParkPrepper loaded", "ParkPrepper", Qgis.Info)

    def unload(self):
        if self.action:
            self.iface.removeToolBarIcon(self.action)
            self.iface.removePluginMenu("&Park Prepper", self.action)

    def do_bundle(self):
        QMessageBox.information(self.iface.mainWindow(), "Park Prepper Salute!", "Hello from Park Prepper!")

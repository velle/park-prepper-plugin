def classFactory(iface):
    from .park_prepper import ParkPrepper
    return ParkPrepper(iface)

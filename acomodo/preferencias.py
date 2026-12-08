"""Preferencias que se recuerdan entre usos (QSettings)."""
from PyQt6.QtCore import QSettings, QStandardPaths

from . import config
from .maquetacion import Opciones


class Preferencias:
    def __init__(self):
        self._s = QSettings(config.ORGANIZACION_CONFIG, config.APLICACION_CONFIG)

    def opciones(self):
        return Opciones(
            fotos_por_hoja=int(self._s.value("fotos_por_hoja", 2)),
            modo=self._s.value("modo", config.MODO_AJUSTAR),
            girar_automatico=self._s.value("girar_automatico", True, type=bool),
        )

    def guardar_opciones(self, opciones):
        self._s.setValue("fotos_por_hoja", opciones.fotos_por_hoja)
        self._s.setValue("modo", opciones.modo)
        self._s.setValue("girar_automatico", opciones.girar_automatico)

    # Número consecutivo para el nombre sugerido (ArchivoTotal1, ArchivoTotal2...)
    def contador_archivo(self):
        return int(self._s.value("contador_archivo", 1))

    def avanzar_contador(self):
        self._s.setValue("contador_archivo", self.contador_archivo() + 1)

    def carpeta_imagenes(self):
        return self._s.value("carpeta_imagenes", "")

    def guardar_carpeta_imagenes(self, carpeta):
        self._s.setValue("carpeta_imagenes", carpeta)

    def carpeta_guardado(self):
        escritorio = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        return self._s.value("carpeta_guardado", escritorio)

    def guardar_carpeta_guardado(self, carpeta):
        self._s.setValue("carpeta_guardado", carpeta)

"""Conversión de imágenes de Pillow a Qt (solo para la interfaz)."""
from PyQt6.QtGui import QImage, QPixmap

from . import config
from .maquetacion import abrir_imagen


def pixmap_desde_pil(imagen):
    imagen = imagen.convert("RGB")
    datos = imagen.tobytes("raw", "RGB")
    qimg = QImage(datos, imagen.width, imagen.height, imagen.width * 3,
                  QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)


def miniatura(ruta, tamano=config.MINIATURA):
    img = abrir_imagen(ruta, (tamano, tamano))
    img.thumbnail((tamano, tamano))
    return pixmap_desde_pil(img)

"""Punto de entrada del Organizador de Fotos para Impresión.

Acepta rutas de imágenes o carpetas como argumentos para cargarlas al abrir
(así funciona "Abrir con" desde el explorador de archivos).
"""
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from acomodo.vista import VistaImagenes


def main():
    app = QApplication(sys.argv)
    ventana = VistaImagenes()
    ventana.show()
    rutas = sys.argv[1:]
    if rutas:
        QTimer.singleShot(0, lambda: ventana.agregar(rutas))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

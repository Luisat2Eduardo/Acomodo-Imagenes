"""Punto de entrada del Organizador de Fotos para Impresión."""
import sys

from PyQt6.QtWidgets import QApplication

from acomodo.vista import VistaImagenes


def main():
    app = QApplication(sys.argv)
    ventana = VistaImagenes()
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

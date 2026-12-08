"""Ejecuta trabajos pesados en un hilo aparte para que la ventana no se congele."""
from PyQt6.QtCore import QThread, pyqtSignal


class Tarea(QThread):
    progreso = pyqtSignal(int, int)
    exito = pyqtSignal(object)
    fallo = pyqtSignal(str)

    def __init__(self, funcion, *args, **kwargs):
        super().__init__()
        self.funcion = funcion
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            resultado = self.funcion(*self.args, progreso=self.progreso.emit, **self.kwargs)
            self.exito.emit(resultado)
        except Exception as e:
            self.fallo.emit(str(e))

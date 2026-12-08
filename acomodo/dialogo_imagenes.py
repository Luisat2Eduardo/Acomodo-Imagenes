"""Diálogo para ver, reordenar y quitar las imágenes cargadas."""
import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import estilos
from .conversion import miniatura

COLUMNAS = 4


class DialogoImagenes(QDialog):
    def __init__(self, lista, cache_miniaturas, fotos_por_hoja, parent=None):
        super().__init__(parent)
        self.lista = lista
        self.cache = cache_miniaturas
        self.fotos_por_hoja = fotos_por_hoja
        self.hubo_cambios = False

        self.setWindowTitle("Administrar imágenes")
        self.resize(860, 640)
        self.setStyleSheet(estilos.GENERAL)

        layout = QVBoxLayout(self)
        titulo = QLabel("Usa ◀ ▶ para cambiar el orden y ✕ para quitar una imagen")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 17px; font-weight: bold; margin-bottom: 8px;")

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        contenedor = QWidget()
        contenedor.setStyleSheet(f"background-color: {estilos.PREVIEW};")
        self.grid = QGridLayout(contenedor)
        self.grid.setSpacing(14)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(contenedor)

        fila_botones = QHBoxLayout()
        btn_quitar_todas = QPushButton("Quitar todas")
        btn_quitar_todas.setStyleSheet(estilos.boton(estilos.ALERTA))
        btn_quitar_todas.clicked.connect(self.quitar_todas)
        btn_cerrar = QPushButton("Listo")
        btn_cerrar.setStyleSheet(estilos.boton(estilos.SECUNDARIO))
        btn_cerrar.clicked.connect(self.accept)
        fila_botones.addWidget(btn_quitar_todas)
        fila_botones.addStretch()
        fila_botones.addWidget(btn_cerrar)

        layout.addWidget(titulo)
        layout.addWidget(scroll, 1)
        layout.addLayout(fila_botones)
        self.reconstruir()

    def obtener_miniatura(self, ruta):
        if ruta not in self.cache:
            self.cache[ruta] = miniatura(ruta)
        return self.cache[ruta]

    def reconstruir(self):
        while self.grid.count():
            widget = self.grid.takeAt(0).widget()
            if widget is not None:
                widget.deleteLater()

        total = len(self.lista.rutas)
        for indice, ruta in enumerate(self.lista.rutas):
            self.grid.addWidget(self.crear_tarjeta(indice, ruta, total), indice // COLUMNAS, indice % COLUMNAS)

    def crear_tarjeta(self, indice, ruta, total):
        tarjeta = QWidget()
        tarjeta.setStyleSheet(f"""
            QWidget {{ background-color: {estilos.PANEL}; border-radius: 10px; }}
            QPushButton {{ padding: 4px; font-size: 13px; }}
        """)
        layout = QVBoxLayout(tarjeta)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hoja = indice // self.fotos_por_hoja + 1
        posicion = QLabel(f"#{indice + 1}  ·  Hoja {hoja}")
        posicion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        posicion.setStyleSheet(f"color: {estilos.PRIMARIO}; font-weight: bold;")

        imagen = QLabel()
        imagen.setAlignment(Qt.AlignmentFlag.AlignCenter)
        imagen.setFixedSize(150, 150)
        try:
            imagen.setPixmap(self.obtener_miniatura(ruta))
        except Exception:
            imagen.setText("Imagen no válida")

        nombre = QLabel(os.path.basename(ruta))
        nombre.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nombre.setWordWrap(True)
        nombre.setMaximumWidth(170)
        nombre.setStyleSheet(f"color: {estilos.TEXTO_SUAVE}; font-size: 11px;")

        botones = QHBoxLayout()
        btn_izq = QPushButton("◀")
        btn_izq.setStyleSheet(estilos.boton(estilos.INPUT))
        btn_izq.setEnabled(indice > 0)
        btn_izq.clicked.connect(lambda _, i=indice: self.mover(i, i - 1))
        btn_quitar = QPushButton("✕")
        btn_quitar.setStyleSheet(estilos.boton(estilos.ALERTA))
        btn_quitar.clicked.connect(lambda _, i=indice: self.quitar(i))
        btn_der = QPushButton("▶")
        btn_der.setStyleSheet(estilos.boton(estilos.INPUT))
        btn_der.setEnabled(indice < total - 1)
        btn_der.clicked.connect(lambda _, i=indice: self.mover(i, i + 1))
        for b in (btn_izq, btn_quitar, btn_der):
            b.setFixedWidth(44)
            botones.addWidget(b)

        layout.addWidget(posicion)
        layout.addWidget(imagen, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(nombre)
        layout.addLayout(botones)
        return tarjeta

    def mover(self, indice, destino):
        if self.lista.mover(indice, destino):
            self.hubo_cambios = True
            self.reconstruir()

    def quitar(self, indice):
        if self.lista.quitar(indice):
            self.hubo_cambios = True
            if len(self.lista) == 0:
                self.accept()
            else:
                self.reconstruir()

    def quitar_todas(self):
        respuesta = QMessageBox.question(self, "Quitar todas", "¿Quitar todas las imágenes cargadas?")
        if respuesta == QMessageBox.StandardButton.Yes:
            self.lista.limpiar()
            self.hubo_cambios = True
            self.accept()

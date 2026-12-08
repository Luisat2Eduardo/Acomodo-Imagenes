"""Ventana principal. Solo maneja la interfaz; la lógica vive en los otros módulos."""
import os
import sys

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QProgressBar, QPushButton, QScrollArea,
                             QSpinBox, QVBoxLayout, QWidget)

from . import config, estilos, exportar
from .conversion import pixmap_desde_pil
from .dialogo_imagenes import DialogoImagenes
from .imagenes import ListaImagenes
from .maquetacion import Opciones
from .preferencias import Preferencias
from .tareas import Tarea

CARACTERES_INVALIDOS = '\\/:*?"<>|'
MODOS = [("Ajustar (foto completa)", config.MODO_AJUSTAR),
         ("Rellenar (recorta las orillas)", config.MODO_RELLENAR)]


def ruta_recurso(ruta_relativa):
    """Encuentra archivos empaquetados dentro del .exe de PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, ruta_relativa)


class VistaImagenes(QWidget):
    def __init__(self):
        super().__init__()
        self.lista = ListaImagenes()
        self.preferencias = Preferencias()
        self.cache_miniaturas = {}
        self.tarea = None
        self.preview_pendiente = False

        # La vista previa se regenera sola, con una pequeña espera para no recalcular en cada clic
        self.timer_preview = QTimer(singleShot=True, interval=350)
        self.timer_preview.timeout.connect(self.generar_preview)

        self.setAcceptDrops(True)
        self.init_ui()
        self.actualizar_estado()

    # ------------------------------------------------------------------ interfaz
    def init_ui(self):
        self.setWindowTitle("Organizador de Fotos para Impresión - Mostrador")
        self.setWindowIcon(QIcon(ruta_recurso("gato.ico")))
        self.resize(1200, 760)
        self.setStyleSheet(estilos.GENERAL)

        layout_principal = QHBoxLayout(self)
        layout_principal.setContentsMargins(14, 14, 14, 14)
        layout_principal.setSpacing(14)

        panel = QFrame()
        panel.setObjectName("panel")
        panel.setStyleSheet(f"QFrame#panel {{ background-color: {estilos.PANEL}; "
                            f"border: 1px solid {estilos.BORDE}; border-radius: 12px; }}")
        izquierdo = QVBoxLayout(panel)
        izquierdo.setSpacing(11)
        izquierdo.setContentsMargins(14, 14, 14, 14)

        self.btn_cargar = QPushButton("Agregar imágenes")
        self.btn_cargar.setStyleSheet(estilos.boton(estilos.SECUNDARIO))
        self.btn_cargar.clicked.connect(self.cargar_imagenes)

        self.btn_administrar = QPushButton("Ordenar / quitar imágenes")
        self.btn_administrar.setStyleSheet(estilos.boton(estilos.ALERTA))
        self.btn_administrar.clicked.connect(self.abrir_administrador)

        opciones = self.preferencias.opciones()

        self.txt_nombre_archivo = QLineEdit()
        self.txt_nombre_archivo.setPlaceholderText("Ej. ArchivoTotal1")
        self.poner_nombre_sugerido()

        self.spin_por_hoja = QSpinBox()
        self.spin_por_hoja.setRange(1, 60)
        self.spin_por_hoja.setValue(opciones.fotos_por_hoja)
        self.spin_por_hoja.valueChanged.connect(self.opciones_cambiaron)

        self.combo_modo = QComboBox()
        for texto, valor in MODOS:
            self.combo_modo.addItem(texto, valor)
        self.combo_modo.setCurrentIndex(max(0, self.combo_modo.findData(opciones.modo)))
        self.combo_modo.currentIndexChanged.connect(self.opciones_cambiaron)

        self.chk_girar = QCheckBox("Girar fotos para aprovechar la hoja")
        self.chk_girar.setChecked(opciones.girar_automatico)
        self.chk_girar.toggled.connect(self.opciones_cambiaron)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.lbl_estado = QLabel("")
        self.lbl_estado.setStyleSheet(estilos.ETIQUETA_SUAVE)
        self.lbl_estado.setWordWrap(True)

        self.btn_guardar_word = QPushButton("Guardar Word editable")
        self.btn_guardar_word.setStyleSheet(estilos.boton(estilos.MORADO))
        self.btn_guardar_word.clicked.connect(lambda: self.guardar("docx"))

        self.btn_guardar_pdf = QPushButton("Guardar PDF")
        self.btn_guardar_pdf.setStyleSheet(estilos.boton(estilos.PRIMARIO))
        self.btn_guardar_pdf.clicked.connect(lambda: self.guardar("pdf"))

        izquierdo.addWidget(self.btn_cargar)
        izquierdo.addWidget(self.btn_administrar)
        izquierdo.addSpacing(6)
        for texto, widget in (("Nombre del archivo:", self.txt_nombre_archivo),
                              ("Imágenes por hoja:", self.spin_por_hoja),
                              ("Acomodo:", self.combo_modo)):
            etiqueta = QLabel(texto)
            etiqueta.setStyleSheet(estilos.ETIQUETA_SUAVE)
            izquierdo.addWidget(etiqueta)
            izquierdo.addWidget(widget)
        izquierdo.addWidget(self.chk_girar)
        izquierdo.addSpacing(6)
        izquierdo.addWidget(self.progress_bar)
        izquierdo.addWidget(self.lbl_estado)
        izquierdo.addStretch()
        izquierdo.addWidget(self.btn_guardar_word)
        izquierdo.addWidget(self.btn_guardar_pdf)

        derecho = QVBoxLayout()
        derecho.setSpacing(10)
        self.lbl_numero_imagenes = QLabel()
        self.lbl_numero_imagenes.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_numero_imagenes.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 4px;")

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.contenedor_hojas = QWidget()
        self.contenedor_hojas.setStyleSheet(f"background-color: {estilos.PREVIEW};")
        self.layout_hojas = QVBoxLayout(self.contenedor_hojas)
        self.layout_hojas.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.layout_hojas.setSpacing(18)
        self.layout_hojas.setContentsMargins(20, 20, 20, 20)
        self.scroll_area.setWidget(self.contenedor_hojas)

        derecho.addWidget(self.lbl_numero_imagenes)
        derecho.addWidget(self.scroll_area, 1)

        layout_principal.addWidget(panel, 26)
        layout_principal.addLayout(derecho, 74)

    def opciones_actuales(self):
        return Opciones(
            fotos_por_hoja=self.spin_por_hoja.value(),
            modo=self.combo_modo.currentData(),
            girar_automatico=self.chk_girar.isChecked(),
        )

    def poner_nombre_sugerido(self):
        self.txt_nombre_archivo.setText(f"ArchivoTotal{self.preferencias.contador_archivo()}")

    def actualizar_estado(self):
        total = len(self.lista)
        hojas = exportar.contar_hojas(total, self.spin_por_hoja.value()) if total else 0
        texto_hojas = "hoja" if hojas == 1 else "hojas"
        self.lbl_numero_imagenes.setText(f"Imágenes: {total}" + (f"  ({hojas} {texto_hojas})" if total else ""))

        ocupado = self.tarea is not None and self.tarea.isRunning() and not getattr(self.tarea, "es_preview", False)
        hay = total > 0 and not ocupado
        self.btn_administrar.setEnabled(hay)
        self.btn_guardar_pdf.setEnabled(hay)
        self.btn_guardar_word.setEnabled(hay)
        self.btn_cargar.setEnabled(not ocupado)
        for control in (self.spin_por_hoja, self.combo_modo, self.chk_girar, self.txt_nombre_archivo):
            control.setEnabled(not ocupado)

        if total == 0:
            self.mostrar_mensaje("Arrastra aquí tus fotos o carpetas\no usa el botón «Agregar imágenes»",
                                 estilos.TEXTO_SUAVE)

    # ----------------------------------------------------------- vista previa
    def limpiar_preview(self):
        while self.layout_hojas.count():
            widget = self.layout_hojas.takeAt(0).widget()
            if widget is not None:
                widget.deleteLater()

    def mostrar_mensaje(self, texto, color):
        self.limpiar_preview()
        lbl = QLabel(texto)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(f"color: {color}; font-size: 18px; font-weight: bold; margin-top: 60px;")
        self.layout_hojas.addWidget(lbl)

    def opciones_cambiaron(self):
        self.preferencias.guardar_opciones(self.opciones_actuales())
        self.actualizar_estado()
        self.programar_preview()

    def programar_preview(self):
        if len(self.lista):
            self.timer_preview.start()

    def generar_preview(self):
        if not len(self.lista):
            return
        if self.tarea is not None and self.tarea.isRunning():
            # Ya hay algo en proceso; se vuelve a generar al terminar
            self.preview_pendiente = True
            return
        self.preview_pendiente = False
        self.lbl_estado.setText("Generando vista previa...")
        self.iniciar_tarea(exportar.generar_previews, list(self.lista.rutas), self.opciones_actuales(),
                           al_terminar=self.mostrar_previews, es_preview=True)

    def mostrar_previews(self, previews):
        self.limpiar_preview()
        for i, preview in enumerate(previews, start=1):
            titulo = QLabel(f"Hoja {i}")
            titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            titulo.setStyleSheet("font-weight: bold; font-size: 13px;")
            hoja = QLabel()
            hoja.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hoja.setPixmap(pixmap_desde_pil(preview))
            hoja.setStyleSheet(f"border: 2px solid {estilos.BORDE}; background-color: white;")
            self.layout_hojas.addWidget(titulo)
            self.layout_hojas.addWidget(hoja)
        self.lbl_estado.setText("Vista previa lista.")

    # ------------------------------------------------------------ imágenes
    def cargar_imagenes(self):
        filtro = "Imágenes (" + " ".join(f"*{e}" for e in config.EXTENSIONES) + ")"
        archivos, _ = QFileDialog.getOpenFileNames(self, "Agregar imágenes",
                                                   self.preferencias.carpeta_imagenes(), filtro)
        if archivos:
            self.preferencias.guardar_carpeta_imagenes(os.path.dirname(archivos[0]))
            self.agregar(archivos)

    def agregar(self, rutas):
        agregadas, danadas, repetidas = self.lista.agregar(rutas)
        avisos = []
        if danadas:
            avisos.append(f"Se ignoraron {danadas} archivos dañados o que no son imagen.")
        if repetidas:
            avisos.append(f"Se ignoraron {repetidas} imágenes que ya estaban cargadas.")
        if avisos:
            QMessageBox.information(self, "Imágenes agregadas",
                                    f"Se agregaron {agregadas} imágenes.\n\n" + "\n".join(avisos))
        self.actualizar_estado()
        if agregadas:
            self.programar_preview()

    def abrir_administrador(self):
        dialogo = DialogoImagenes(self.lista, self.cache_miniaturas, self.spin_por_hoja.value(), self)
        dialogo.exec()
        if dialogo.hubo_cambios:
            self.actualizar_estado()
            self.programar_preview()

    # Arrastrar y soltar archivos o carpetas sobre la ventana
    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls() and self.btn_cargar.isEnabled():
            evento.acceptProposedAction()

    def dropEvent(self, evento):
        rutas = [url.toLocalFile() for url in evento.mimeData().urls() if url.isLocalFile()]
        if rutas:
            self.agregar(rutas)

    # ------------------------------------------------------------ guardar
    def obtener_nombre_base(self):
        nombre = self.txt_nombre_archivo.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Falta el nombre", "Ingresa un nombre para el archivo.")
            return None
        if any(c in nombre for c in CARACTERES_INVALIDOS):
            QMessageBox.warning(self, "Nombre inválido",
                                "El nombre del archivo no puede contener: \\ / : * ? \" < > |")
            return None
        return os.path.splitext(nombre)[0]

    def guardar(self, extension):
        nombre = self.obtener_nombre_base()
        if nombre is None:
            return
        sugerida = os.path.join(self.preferencias.carpeta_guardado(), f"{nombre}.{extension}")
        titulo = "Guardar PDF listo para imprimir" if extension == "pdf" else "Guardar Word editable"
        ruta, _ = QFileDialog.getSaveFileName(self, titulo, sugerida,
                                              f"Archivos {extension.upper()} (*.{extension})")
        if not ruta:
            return
        if not ruta.lower().endswith(f".{extension}"):
            ruta += f".{extension}"
        self.preferencias.guardar_carpeta_guardado(os.path.dirname(ruta))

        opciones = self.opciones_actuales()
        hojas = exportar.contar_hojas(len(self.lista), opciones.fotos_por_hoja)
        espacio_ok, libre, estimado = exportar.verificar_espacio_disco(ruta, hojas)
        if not espacio_ok:
            QMessageBox.warning(self, "Espacio insuficiente",
                                "No hay suficiente espacio libre para guardar el archivo.\n\n"
                                f"Espacio libre: {libre / 1e6:.0f} MB\n"
                                f"Espacio estimado necesario: {estimado / 1e6:.0f} MB")
            return

        funcion = exportar.guardar_pdf if extension == "pdf" else exportar.guardar_word
        self.lbl_estado.setText(f"Guardando {extension.upper()}...")
        self.iniciar_tarea(funcion, list(self.lista.rutas), opciones, ruta,
                           al_terminar=self.guardado_terminado)

    def guardado_terminado(self, ruta):
        self.lbl_estado.setText("Archivo guardado.")
        self.preferencias.avanzar_contador()
        self.poner_nombre_sugerido()
        QMessageBox.information(self, "Completado", f"Archivo guardado con éxito en:\n{ruta}")

    # ------------------------------------------------------------ hilos
    def iniciar_tarea(self, funcion, *args, al_terminar, es_preview=False):
        if self.tarea is not None and self.tarea.isRunning():
            # Solo puede pasar con una vista previa en curso (es corta): se espera a que acabe
            self.tarea.wait()
        self.tarea = Tarea(funcion, *args)
        self.tarea.es_preview = es_preview
        self.tarea.progreso.connect(self.actualizar_progreso)
        self.tarea.exito.connect(al_terminar)
        self.tarea.fallo.connect(self.tarea_fallida)
        self.tarea.finished.connect(self.tarea_terminada)
        self.progress_bar.setValue(0)
        self.tarea.start()
        self.actualizar_estado()

    def actualizar_progreso(self, actual, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(actual)

    def tarea_fallida(self, error):
        self.lbl_estado.setText("Ocurrió un error.")
        QMessageBox.critical(self, "Error", f"No se pudo completar la operación:\n{error}")

    def tarea_terminada(self):
        self.actualizar_estado()
        if self.preview_pendiente:
            self.generar_preview()

    def closeEvent(self, evento):
        if self.tarea is not None and self.tarea.isRunning():
            if not getattr(self.tarea, "es_preview", False):
                respuesta = QMessageBox.question(self, "Guardando",
                                                 "Se está guardando un archivo. ¿Esperar a que termine y salir?")
                if respuesta != QMessageBox.StandardButton.Yes:
                    evento.ignore()
                    return
            self.tarea.wait()
        super().closeEvent(evento)


import sys
import os
import math
import shutil
import tempfile

from PyQt6.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QLineEdit, QFileDialog, QScrollArea, QMessageBox, QProgressBar,
    QDialog, QGridLayout, QFrame, QSpinBox
)
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt

from PIL import Image


class LogicaImagenes:
    ANCHO_HOJA = 2550
    ALTO_HOJA = 3300
    MARGEN = 100

    PREVIEW_ANCHO = 750
    PREVIEW_ALTO = 975

    MINIATURA_ANCHO = 140
    MINIATURA_ALTO = 140
    ESPACIADO_RELATIVO = 0.04
    TAMANO_ESTIMADO_POR_HOJA = 3_000_000

    def __init__(self):
        self.rutas_imagenes = []
        self.paginas_pdf = []
        self.previews_hojas = []
        self.contador_archivo = 1

    def obtener_nombre_archivo_actual(self):
        return f"ArchivoTotal{self.contador_archivo}"

    def avanzar_contador_archivo(self):
        self.contador_archivo += 1

    def limpiar_procesamiento(self):
        self.paginas_pdf = []
        self.previews_hojas = []

    def validar_imagenes(self, archivos):
        imagenes_validas = []
        imagenes_danadas = []

        for archivo in archivos:
            try:
                with Image.open(archivo) as img:
                    img.verify()
                imagenes_validas.append(archivo)
            except Exception:
                imagenes_danadas.append(archivo)

        return imagenes_validas, imagenes_danadas

    def cargar_imagenes(self, archivos):
        validas, danadas = self.validar_imagenes(archivos)
        self.rutas_imagenes = validas
        self.limpiar_procesamiento()
        return len(validas), len(danadas)

    def eliminar_imagen_por_indice(self, indice):
        if 0 <= indice < len(self.rutas_imagenes):
            self.rutas_imagenes.pop(indice)
            self.limpiar_procesamiento()
            return True
        return False

    def calcular_distribucion(self, cantidad_por_hoja):
        if cantidad_por_hoja <= 1:
            return 1, 1
        if cantidad_por_hoja == 2:
            return 1, 2
        if cantidad_por_hoja == 3:
            return 1, 3

        columnas = math.ceil(math.sqrt(cantidad_por_hoja * 0.75))
        columnas = max(1, columnas)
        filas = math.ceil(cantidad_por_hoja / columnas)
        return columnas, filas

    def procesar_hojas(self, fotos_por_hoja, callback_progreso=None):
        self.limpiar_procesamiento()

        columnas, filas = self.calcular_distribucion(fotos_por_hoja)

        ancho_util = self.ANCHO_HOJA - (self.MARGEN * 2)
        alto_util = self.ALTO_HOJA - (self.MARGEN * 2)

        ancho_cuadro = ancho_util // columnas
        alto_cuadro = alto_util // filas

        espacio_entre = int(ancho_cuadro * self.ESPACIADO_RELATIVO)

        ancho_foto = ancho_cuadro - espacio_entre
        alto_foto = alto_cuadro - espacio_entre

        total_fotos = len(self.rutas_imagenes)
        idx_foto = 0

        while idx_foto < total_fotos:
            lienzo = Image.new("RGB", (self.ANCHO_HOJA, self.ALTO_HOJA), "white")
            cambio_en_hoja = False
            fotos_insertadas = 0

            for f in range(filas):
                for c in range(columnas):
                    if fotos_insertadas >= fotos_por_hoja or idx_foto >= total_fotos:
                        break

                    ruta_img = self.rutas_imagenes[idx_foto]

                    try:
                        with Image.open(ruta_img) as img:
                            img = img.convert("RGB")
                            img_redimensionada = img.resize(
                                (ancho_foto, alto_foto),
                                Image.Resampling.LANCZOS
                            )

                            pos_x = self.MARGEN + (c * ancho_cuadro) + (espacio_entre // 2)
                            pos_y = self.MARGEN + (f * alto_cuadro) + (espacio_entre // 2)

                            lienzo.paste(img_redimensionada, (pos_x, pos_y))
                            cambio_en_hoja = True
                            fotos_insertadas += 1

                    except Exception as e:
                        print(f"Error procesando {ruta_img}: {e}")

                    idx_foto += 1

                    if callback_progreso:
                        callback_progreso(idx_foto, total_fotos)

                if fotos_insertadas >= fotos_por_hoja:
                    break

            if cambio_en_hoja:
                self.paginas_pdf.append(lienzo)

                preview = lienzo.copy()
                preview.thumbnail(
                    (self.PREVIEW_ANCHO, self.PREVIEW_ALTO),
                    Image.Resampling.LANCZOS
                )
                self.previews_hojas.append(preview.copy())

        return True

    def verificar_espacio_disco(self, ruta_guardar):
        carpeta = os.path.dirname(ruta_guardar)

        if not carpeta:
            carpeta = os.getcwd()

        espacio_libre = shutil.disk_usage(carpeta).free
        estimado = len(self.paginas_pdf) * self.TAMANO_ESTIMADO_POR_HOJA

        return espacio_libre >= estimado, espacio_libre, estimado

    def guardar_pdf(self, ruta_guardar):
        if not self.paginas_pdf:
            raise ValueError("No hay paginas procesadas para guardar.")

        primera_hoja = self.paginas_pdf[0]
        resto_hojas = self.paginas_pdf[1:]

        primera_hoja.save(
            ruta_guardar,
            "PDF",
            save_all=True,
            append_images=resto_hojas,
            quality=95,
            resolution=300.0
        )

    def guardar_word_editable(self, ruta_guardar, fotos_por_hoja):
        try:
            from docx import Document
            from docx.shared import Inches
            from docx.enum.section import WD_SECTION
            from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            raise ImportError("Falta instalar python-docx. Ejecuta: pip install python-docx")

        if not self.rutas_imagenes:
            raise ValueError("No hay imagenes cargadas para guardar en Word.")

        columnas, filas = self.calcular_distribucion(fotos_por_hoja)

        doc = Document()

        section = doc.sections[0]
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)
        section.top_margin = Inches(0.35)
        section.bottom_margin = Inches(0.35)
        section.left_margin = Inches(0.35)
        section.right_margin = Inches(0.35)

        ancho_disponible = 8.5 - 0.70
        alto_disponible = 11 - 0.70

        ancho_imagen = ancho_disponible / columnas
        alto_imagen = alto_disponible / filas

        idx = 0
        total = len(self.rutas_imagenes)

        with tempfile.TemporaryDirectory() as carpeta_temp:
            while idx < total:
                tabla = doc.add_table(rows=filas, cols=columnas)
                tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
                tabla.autofit = False

                for row in tabla.rows:
                    for cell in row.cells:
                        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                        cell.width = Inches(ancho_imagen)

                insertadas_en_hoja = 0

                for f in range(filas):
                    for c in range(columnas):
                        if insertadas_en_hoja >= fotos_por_hoja or idx >= total:
                            break

                        ruta_img = self.rutas_imagenes[idx]
                        celda = tabla.cell(f, c)
                        parrafo = celda.paragraphs[0]
                        parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER

                        try:
                            with Image.open(ruta_img) as img:
                                img = img.convert("RGB")
                                img_editable = img.resize(
                                    (1200, 1200),
                                    Image.Resampling.LANCZOS
                                )

                                ruta_temp = os.path.join(carpeta_temp, f"imagen_{idx}.jpg")
                                img_editable.save(ruta_temp, "JPEG", quality=95)

                            run = parrafo.add_run()
                            run.add_picture(
                                ruta_temp,
                                width=Inches(ancho_imagen * 0.95),
                                height=Inches(alto_imagen * 0.95)
                            )

                        except Exception as e:
                            parrafo.add_run(f"Error imagen: {e}")

                        idx += 1
                        insertadas_en_hoja += 1

                    if insertadas_en_hoja >= fotos_por_hoja:
                        break

                if idx < total:
                    doc.add_section(WD_SECTION.NEW_PAGE)

            doc.save(ruta_guardar)

    def crear_pixmap_desde_pil(self, imagen_pil):
        imagen_rgb = imagen_pil.convert("RGB")
        bytes_img = imagen_rgb.tobytes("raw", "RGB")

        q_img = QImage(
            bytes_img,
            imagen_rgb.width,
            imagen_rgb.height,
            imagen_rgb.width * 3,
            QImage.Format.Format_RGB888
        ).copy()

        return QPixmap.fromImage(q_img)

    def crear_miniatura_pixmap(self, ruta):
        with Image.open(ruta) as img:
            img = img.convert("RGB")
            img.thumbnail(
                (self.MINIATURA_ANCHO, self.MINIATURA_ALTO),
                Image.Resampling.LANCZOS
            )
            return self.crear_pixmap_desde_pil(img)


class VistaImagenes(QWidget):
    COLOR_FONDO = "#1E1E2E"
    COLOR_PANEL = "#252538"
    COLOR_PREVIEW = "#242436"
    COLOR_TEXTO = "#F5F5F5"
    COLOR_TEXTO_SUAVE = "#C7C7D9"
    COLOR_PRIMARIO = "#22C55E"
    COLOR_SECUNDARIO = "#3B82F6"
    COLOR_ALERTA = "#EF4444"
    COLOR_MORADO = "#8B5CF6"
    COLOR_BORDE = "#3F3F55"
    COLOR_INPUT = "#313145"

    def __init__(self):
        super().__init__()
        self.logica = LogicaImagenes()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Organizador de Fotos para Impresion - Mostrador")
        self.resize(1200, 720)

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {self.COLOR_FONDO};
                color: {self.COLOR_TEXTO};
                font-family: Arial;
            }}

            QPushButton {{
                border: none;
                border-radius: 8px;
                padding: 11px;
                font-weight: bold;
                font-size: 14px;
            }}

            QLineEdit {{
                background-color: {self.COLOR_INPUT};
                color: {self.COLOR_TEXTO};
                border: 1px solid {self.COLOR_BORDE};
                border-radius: 8px;
                padding: 10px;
                font-size: 14px;
            }}

            QSpinBox {{
                background-color: {self.COLOR_INPUT};
                color: {self.COLOR_TEXTO};
                border: 1px solid {self.COLOR_BORDE};
                border-radius: 8px;
                padding: 10px;
                font-size: 14px;
            }}

            QSpinBox::up-button {{
                subcontrol-origin: border;
                subcontrol-position: top right;
                width: 34px;
                border-left: 1px solid {self.COLOR_BORDE};
                background-color: {self.COLOR_PANEL};
                border-top-right-radius: 8px;
            }}

            QSpinBox::down-button {{
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                width: 34px;
                border-left: 1px solid {self.COLOR_BORDE};
                background-color: {self.COLOR_PANEL};
                border-bottom-right-radius: 8px;
            }}

            QLabel {{
                color: {self.COLOR_TEXTO};
                border: none;
            }}

            QScrollArea {{
                background-color: {self.COLOR_PREVIEW};
                border: 1px solid {self.COLOR_BORDE};
                border-radius: 10px;
            }}

            QProgressBar {{
                border: 1px solid {self.COLOR_BORDE};
                border-radius: 8px;
                text-align: center;
                background-color: {self.COLOR_INPUT};
                color: {self.COLOR_TEXTO};
                height: 24px;
                font-weight: bold;
            }}

            QProgressBar::chunk {{
                background-color: {self.COLOR_PRIMARIO};
                border-radius: 8px;
            }}
        """)

        layout_principal = QHBoxLayout(self)
        layout_principal.setContentsMargins(14, 14, 14, 14)
        layout_principal.setSpacing(14)

        panel_izquierdo_frame = QFrame()
        panel_izquierdo_frame.setObjectName("panelIzquierdo")
        panel_izquierdo_frame.setStyleSheet(f"""
            QFrame#panelIzquierdo {{
                background-color: {self.COLOR_PANEL};
                border: 1px solid {self.COLOR_BORDE};
                border-radius: 12px;
            }}
        """)

        panel_izquierdo = QVBoxLayout(panel_izquierdo_frame)
        panel_izquierdo.setSpacing(13)
        panel_izquierdo.setContentsMargins(14, 14, 14, 14)

        self.btn_cargar = QPushButton("Cargar imagenes")
        self.btn_cargar.setStyleSheet(f"background-color: {self.COLOR_SECUNDARIO}; color: white;")
        self.btn_cargar.clicked.connect(self.cargar_imagenes)

        self.btn_borrar = QPushButton("Borrar imagenes")
        self.btn_borrar.setStyleSheet(f"background-color: {self.COLOR_ALERTA}; color: white;")
        self.btn_borrar.clicked.connect(self.abrir_menu_borrar_imagenes)
        self.btn_borrar.setEnabled(False)

        self.lbl_nombre_archivo = QLabel("Nombre del archivo:")
        self.lbl_nombre_archivo.setStyleSheet(f"color: {self.COLOR_TEXTO_SUAVE}; font-size: 13px;")

        self.txt_nombre_archivo = QLineEdit()
        self.txt_nombre_archivo.setText(self.logica.obtener_nombre_archivo_actual())
        self.txt_nombre_archivo.setPlaceholderText("Ej. ArchivoTotal1")

        self.lbl_cuantas_por_hoja = QLabel("Imagenes por hoja:")
        self.lbl_cuantas_por_hoja.setStyleSheet(f"color: {self.COLOR_TEXTO_SUAVE}; font-size: 13px;")

        self.txt_cuantas_por_hoja = QSpinBox()
        self.txt_cuantas_por_hoja.setRange(1, 999)
        self.txt_cuantas_por_hoja.setValue(2)

        self.btn_preview = QPushButton("Generar preview")
        self.btn_preview.setStyleSheet(f"background-color: {self.COLOR_INPUT}; color: {self.COLOR_TEXTO};")
        self.btn_preview.clicked.connect(self.generar_preview)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)

        self.btn_guardar_word = QPushButton("Guardar Word editable")
        self.btn_guardar_word.setStyleSheet(f"background-color: {self.COLOR_MORADO}; color: white;")
        self.btn_guardar_word.clicked.connect(self.guardar_word)
        self.btn_guardar_word.setEnabled(False)

        self.btn_guardar_pdf = QPushButton("Guardar PDF")
        self.btn_guardar_pdf.setStyleSheet(f"background-color: {self.COLOR_PRIMARIO}; color: white;")
        self.btn_guardar_pdf.clicked.connect(self.guardar_pdf)
        self.btn_guardar_pdf.setEnabled(False)

        panel_izquierdo.addWidget(self.btn_cargar)
        panel_izquierdo.addWidget(self.btn_borrar)
        panel_izquierdo.addSpacing(7)
        panel_izquierdo.addWidget(self.lbl_nombre_archivo)
        panel_izquierdo.addWidget(self.txt_nombre_archivo)
        panel_izquierdo.addWidget(self.lbl_cuantas_por_hoja)
        panel_izquierdo.addWidget(self.txt_cuantas_por_hoja)
        panel_izquierdo.addWidget(self.btn_preview)
        panel_izquierdo.addWidget(self.progress_bar)
        panel_izquierdo.addStretch()
        panel_izquierdo.addWidget(self.btn_guardar_word)
        panel_izquierdo.addWidget(self.btn_guardar_pdf)

        panel_derecho = QVBoxLayout()
        panel_derecho.setSpacing(10)

        self.lbl_numero_imagenes = QLabel("Numero de imagenes: 0")
        self.lbl_numero_imagenes.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_numero_imagenes.setStyleSheet(
            "font-size: 20px; font-weight: bold; margin-bottom: 4px;"
        )

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.contenedor_hojas = QWidget()
        self.contenedor_hojas.setStyleSheet(f"background-color: {self.COLOR_PREVIEW};")

        self.layout_hojas = QVBoxLayout(self.contenedor_hojas)
        self.layout_hojas.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.layout_hojas.setSpacing(18)
        self.layout_hojas.setContentsMargins(20, 20, 20, 20)

        self.agregar_mensaje_preview("Carga imagenes y genera el preview para ver el diseno", self.COLOR_TEXTO_SUAVE)

        self.scroll_area.setWidget(self.contenedor_hojas)

        panel_derecho.addWidget(self.lbl_numero_imagenes)
        panel_derecho.addWidget(self.scroll_area, 1)

        layout_principal.addWidget(panel_izquierdo_frame, 26)
        layout_principal.addLayout(panel_derecho, 74)

    def limpiar_preview_visual(self):
        while self.layout_hojas.count():
            item = self.layout_hojas.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def agregar_mensaje_preview(self, texto, color):
        self.limpiar_preview_visual()

        lbl = QLabel(texto)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(
            f"color: {color}; font-size: 18px; font-weight: bold; margin-top: 50px;"
        )

        self.layout_hojas.addWidget(lbl)

    def cargar_imagenes(self):
        archivos, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar Imagenes",
            "",
            "Imagenes (*.jpg *.jpeg *.png *.bmp *.webp)"
        )

        if not archivos:
            return

        cantidad_validas, cantidad_danadas = self.logica.cargar_imagenes(archivos)
        self.actualizar_estado_despues_de_cambios()

        if cantidad_validas > 0:
            self.agregar_mensaje_preview(
                "Imagenes cargadas con exito, esperando instrucciones.",
                self.COLOR_PRIMARIO
            )

        mensaje = f"Se cargaron {cantidad_validas} imagenes correctamente."

        if cantidad_danadas > 0:
            mensaje += f"\nSe ignoraron {cantidad_danadas} imagenes danadas o no validas."

        QMessageBox.information(self, "Resultado de carga", mensaje)

    def actualizar_estado_despues_de_cambios(self):
        total = len(self.logica.rutas_imagenes)

        self.lbl_numero_imagenes.setText(f"Numero de imagenes: {total}")
        self.btn_borrar.setEnabled(total > 0)
        self.btn_guardar_pdf.setEnabled(False)
        self.btn_guardar_word.setEnabled(False)
        self.progress_bar.setValue(0)

        if total == 0:
            self.agregar_mensaje_preview(
                "Carga imagenes y genera el preview para ver el diseno",
                self.COLOR_TEXTO_SUAVE
            )

    def obtener_fotos_por_hoja(self):
        return self.txt_cuantas_por_hoja.value()

    def obtener_nombre_base_archivo(self):
        nombre = self.txt_nombre_archivo.text().strip()

        if not nombre:
            QMessageBox.warning(self, "Error", "Ingresa un nombre para el archivo.")
            return None

        caracteres_invalidos = ['\\', '/', ':', '*', '?', '"', '<', '>', '|']

        for caracter in caracteres_invalidos:
            if caracter in nombre:
                QMessageBox.warning(
                    self,
                    "Nombre invalido",
                    "El nombre del archivo no puede contener: \\ / : * ? \" < > |"
                )
                return None

        nombre = os.path.splitext(nombre)[0]
        return nombre

    def generar_preview(self):
        if not self.logica.rutas_imagenes:
            QMessageBox.warning(self, "Error", "Primero debes cargar imagenes.")
            return

        fotos_por_hoja = self.obtener_fotos_por_hoja()

        self.btn_preview.setEnabled(False)
        self.btn_guardar_pdf.setEnabled(False)
        self.btn_guardar_word.setEnabled(False)
        self.progress_bar.setValue(0)

        try:
            self.logica.procesar_hojas(
                fotos_por_hoja,
                callback_progreso=self.actualizar_progreso
            )

            self.renderizar_preview()

            total_hojas = len(self.logica.previews_hojas)
            texto_hojas = "Hoja" if total_hojas == 1 else "Hojas"

            self.lbl_numero_imagenes.setText(
                f"Numero de imagenes: {len(self.logica.rutas_imagenes)} ({total_hojas} {texto_hojas} en total)"
            )

            hay_hojas = total_hojas > 0
            self.btn_guardar_pdf.setEnabled(hay_hojas)
            self.btn_guardar_word.setEnabled(hay_hojas)

        finally:
            self.btn_preview.setEnabled(True)

    def actualizar_progreso(self, valor_actual, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(valor_actual)
        QApplication.processEvents()

    def renderizar_preview(self):
        self.limpiar_preview_visual()

        for i, preview_pil in enumerate(self.logica.previews_hojas):
            pixmap = self.logica.crear_pixmap_desde_pil(preview_pil)

            lbl_titulo_hoja = QLabel(f"Hoja {i + 1}")
            lbl_titulo_hoja.setStyleSheet(
                f"color: {self.COLOR_TEXTO}; font-weight: bold; font-size: 13px; border: none;"
            )
            lbl_titulo_hoja.setAlignment(Qt.AlignmentFlag.AlignCenter)

            lbl_hoja = QLabel()
            lbl_hoja.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_hoja.setPixmap(pixmap)
            lbl_hoja.setStyleSheet(
                f"border: 2px solid {self.COLOR_BORDE}; background-color: white;"
            )

            self.layout_hojas.addWidget(lbl_titulo_hoja)
            self.layout_hojas.addWidget(lbl_hoja)

    def construir_ruta_guardado(self, extension, titulo_dialogo):
        nombre_base = self.obtener_nombre_base_archivo()

        if nombre_base is None:
            return None

        ruta_sugerida = os.path.join(
            os.path.expanduser("~"),
            "Desktop",
            f"{nombre_base}.{extension}"
        )

        filtro = f"Archivos {extension.upper()} (*.{extension})"

        ruta_guardar, _ = QFileDialog.getSaveFileName(
            self,
            titulo_dialogo,
            ruta_sugerida,
            filtro
        )

        if not ruta_guardar:
            return None

        if not ruta_guardar.lower().endswith(f".{extension}"):
            ruta_guardar += f".{extension}"

        return ruta_guardar

    def guardar_pdf(self):
        if not self.logica.paginas_pdf:
            QMessageBox.warning(self, "Error", "Primero genera el preview.")
            return

        ruta_guardar = self.construir_ruta_guardado(
            "pdf",
            "Guardar PDF Listo para Imprimir"
        )

        if ruta_guardar is None:
            return

        espacio_ok, espacio_libre, estimado = self.logica.verificar_espacio_disco(ruta_guardar)

        if not espacio_ok:
            QMessageBox.warning(
                self,
                "Espacio insuficiente",
                f"No hay suficiente espacio libre para guardar el PDF.\n\n"
                f"Espacio libre: {espacio_libre / 1_000_000:.2f} MB\n"
                f"Espacio estimado necesario: {estimado / 1_000_000:.2f} MB"
            )
            return

        try:
            self.logica.guardar_pdf(ruta_guardar)

            QMessageBox.information(
                self,
                "Completado",
                f"PDF guardado con exito en:\n{ruta_guardar}"
            )

            self.logica.avanzar_contador_archivo()
            self.txt_nombre_archivo.setText(self.logica.obtener_nombre_archivo_actual())

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo compilar el archivo PDF:\n{e}"
            )

    def guardar_word(self):
        if not self.logica.rutas_imagenes:
            QMessageBox.warning(self, "Error", "Primero debes cargar imagenes.")
            return

        ruta_guardar = self.construir_ruta_guardado(
            "docx",
            "Guardar Word Editable"
        )

        if ruta_guardar is None:
            return

        try:
            self.logica.guardar_word_editable(
                ruta_guardar,
                self.obtener_fotos_por_hoja()
            )

            QMessageBox.information(
                self,
                "Completado",
                f"Word editable guardado con exito en:\n{ruta_guardar}"
            )

            self.logica.avanzar_contador_archivo()
            self.txt_nombre_archivo.setText(self.logica.obtener_nombre_archivo_actual())

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo crear el Word editable:\n{e}"
            )

    def abrir_menu_borrar_imagenes(self):
        if not self.logica.rutas_imagenes:
            QMessageBox.information(self, "Sin imagenes", "No hay imagenes cargadas.")
            return

        dialogo = QDialog(self)
        dialogo.setWindowTitle("Borrar imagenes cargadas")
        dialogo.resize(800, 600)
        dialogo.setStyleSheet(f"""
            QDialog {{
                background-color: {self.COLOR_FONDO};
                color: {self.COLOR_TEXTO};
            }}

            QLabel {{
                color: {self.COLOR_TEXTO};
                border: none;
            }}

            QPushButton {{
                border: none;
                border-radius: 8px;
                padding: 6px;
                font-weight: bold;
            }}

            QScrollArea {{
                background-color: {self.COLOR_PREVIEW};
                border: 1px solid {self.COLOR_BORDE};
                border-radius: 10px;
            }}
        """)

        layout_principal = QVBoxLayout(dialogo)

        titulo = QLabel("Selecciona la X para quitar una imagen")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px; border: none;")

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        contenedor = QWidget()
        contenedor.setStyleSheet(f"background-color: {self.COLOR_PREVIEW};")

        grid = QGridLayout(contenedor)
        grid.setSpacing(15)

        scroll.setWidget(contenedor)

        def reconstruir_grid():
            while grid.count():
                item = grid.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()

            columnas = 4

            for indice, ruta in enumerate(self.logica.rutas_imagenes):
                tarjeta = QWidget()
                tarjeta.setStyleSheet(f"""
                    QWidget {{
                        background-color: {self.COLOR_PANEL};
                        border: 1px solid {self.COLOR_BORDE};
                        border-radius: 10px;
                    }}

                    QLabel {{
                        border: none;
                    }}
                """)

                layout_tarjeta = QVBoxLayout(tarjeta)
                layout_tarjeta.setAlignment(Qt.AlignmentFlag.AlignCenter)

                lbl_img = QLabel()
                lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl_img.setStyleSheet("border: none;")

                try:
                    pixmap = self.logica.crear_miniatura_pixmap(ruta)
                    lbl_img.setPixmap(pixmap)
                except Exception:
                    lbl_img.setText("Imagen no valida")
                    lbl_img.setStyleSheet(f"color: {self.COLOR_ALERTA}; border: none;")

                nombre = QLabel(os.path.basename(ruta))
                nombre.setAlignment(Qt.AlignmentFlag.AlignCenter)
                nombre.setWordWrap(True)
                nombre.setStyleSheet(f"color: {self.COLOR_TEXTO_SUAVE}; font-size: 11px; border: none;")

                btn_x = QPushButton("X")
                btn_x.setFixedWidth(40)
                btn_x.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {self.COLOR_ALERTA};
                        color: white;
                        border-radius: 8px;
                        font-weight: bold;
                    }}

                    QPushButton:hover {{
                        background-color: #DC2626;
                    }}
                """)

                btn_x.clicked.connect(lambda _, i=indice: eliminar_y_actualizar(i))

                layout_tarjeta.addWidget(lbl_img)
                layout_tarjeta.addWidget(nombre)
                layout_tarjeta.addWidget(btn_x, alignment=Qt.AlignmentFlag.AlignCenter)

                fila = indice // columnas
                columna = indice % columnas

                grid.addWidget(tarjeta, fila, columna)

        def eliminar_y_actualizar(indice):
            eliminado = self.logica.eliminar_imagen_por_indice(indice)

            if eliminado:
                self.actualizar_estado_despues_de_cambios()
                reconstruir_grid()

                if self.logica.rutas_imagenes:
                    self.agregar_mensaje_preview(
                        "Imagenes cargadas con exito, esperando instrucciones.",
                        self.COLOR_PRIMARIO
                    )
                else:
                    dialogo.accept()

        btn_cerrar = QPushButton("Cerrar")
        btn_cerrar.setStyleSheet(f"background-color: {self.COLOR_SECUNDARIO}; color: white;")
        btn_cerrar.clicked.connect(dialogo.accept)

        layout_principal.addWidget(titulo)
        layout_principal.addWidget(scroll, 1)
        layout_principal.addWidget(btn_cerrar)

        reconstruir_grid()
        dialogo.exec()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = VistaImagenes()
    ventana.show()
    sys.exit(app.exec())

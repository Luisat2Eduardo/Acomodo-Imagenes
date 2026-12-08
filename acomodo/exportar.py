"""Genera las hojas: vista previa, PDF y Word editable. Sin interfaz gráfica.

Las funciones largas aceptan `progreso(actual, total)` para informar el avance.
"""
import os
import shutil
import tempfile

from PIL import Image

from . import config
from .maquetacion import abrir_imagen, calcular_cuadros, dividir_en_hojas, preparar_imagen


def _avisar(progreso, actual, total):
    if progreso:
        progreso(actual, total)


def renderizar_hoja(rutas_hoja, opciones, escala=1.0):
    """Dibuja una hoja con sus fotos. escala < 1 genera una versión reducida (vista previa)."""
    ancho_hoja = round(config.ANCHO_HOJA * escala)
    alto_hoja = round(config.ALTO_HOJA * escala)
    lienzo = Image.new("RGB", (ancho_hoja, alto_hoja), "white")
    cuadros = calcular_cuadros(opciones.fotos_por_hoja, ancho_hoja, alto_hoja,
                               round(config.MARGEN * escala))

    for ruta, cuadro in zip(rutas_hoja, cuadros):
        try:
            img = abrir_imagen(ruta, (cuadro.ancho, cuadro.alto) if escala < 1 else None)
            foto = preparar_imagen(img, cuadro.ancho, cuadro.alto, opciones)
            # Centrada dentro de su cuadro
            x = cuadro.x + (cuadro.ancho - foto.width) // 2
            y = cuadro.y + (cuadro.alto - foto.height) // 2
            lienzo.paste(foto, (x, y))
        except Exception as e:
            print(f"Error procesando {ruta}: {e}")
    return lienzo


def contar_hojas(total_fotos, fotos_por_hoja):
    return -(-total_fotos // fotos_por_hoja)


def generar_previews(rutas, opciones, progreso=None):
    """Regresa una imagen pequeña por hoja (no guarda las hojas completas en memoria)."""
    escala = config.PREVIEW_ANCHO / config.ANCHO_HOJA
    hojas = dividir_en_hojas(rutas, opciones.fotos_por_hoja)
    previews = []
    for i, rutas_hoja in enumerate(hojas, start=1):
        previews.append(renderizar_hoja(rutas_hoja, opciones, escala))
        _avisar(progreso, i, len(hojas))
    return previews


def verificar_espacio_disco(ruta_guardar, total_hojas):
    carpeta = os.path.dirname(ruta_guardar) or os.getcwd()
    libre = shutil.disk_usage(carpeta).free
    estimado = total_hojas * config.TAMANO_ESTIMADO_POR_HOJA
    return libre >= estimado, libre, estimado


def guardar_pdf(rutas, opciones, ruta_guardar, progreso=None):
    """Genera el PDF hoja por hoja, así solo hay una hoja completa en memoria a la vez."""
    hojas = dividir_en_hojas(rutas, opciones.fotos_por_hoja)
    if not hojas:
        raise ValueError("No hay imágenes para guardar.")

    # Se escribe a un temporal y al final se renombra: si algo falla, no queda un PDF a medias
    ruta_temp = ruta_guardar + ".tmp"
    try:
        for i, rutas_hoja in enumerate(hojas):
            hoja = renderizar_hoja(rutas_hoja, opciones)
            hoja.save(ruta_temp, "PDF", resolution=float(config.DPI),
                      quality=config.CALIDAD_JPEG, append=(i > 0))
            hoja.close()
            _avisar(progreso, i + 1, len(hojas))
        os.replace(ruta_temp, ruta_guardar)
    finally:
        if os.path.exists(ruta_temp):
            os.remove(ruta_temp)
    return ruta_guardar


def guardar_word(rutas, opciones, ruta_guardar, progreso=None):
    """Word con una tabla por hoja; cada foto es una imagen que se puede mover o cambiar."""
    try:
        from docx import Document
        from docx.enum.section import WD_ORIENT
        from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Inches, Pt
    except ImportError:
        raise ImportError("Falta instalar python-docx. Ejecuta: pip install python-docx")

    hojas = dividir_en_hojas(rutas, opciones.fotos_por_hoja)
    if not hojas:
        raise ValueError("No hay imágenes para guardar.")

    pulgadas = lambda px: Inches(px / config.DPI)  # noqa: E731
    margen = config.MARGEN
    cuadros = calcular_cuadros(opciones.fotos_por_hoja)
    columnas = len({c.x for c in cuadros})
    filas = len({c.y for c in cuadros})
    ancho_celda = (config.ANCHO_HOJA - 2 * margen) / columnas
    # Un poco menos de alto para que el salto de página no se pase a una hoja en blanco
    alto_celda = (config.ALTO_HOJA - 2 * margen - 60) / filas

    doc = Document()
    seccion = doc.sections[0]
    seccion.orientation = WD_ORIENT.PORTRAIT
    seccion.page_width = pulgadas(config.ANCHO_HOJA)
    seccion.page_height = pulgadas(config.ALTO_HOJA)
    for lado in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(seccion, lado, pulgadas(margen))

    def sin_espacios(parrafo, tamano_letra=None):
        formato = parrafo.paragraph_format
        formato.space_before = formato.space_after = Pt(0)
        formato.line_spacing = 1
        if tamano_letra:
            for run in parrafo.runs:
                run.font.size = Pt(tamano_letra)

    def celdas_sin_margen(tabla):
        tbl_pr = tabla._tbl.tblPr
        margenes = OxmlElement('w:tblCellMar')
        for lado in ('top', 'left', 'bottom', 'right'):
            elemento = OxmlElement(f'w:{lado}')
            elemento.set(qn('w:w'), '0')
            elemento.set(qn('w:type'), 'dxa')
            margenes.append(elemento)
        tbl_pr.append(margenes)

    with tempfile.TemporaryDirectory() as carpeta_temp:
        for num_hoja, rutas_hoja in enumerate(hojas):
            tabla = doc.add_table(rows=filas, cols=columnas)
            tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
            tabla.autofit = False
            celdas_sin_margen(tabla)
            for fila in tabla.rows:
                fila.height = pulgadas(alto_celda)
                fila.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
                for celda in fila.cells:
                    celda.width = pulgadas(ancho_celda)
                    celda.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    sin_espacios(celda.paragraphs[0])

            for indice, ruta in enumerate(rutas_hoja):
                cuadro = cuadros[indice]
                celda = tabla.cell(indice // columnas, indice % columnas)
                parrafo = celda.paragraphs[0]
                parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
                try:
                    # El cuadro se ajusta al alto de celda reducido
                    alto = min(cuadro.alto, int(alto_celda * (1 - config.ESPACIADO_RELATIVO)))
                    foto = preparar_imagen(abrir_imagen(ruta), cuadro.ancho, alto, opciones)
                    ruta_temp = os.path.join(carpeta_temp, f"imagen_{num_hoja}_{indice}.jpg")
                    foto.save(ruta_temp, "JPEG", quality=config.CALIDAD_JPEG, dpi=(config.DPI, config.DPI))
                    parrafo.add_run().add_picture(ruta_temp, width=pulgadas(foto.width),
                                                  height=pulgadas(foto.height))
                except Exception as e:
                    parrafo.add_run(f"Error con la imagen: {e}")

            # Párrafo mínimo después de la tabla (Word lo exige); lleva el salto de página
            parrafo = doc.add_paragraph()
            if num_hoja < len(hojas) - 1:
                parrafo.add_run().add_break(WD_BREAK.PAGE)
            sin_espacios(parrafo, tamano_letra=1)

            _avisar(progreso, num_hoja + 1, len(hojas))

        doc.save(ruta_guardar)
    return ruta_guardar

"""Cálculo de la cuadrícula y preparación de cada foto. Sin interfaz gráfica."""
import math
from dataclasses import dataclass

from PIL import Image, ImageOps

from . import config


@dataclass(frozen=True)
class Opciones:
    fotos_por_hoja: int = 2
    modo: str = config.MODO_AJUSTAR
    girar_automatico: bool = True


@dataclass(frozen=True)
class Cuadro:
    """Espacio de una foto dentro de la hoja (en pixeles de la hoja a 300 DPI)."""
    x: int
    y: int
    ancho: int
    alto: int


def calcular_distribucion(cantidad_por_hoja):
    """Regresa (columnas, filas) para la cantidad de fotos por hoja."""
    if cantidad_por_hoja <= 1:
        return 1, 1
    if cantidad_por_hoja == 2:
        return 1, 2
    if cantidad_por_hoja == 3:
        return 1, 3
    columnas = max(1, math.ceil(math.sqrt(cantidad_por_hoja * 0.75)))
    filas = math.ceil(cantidad_por_hoja / columnas)
    return columnas, filas


def calcular_cuadros(fotos_por_hoja, ancho_hoja=config.ANCHO_HOJA, alto_hoja=config.ALTO_HOJA,
                     margen=config.MARGEN):
    """Lista de cuadros (de izquierda a derecha, de arriba a abajo) para una hoja."""
    columnas, filas = calcular_distribucion(fotos_por_hoja)
    ancho_celda = (ancho_hoja - 2 * margen) / columnas
    alto_celda = (alto_hoja - 2 * margen) / filas
    espacio = int(min(ancho_celda, alto_celda) * config.ESPACIADO_RELATIVO)

    cuadros = []
    for f in range(filas):
        for c in range(columnas):
            if len(cuadros) >= fotos_por_hoja:
                return cuadros
            cuadros.append(Cuadro(
                x=int(margen + c * ancho_celda + espacio / 2),
                y=int(margen + f * alto_celda + espacio / 2),
                ancho=int(ancho_celda - espacio),
                alto=int(alto_celda - espacio),
            ))
    return cuadros


def dividir_en_hojas(rutas, fotos_por_hoja):
    """Agrupa las rutas en listas de fotos_por_hoja."""
    return [rutas[i:i + fotos_por_hoja] for i in range(0, len(rutas), fotos_por_hoja)]


def debe_girar(ancho_img, alto_img, ancho_cuadro, alto_cuadro):
    """True si la foto y el cuadro tienen orientación distinta (horizontal vs vertical)."""
    if ancho_img == alto_img or ancho_cuadro == alto_cuadro:
        return False
    return (ancho_img > alto_img) != (ancho_cuadro > alto_cuadro)


def abrir_imagen(ruta, tamano_objetivo=None):
    """Abre la foto, corrige la orientación del celular (EXIF) y la convierte a RGB."""
    img = Image.open(ruta)
    if tamano_objetivo:
        # En JPEG decodifica a menor resolución si sobra (mucho más rápido para la vista previa)
        img.draft('RGB', tamano_objetivo)
    img = ImageOps.exif_transpose(img)
    if img.mode in ('RGBA', 'LA', 'P'):
        # Fondo blanco para PNG con transparencia
        img = img.convert('RGBA')
        fondo = Image.new('RGB', img.size, 'white')
        fondo.paste(img, mask=img.split()[-1])
        return fondo
    return img.convert('RGB')


def preparar_imagen(img, ancho, alto, opciones):
    """Gira, escala y/o recorta la foto para el cuadro SIN deformarla."""
    if opciones.girar_automatico and debe_girar(img.width, img.height, ancho, alto):
        img = img.transpose(Image.Transpose.ROTATE_90)

    if opciones.modo == config.MODO_RELLENAR:
        return ImageOps.fit(img, (ancho, alto), Image.Resampling.LANCZOS)

    escala = min(ancho / img.width, alto / img.height)
    nuevo = (max(1, round(img.width * escala)), max(1, round(img.height * escala)))
    return img.resize(nuevo, Image.Resampling.LANCZOS)

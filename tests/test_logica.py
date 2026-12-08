"""Pruebas de la lógica (no necesitan interfaz gráfica). Ejecutar con: pytest"""
import os

import pytest
from PIL import Image

from acomodo import config, exportar
from acomodo.imagenes import ListaImagenes
from acomodo.maquetacion import (Opciones, calcular_cuadros, calcular_distribucion, debe_girar,
                                 dividir_en_hojas, preparar_imagen)


@pytest.fixture
def fotos(tmp_path):
    rutas = []
    for nombre, tam in (("h.jpg", (400, 300)), ("v.jpg", (300, 400)), ("c.png", (200, 200))):
        ruta = tmp_path / nombre
        Image.new("RGB", tam, "red").save(ruta)
        rutas.append(str(ruta))
    (tmp_path / "rota.jpg").write_bytes(b"no es imagen")
    return tmp_path, rutas


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6, 8, 9, 12, 20])
def test_cuadros_dentro_de_la_hoja(n):
    cuadros = calcular_cuadros(n)
    assert len(cuadros) == n
    for c in cuadros:
        assert c.x >= config.MARGEN and c.y >= config.MARGEN
        assert c.x + c.ancho <= config.ANCHO_HOJA - config.MARGEN
        assert c.y + c.alto <= config.ALTO_HOJA - config.MARGEN


def test_distribucion_alcanza():
    for n in range(1, 40):
        columnas, filas = calcular_distribucion(n)
        assert columnas * filas >= n


def test_dividir_en_hojas():
    assert dividir_en_hojas(list("abcde"), 2) == [["a", "b"], ["c", "d"], ["e"]]
    assert exportar.contar_hojas(5, 2) == 3


def test_debe_girar():
    assert debe_girar(400, 300, 100, 200)
    assert not debe_girar(400, 300, 200, 100)
    assert not debe_girar(300, 300, 100, 200)


@pytest.mark.parametrize("girar", [True, False])
def test_ajustar_no_deforma(girar):
    img = Image.new("RGB", (400, 300))
    foto = preparar_imagen(img, 200, 500, Opciones(1, config.MODO_AJUSTAR, girar))
    assert foto.width <= 200 and foto.height <= 500
    original = 300 / 400 if girar else 400 / 300  # girada queda vertical
    assert abs(foto.width / foto.height - original) < 0.02


def test_rellenar_llena_el_cuadro():
    foto = preparar_imagen(Image.new("RGB", (400, 300)), 250, 120, Opciones(1, config.MODO_RELLENAR, False))
    assert foto.size == (250, 120)


def test_lista_valida_repetidas_y_orden(fotos):
    carpeta, rutas = fotos
    lista = ListaImagenes()
    assert lista.agregar([str(carpeta)]) == (3, 1, 0)
    assert lista.agregar([rutas[0]]) == (0, 0, 1)
    primero = lista.rutas[0]
    assert lista.mover(0, 2) and lista.rutas[2] == primero
    assert lista.quitar(0) and len(lista) == 2


def test_pdf_y_word(fotos, tmp_path):
    _, rutas = fotos
    opciones = Opciones(2, config.MODO_AJUSTAR, True)
    pdf = exportar.guardar_pdf(rutas, opciones, str(tmp_path / "salida.pdf"))
    with open(pdf, "rb") as f:
        assert f.read(5) == b"%PDF-"
    assert not os.path.exists(pdf + ".tmp")
    docx = exportar.guardar_word(rutas, opciones, str(tmp_path / "salida.docx"))
    from docx import Document
    assert len(Document(docx).tables) == 2

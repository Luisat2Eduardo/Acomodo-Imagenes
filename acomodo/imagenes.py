"""Lista de imágenes cargadas: agregar, validar, quitar y reordenar. Sin interfaz gráfica."""
import os

from PIL import Image

from . import config


def es_imagen(ruta):
    return ruta.lower().endswith(config.EXTENSIONES)


def expandir_rutas(rutas):
    """Convierte carpetas en la lista de imágenes que contienen (ordenadas por nombre)."""
    resultado = []
    for ruta in rutas:
        if os.path.isdir(ruta):
            for nombre in sorted(os.listdir(ruta), key=str.lower):
                completa = os.path.join(ruta, nombre)
                if os.path.isfile(completa) and es_imagen(completa):
                    resultado.append(completa)
        elif es_imagen(ruta):
            resultado.append(ruta)
    return resultado


def es_valida(ruta):
    try:
        with Image.open(ruta) as img:
            img.verify()
        return True
    except Exception:
        return False


class ListaImagenes:
    def __init__(self):
        self.rutas = []

    def __len__(self):
        return len(self.rutas)

    def agregar(self, rutas):
        """Agrega imágenes válidas al final. Regresa (agregadas, dañadas, repetidas)."""
        agregadas = danadas = repetidas = 0
        for ruta in expandir_rutas(rutas):
            if ruta in self.rutas:
                repetidas += 1
            elif es_valida(ruta):
                self.rutas.append(ruta)
                agregadas += 1
            else:
                danadas += 1
        return agregadas, danadas, repetidas

    def quitar(self, indice):
        if 0 <= indice < len(self.rutas):
            self.rutas.pop(indice)
            return True
        return False

    def mover(self, indice, destino):
        """Mueve la imagen de la posición indice a destino."""
        if 0 <= indice < len(self.rutas) and 0 <= destino < len(self.rutas) and indice != destino:
            self.rutas.insert(destino, self.rutas.pop(indice))
            return True
        return False

    def limpiar(self):
        self.rutas.clear()

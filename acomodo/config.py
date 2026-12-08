"""Constantes de la aplicación."""

# Hoja carta a 300 DPI (8.5 x 11 pulgadas)
DPI = 300
ANCHO_HOJA = 2550
ALTO_HOJA = 3300
MARGEN = 100                 # ~1/3 de pulgada
ESPACIADO_RELATIVO = 0.04    # Separación entre fotos, relativa al tamaño del cuadro

# Vista previa
PREVIEW_ANCHO = 750

# Miniaturas del administrador de imágenes
MINIATURA = 140

# Calidad JPEG dentro del PDF y del Word
CALIDAD_JPEG = 92

# Estimado para revisar espacio en disco
TAMANO_ESTIMADO_POR_HOJA = 3_000_000

EXTENSIONES = ('.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tif', '.tiff', '.gif')

# Modos de acomodo
MODO_AJUSTAR = 'ajustar'     # Foto completa, puede dejar bordes blancos
MODO_RELLENAR = 'rellenar'   # Llena el cuadro recortando lo que sobra

# Nombre con el que se guardan las preferencias (QSettings)
ORGANIZACION_CONFIG = "MiPapeleria"
APLICACION_CONFIG = "AcomodoImagenes"

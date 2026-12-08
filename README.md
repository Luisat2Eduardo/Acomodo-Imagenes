# Acomodo de Imágenes

Organizador de fotos para impresión en el mostrador de la papelería: acomoda las fotos de los clientes en hojas carta a 300 DPI y las exporta a **PDF** listo para imprimir o a **Word** editable.

## Funciones

- Agregar imágenes con el botón o **arrastrando** archivos o carpetas a la ventana.
- Elegir cuántas imágenes van por hoja; la vista previa se actualiza sola.
- **Ajustar** (foto completa, sin deformar) o **rellenar** (llena el cuadro recortando las orillas).
- **Girar automáticamente** las fotos para aprovechar mejor el espacio.
- Corrige la orientación de las fotos tomadas con celular (EXIF) y pone fondo blanco a PNG transparentes.
- Reordenar y quitar imágenes antes de guardar.
- Ignora archivos dañados o repetidos y revisa el espacio en disco antes de guardar.
- Recuerda las opciones, la última carpeta y el número consecutivo del archivo (`ArchivoTotal1`, `ArchivoTotal2`...).

## Estructura

```
main.py                  Punto de entrada
acomodo/
  config.py              Constantes (tamaño de hoja, DPI, calidad, extensiones)
  maquetacion.py         Cuadrícula, giro, ajustar/rellenar (sin interfaz)
  imagenes.py            Lista de imágenes: agregar, validar, ordenar, quitar (sin interfaz)
  exportar.py            Vista previa, PDF y Word (sin interfaz)
  vista.py               Ventana principal (PyQt6)
  dialogo_imagenes.py    Ventana para ordenar y quitar imágenes
  tareas.py              Hilos para que la ventana no se congele
  preferencias.py        Opciones que se recuerdan entre usos
  conversion.py          Conversión de imágenes Pillow -> Qt
  estilos.py             Colores y estilos
tests/                   Pruebas de la lógica (pytest)
```

## Uso

```
pip install -r requirements.txt
python main.py
```

Pruebas: `pip install pytest` y luego `pytest`.

Ejecutable para Windows: `pip install pyinstaller` y luego `pyinstaller AcomodoImagenes.spec` (queda en `dist/`).

## Linux Mint

```
sudo apt install git
git clone https://github.com/Luisat2Eduardo/Acomodo-Imagenes.git
cd Acomodo-Imagenes
bash instalar_linux.sh
```

El script instala las dependencias y crea el acceso **"Acomodo de Imágenes"** en el menú. También aparece en el explorador de archivos: selecciona fotos o una carpeta → clic derecho → **Abrir con** → Acomodo de Imágenes.

Para actualizar: `git pull` dentro de la carpeta (no la muevas después de instalar; si la mueves, vuelve a correr el script).

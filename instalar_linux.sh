#!/usr/bin/env bash
# Instala el Organizador de Fotos en Linux Mint: dependencias, entorno virtual
# y acceso en el menú de aplicaciones (también aparece en "Abrir con" de las imágenes).
# Uso:  bash instalar_linux.sh
set -e

CARPETA="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$CARPETA/.venv/bin/python"
MENU="$HOME/.local/share/applications"

echo "==> Instalando paquetes del sistema (pedirá tu contraseña)"
sudo apt install -y python3-venv libxcb-cursor0

echo "==> Creando entorno virtual e instalando dependencias"
python3 -m venv "$CARPETA/.venv"
"$PYTHON" -m pip install --upgrade pip -q
"$PYTHON" -m pip install -r "$CARPETA/requirements.txt" -q

echo "==> Creando acceso en el menú de aplicaciones"
mkdir -p "$MENU"
cat > "$MENU/acomodo-imagenes.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Acomodo de Imágenes
GenericName=Organizador de fotos para imprimir
Comment=Acomoda fotos en hojas carta y exporta a PDF o Word
Exec="$PYTHON" "$CARPETA/main.py" %F
Path=$CARPETA
Icon=$CARPETA/gato.png
Terminal=false
Categories=Graphics;Office;
MimeType=image/jpeg;image/png;image/bmp;image/webp;image/tiff;image/gif;inode/directory;
DESKTOP
update-desktop-database "$MENU" 2>/dev/null || true

echo
echo "Listo. Busca 'Acomodo de Imágenes' en el menú de Mint."
echo "También puedes seleccionar fotos en el explorador > clic derecho > Abrir con > Acomodo de Imágenes."

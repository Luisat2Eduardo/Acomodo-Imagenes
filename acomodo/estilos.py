"""Colores y hojas de estilo de la interfaz."""
FONDO = "#1E1E2E"
PANEL = "#252538"
PREVIEW = "#242436"
TEXTO = "#F5F5F5"
TEXTO_SUAVE = "#C7C7D9"
PRIMARIO = "#22C55E"
SECUNDARIO = "#3B82F6"
ALERTA = "#EF4444"
MORADO = "#8B5CF6"
BORDE = "#3F3F55"
INPUT = "#313145"

GENERAL = f"""
    QWidget {{ background-color: {FONDO}; color: {TEXTO}; font-family: Arial; }}
    QPushButton {{ border: none; border-radius: 8px; padding: 11px; font-weight: bold; font-size: 14px; }}
    QPushButton:disabled {{ background-color: {INPUT}; color: #77778A; }}
    QLineEdit, QSpinBox, QComboBox {{
        background-color: {INPUT}; color: {TEXTO}; border: 1px solid {BORDE};
        border-radius: 8px; padding: 9px; font-size: 14px;
    }}
    QComboBox QAbstractItemView {{ background-color: {INPUT}; selection-background-color: {SECUNDARIO}; }}
    QSpinBox::up-button, QSpinBox::down-button {{ width: 28px; }}
    QCheckBox {{ font-size: 13px; color: {TEXTO_SUAVE}; spacing: 8px; }}
    QLabel {{ color: {TEXTO}; border: none; background: transparent; }}
    QCheckBox {{ background: transparent; }}
    QScrollArea {{ background-color: {PREVIEW}; border: 1px solid {BORDE}; border-radius: 10px; }}
    QProgressBar {{
        border: 1px solid {BORDE}; border-radius: 8px; text-align: center;
        background-color: {INPUT}; color: {TEXTO}; height: 24px; font-weight: bold;
    }}
    QProgressBar::chunk {{ background-color: {PRIMARIO}; border-radius: 8px; }}
"""


def boton(color, texto="white"):
    return (f"QPushButton {{ background-color: {color}; color: {texto}; }}"
            f"QPushButton:disabled {{ background-color: {INPUT}; color: #77778A; }}")


ETIQUETA_SUAVE = f"color: {TEXTO_SUAVE}; font-size: 13px;"

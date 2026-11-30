# --- Paleta ---
GREEN = "#84cc16"
GREEN_LIGHT = "#a3e635"
GREEN_HOVER = "rgba(132, 204, 22, 0.14)"
GREEN_SELECTED = "rgba(132, 204, 22, 0.20)"
GREEN_ACTIVE = "rgba(132, 204, 22, 0.28)"
BG = "#080a0f"
BORDER = "#1f2937"
TEXT = "#f3f4f6"
TEXT_MUTED = "#9ca3af"
TEXT_DISABLED = "#4b5563"
DANGER = "#ef4444"
DANGER_HOVER = "rgba(239, 68, 68, 0.22)"

FONT_STACK = 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'

# --- Radios y espaciado (escala de 4 px) ---
RADIUS_CONTAINER = 6
RADIUS_ITEM = 4

# --- Botones ---
BTN_STYLE = f"""
    QPushButton {{ background: transparent; border: none; border-radius: {RADIUS_ITEM}px; }}
    QPushButton:hover {{ background-color: {GREEN_HOVER}; }}
    QPushButton:pressed {{ background-color: {GREEN_SELECTED}; }}
    QPushButton:focus {{ background-color: {GREEN_HOVER}; outline: none; }}
"""
BTN_ACTIVE_STYLE = f"""
    QPushButton {{ background-color: {GREEN_ACTIVE};
                  border: 1px solid {GREEN}; border-radius: {RADIUS_ITEM}px; }}
"""
BTN_CLOSE_STYLE = f"""
    QPushButton {{ background: transparent; border: none; border-radius: {RADIUS_ITEM}px; }}
    QPushButton:hover {{ background-color: {DANGER_HOVER}; }}
"""

# --- Menús contextuales ---
MENU_STYLE = f"""
    QMenu {{
        background-color: {BG};
        color: {TEXT};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_CONTAINER}px;
        padding: 6px;
        font-family: {FONT_STACK};
        font-size: 11px;
    }}
    QMenu::item {{
        padding: 7px 24px 7px 16px;
        margin: 1px 2px;
        border-radius: {RADIUS_ITEM}px;
        background: transparent;
    }}
    QMenu::item:selected {{
        background-color: {GREEN_SELECTED};
        color: {GREEN};
    }}
    QMenu::item:disabled {{
        color: {TEXT_DISABLED};
        background: transparent;
    }}
    QMenu::item:checked {{
        color: {GREEN};
        font-weight: bold;
    }}
    QMenu::separator {{
        height: 1px;
        background: {BORDER};
        margin: 4px 10px;
    }}
    QMenu::indicator {{
        width: 12px;
        height: 12px;
        margin-left: 6px;
    }}
"""

# --- Lista de reproducción ---
LIST_STYLE = f"""
    QListWidget {{
        background-color: {BG};
        color: {TEXT};
        border: none;
        outline: 0;
        font-family: {FONT_STACK};
        font-size: 11px;
    }}
    QListWidget::item {{
        padding: 6px 8px 6px 20px;
        margin: 1px 4px;
        border-radius: {RADIUS_ITEM}px;
    }}
    QListWidget::item:hover {{
        background-color: {GREEN_HOVER};
        color: {GREEN};
    }}
    QListWidget::item:selected {{
        background-color: {GREEN_SELECTED};
        color: {GREEN};
        font-weight: bold;
    }}
    QScrollBar:vertical {{
        background: {BG};
        width: 6px;
        margin: 2px 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {GREEN};
        min-height: 20px;
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {GREEN_LIGHT};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
"""

# --- Tooltips ---
TOOLTIP_STYLE = f"""
    QToolTip {{
        background-color: {BG};
        color: {TEXT};
        border: 1px solid {GREEN};
        padding: 4px 6px;
        border-radius: {RADIUS_ITEM}px;
        font-size: 11px;
    }}
"""

# --- Datos ---
AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".opus", ".aac"}
AUDIO_FILTER = "Audio (*.mp3 *.wav *.ogg *.flac *.m4a *.opus *.aac)"
METADATA_SEQUENCE = [0, 2, 4, 1, 3]  # Orden de rotación de vistas

# --- Dimensiones de la interfaz ---
PLAYLIST_VISIBLE_ROWS = 12
PLAYLIST_ROW_HEIGHT = 34
SEEK_BAND_PX = 4    # Grosor del borde que actúa como barra de progreso (clic = seek)
TIP_HOVER_PX = 8    # Distancia al punto de la punta de la línea para mostrar el indicador
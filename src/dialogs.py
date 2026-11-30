from pathlib import Path
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QWidget, QLabel, QTabWidget, QPushButton
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap

from .translations import UI_TRANSLATIONS

# Obtiene la ruta base del archivo actual y define la ubicación por defecto del logo
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LOGO_PATH = BASE_DIR / "assets" / "logo.png"


class HelpAboutDialog(QDialog):
    def __init__(self, parent=None, logo_path=None, current_lang="Español"):
        super().__init__(parent)
        self.setFixedSize(380, 340)

        target_path = Path(logo_path) if logo_path else DEFAULT_LOGO_PATH
        if not target_path.exists():
            target_path = Path.cwd() / "assets" / "logo.png"

        self.setStyleSheet("""
            QDialog {
                background-color: #080a0f;
                border: 1px solid #84cc16;
            }
            QTabWidget::pane { border: 1px solid #1f2937; background: #0d1117; }
            QTabBar::tab { background: #111827; color: #9ca3af; padding: 4px 10px; }
            QTabBar::tab:selected {
                background: #0d1117; color: #84cc16; font-weight: bold;
                border: 1px solid #84cc16; border-bottom: none;
            }
            QLabel { color: #f3f4f6; }
            QPushButton {
                background-color: #111827; color: #84cc16;
                border: 1px solid #84cc16; border-radius: 4px; padding: 3px 12px;
            }
            QPushButton:hover { background-color: #84cc16; color: #080a0f; }
        """)

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()

        self.tab_shortcuts = QWidget()
        shortcuts_layout = QVBoxLayout(self.tab_shortcuts)
        self.lbl_shortcuts = QLabel()
        self.lbl_shortcuts.setTextFormat(Qt.TextFormat.RichText)
        shortcuts_layout.addWidget(self.lbl_shortcuts)
        self.tabs.addTab(self.tab_shortcuts, "")

        self.tab_about = QWidget()
        about_layout = QHBoxLayout(self.tab_about)
        about_layout.setContentsMargins(12, 12, 12, 12)
        about_layout.setSpacing(14)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(64, 64)
        self.lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap(str(target_path))
        if not pixmap.isNull():
            scaled_pixmap = pixmap.scaled(
                64, 64,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.lbl_logo.setPixmap(scaled_pixmap)

        self.lbl_about = QLabel()
        self.lbl_about.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_about.setWordWrap(True)

        about_layout.addWidget(self.lbl_logo)
        about_layout.addWidget(self.lbl_about, stretch=1)
        self.tabs.addTab(self.tab_about, "")

        layout.addWidget(self.tabs)

        self.btn_close = QPushButton()
        self.btn_close.clicked.connect(self.accept)
        layout.addWidget(self.btn_close, alignment=Qt.AlignmentFlag.AlignRight)

        self.change_language(current_lang)

    def change_language(self, lang_name):
        lang = lang_name if lang_name in UI_TRANSLATIONS else "Español"
        t = UI_TRANSLATIONS[lang]
        self.setWindowTitle(t["help_window_title"])
        self.tabs.setTabText(0, t["help_tab_shortcuts"])
        self.tabs.setTabText(1, t["help_tab_about"])
        self.lbl_shortcuts.setText(t["help_shortcuts_html"])
        self.lbl_about.setText(t["help_about_html"])
        self.btn_close.setText(t["help_btn_close"])
import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QSplashScreen, QMessageBox
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation
from PyQt6.QtGui import QPixmap, QTransform, QIcon, QColor

from src.ui import IguanaWindow
from src.styles import BG


def get_resource_path(relative_path: str) -> Path:
    """Obtiene la ruta absoluta a los recursos, compatible con PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative_path
    return Path(__file__).resolve().parent / relative_path


LOGO_PATH = get_resource_path("assets/logo.png")


class SplashScreen(QSplashScreen):
    def __init__(self, logo_path=None, size=(420, 420), rotation_angle=-90):
        target_path = Path(logo_path) if logo_path else LOGO_PATH
        pixmap = QPixmap(str(target_path))

        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                size[0], size[1],
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            if rotation_angle != 0:
                transform = QTransform().rotate(rotation_angle)
                pixmap = pixmap.transformed(transform, Qt.TransformationMode.SmoothTransformation)

        if pixmap.isNull():
            pixmap = QPixmap(size[0], size[1])
            pixmap.fill(QColor(BG))

        super().__init__(pixmap)

        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowOpacity(1.0)

    def fade_out(self, on_finished_callback=None):
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(800)
        self.animation.setStartValue(1.0)
        self.animation.setEndValue(0.0)

        if on_finished_callback:
            self.animation.finished.connect(on_finished_callback)

        self.animation.finished.connect(self.close)
        self.animation.start()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Iguana")
    app.setWindowIcon(QIcon(str(LOGO_PATH)))

    splash = SplashScreen(size=(420, 420), rotation_angle=-90)
    splash.show()
    app.processEvents()

    window = None

    def create_main_window():
        """Crea la ventana principal mientras el splash aún está visible."""
        global window
        try:
            window = IguanaWindow()
        except Exception as exc:
            QMessageBox.critical(None, "Iguana", f"No se pudo iniciar la aplicación:\n{exc}")
            app.quit()
            return False
        return True

    def show_main_window():
        if window is not None:
            window.show()

    # Crear la ventana antes del fade para que no haya espera al terminar el splash
    if create_main_window():
        QTimer.singleShot(2000, lambda: splash.fade_out(on_finished_callback=show_main_window))

    sys.exit(app.exec())
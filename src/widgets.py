from PyQt6.QtWidgets import QLabel, QSlider, QWidget
from PyQt6.QtCore import Qt, QRectF, QPointF, QTimer, QPoint
from PyQt6.QtGui import QPainter, QPen, QColor, QPixmap, QBrush, QFontMetrics

from .styles import GREEN, BORDER, BG, TEXT


class TrackInfoLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        # Desplazamiento suave del texto (~60 FPS)
        self._offset_x = 0.0
        self._scroll_speed = 0.55  # Píxeles por frame
        self._gap = 45             # Espacio antes de repetir el texto
        self._pause_frames = 45    # Pausa inicial (~0.75 s) antes de deslizar
        self._current_pause = 0

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._advance_marquee)

    def setText(self, text: str):
        clean_text = text.strip()
        if self.text() != clean_text:
            super().setText(clean_text)
            self._offset_x = 0.0
            self._current_pause = self._pause_frames
            self._evaluate_animation_state()
            self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._evaluate_animation_state()

    def _needs_scrolling(self) -> bool:
        if not self.text():
            return False
        fm = QFontMetrics(self.font())
        return fm.horizontalAdvance(self.text()) > (self.width() - 4)

    def _evaluate_animation_state(self):
        if self._needs_scrolling():
            if not self._anim_timer.isActive():
                self._anim_timer.start()
        else:
            if self._anim_timer.isActive():
                self._anim_timer.stop()
            self._offset_x = 0.0

    def _advance_marquee(self):
        if not self._needs_scrolling():
            self._anim_timer.stop()
            self._offset_x = 0.0
            self.update()
            return

        if self._current_pause > 0:
            self._current_pause -= 1
            return

        fm = QFontMetrics(self.font())
        cycle_width = fm.horizontalAdvance(self.text()) + self._gap

        self._offset_x += self._scroll_speed
        if self._offset_x >= cycle_width:
            self._offset_x = 0.0
            self._current_pause = self._pause_frames

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.setFont(self.font())
        painter.setPen(self.palette().windowText().color())

        text = self.text()
        if not text:
            return

        fm = QFontMetrics(self.font())
        y = (self.height() + fm.ascent() - fm.descent()) / 2.0

        if not self._needs_scrolling():
            painter.drawText(QPointF(2.0, y), text)
            return

        cycle_width = fm.horizontalAdvance(text) + self._gap
        x1 = 2.0 - self._offset_x
        x2 = x1 + cycle_width

        painter.drawText(QPointF(x1, y), text)
        if x2 < self.width():
            painter.drawText(QPointF(x2, y), text)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.main_window and hasattr(self.main_window, "cycle_metadata_view"):
                self.main_window.cycle_metadata_view()
        super().mousePressEvent(event)

    def wheelEvent(self, event):
        """Redirige la rueda sobre el título al cambio de pista de la ventana principal."""
        main_win = self.window()
        if hasattr(main_win, "handle_track_scroll"):
            main_win.handle_track_scroll(event)
            event.accept()
        else:
            super().wheelEvent(event)


class CoverArtOverlay(QLabel):
    """Overlay flotante con la carátula ampliada."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.ToolTip |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"""
            background-color: {BG};
            border: 1px solid {GREEN};
            border-radius: 8px;
        """)
        self.setFixedSize(140, 140)
        self.hide()

    def set_cover_pixmap(self, pixmap: QPixmap):
        if pixmap and not pixmap.isNull():
            self.setPixmap(pixmap.scaled(
                128, 128,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
        else:
            self.clear()


class CoverArtWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pixmap = None
        self.overlay = None

    def set_cover(self, pixmap: QPixmap):
        self.pixmap = pixmap
        if self.overlay:
            self.overlay.set_cover_pixmap(pixmap)
        self.update()

    def _ensure_overlay(self):
        if self.overlay is None:
            self.overlay = CoverArtOverlay(self)
            if self.pixmap:
                self.overlay.set_cover_pixmap(self.pixmap)

    def enterEvent(self, event):
        """Muestra el overlay encima o debajo del reproductor según el espacio disponible."""
        self._ensure_overlay()

        if self.pixmap and not self.pixmap.isNull():
            main_window = self.window()
            if main_window:
                global_pos = main_window.mapToGlobal(QPoint(0, 0))
                padding = 4
                x = global_pos.x() + padding

                screen = main_window.screen()
                screen_top = screen.availableGeometry().top() if screen else 0
                space_above = global_pos.y() - screen_top
                overlay_height = self.overlay.height()

                if space_above >= overlay_height + padding:
                    y = global_pos.y() - overlay_height - padding
                else:
                    y = global_pos.y() + main_window.height() + padding

                self.overlay.move(x, y)
                self.overlay.show()

        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.overlay:
            self.overlay.hide()
        super().leaveEvent(event)

    def paintEvent(self, event):
        """Dibuja la miniatura (26x26) en la barra del reproductor."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.pixmap and not self.pixmap.isNull():
            scaled = self.pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            painter.setBrush(QBrush(scaled))
        else:
            painter.setBrush(QBrush(QColor(BORDER)))

        painter.setPen(QPen(QColor(GREEN), 1))
        painter.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 3, 3)


class JumpSlider(QSlider):
    def __init__(self, orientation=Qt.Orientation.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self.setStyleSheet("""
            QSlider { background: transparent; }
            QSlider::groove:horizontal { height: 0px; background: transparent; }
            QSlider::handle:horizontal { width: 0px; height: 0px; background: transparent; }
        """)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            margin = 3.0
            available_width = max(1.0, float(self.width()) - (2 * margin))
            click_x = max(0.0, min(float(event.position().x()) - margin, available_width))

            range_val = self.maximum() - self.minimum()
            self.setValue(self.minimum() + int(round((click_x / available_width) * range_val)))
            event.accept()
        else:
            super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        margin = 3.0
        track_width = rect.width() - (2 * margin)
        track_height = 2.0
        center_y = rect.height() / 2.0

        track_x = margin
        track_y = center_y - (track_height / 2.0)

        painter.setBrush(QBrush(QColor(BORDER)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(track_x, track_y, track_width, track_height), 1, 1)

        range_val = max(1, self.maximum() - self.minimum())
        vol_ratio = (self.value() - self.minimum()) / range_val
        fill_width = track_width * vol_ratio

        if fill_width > 0:
            painter.setBrush(QBrush(QColor(GREEN)))
            painter.drawRoundedRect(QRectF(track_x, track_y, fill_width, track_height), 1, 1)

        painter.setBrush(QBrush(QColor(TEXT)))
        painter.setPen(QPen(QColor(GREEN), 1))
        painter.drawEllipse(QPointF(track_x + fill_width, center_y), 2.5, 2.5)
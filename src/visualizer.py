import math
import random

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QPainter, QPen, QColor, QBrush

VIS_MODES = ["wave", "dots", "stars", "rain", "off"]
VIS_GREEN = QColor("#84cc16")
PAD = 3  # Margen interior en píxeles para que ningún efecto se recorte


class VisualizerWidget(QWidget):
    """Visualizador animado. Los efectos son simulados (no analizan el audio).
    Se controla desde el menú contextual de la ventana principal."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.setMinimumWidth(120)
        self.mode = "wave"
        self._phase = 0.0
        # Formato según el modo:
        #   dots: [x, y, alpha]
        #   rain: [x, y, alpha, velocidad]
        self._particles = []
        # stars: [distancia, velocidad, angulo]
        self._stars = []
        self._playing = False

        self._timer = QTimer(self)
        self._timer.setInterval(33)  # ~30 FPS
        self._timer.timeout.connect(self._tick)

    # ---------- Área útil ----------
    def _area(self):
        """Zona útil del widget: centrada y con margen, para que ningún efecto se recorte."""
        w, h = self.width(), self.height()
        return PAD, PAD, w - 2 * PAD, h - 2 * PAD

    # ---------- Control ----------
    def set_mode(self, mode):
        if mode in VIS_MODES:
            self.mode = mode
            self._reset_state()
            if mode == "off":
                self._timer.stop()
            elif self._playing and not self._timer.isActive():
                self._timer.start()
            self.update()

    def set_playing(self, playing):
        self._playing = playing
        if playing and self.mode != "off":
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
            self._reset_state()
        self.update()

    def _reset_state(self):
        self._particles = []
        self._stars = []
        self.update()

    # ---------- Animación ----------
    def _tick(self):
        self._phase += 0.15
        if self._playing:
            if self.mode == "dots":
                if random.random() < 0.4:
                    x0, _, aw, _ = self._area()
                    self._particles.append([random.uniform(x0, x0 + aw), float(self.height()) - PAD, 1.0])
            elif self.mode == "stars":
                self._update_stars()
            elif self.mode == "rain":
                self._update_rain()

        # Movimiento de partículas según el modo (formato fijo por modo)
        if self.mode == "dots":
            self._particles = [[x, y - 1.2, a - 0.05] for x, y, a in self._particles if a > 0.05]
        elif self.mode == "rain":
            # [x, y, alpha, velocidad]: cae y se elimina al salir de la pantalla
            self._particles = [[x, y + s * 3, a, s] for x, y, a, s in self._particles
                               if y + s * 3 < self.height() + 4]

        self.update()

    def _update_stars(self):
        if random.random() < 0.5:
            self._stars.append([0.0, random.uniform(0.6, 1.4), random.uniform(0, 2 * math.pi)])
        limit = max(self.width(), self.height()) * 1.2
        self._stars = [[d + s * 1.6, s, a] for d, s, a in self._stars if d < limit]

    def _update_rain(self):
        if random.random() < 0.6:
            x0, _, aw, _ = self._area()
            # [x, y, alpha, velocidad]
            self._particles.append([
                random.uniform(x0, x0 + aw),
                -random.uniform(0, 6),
                1.0,
                random.uniform(0.8, 2.2),
            ])

    # ---------- Dibujo ----------
    def paintEvent(self, event):
        if self.mode == "off":
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        draw = getattr(self, f"_draw_{self.mode}", None)
        if draw:
            draw(p, w, h)
        p.end()

    def _draw_wave(self, p, w, h):
        x0, y0, aw, ah = self._area()
        cy = y0 + ah / 2
        p.setBrush(Qt.BrushStyle.NoBrush)
        for layer in range(3):
            alpha = 255 if layer == 0 else 90
            p.setPen(QPen(QColor(132, 204, 22, alpha), 1.5))
            amp = (ah / 2.5) * (0.4 + 0.3 * layer) * (0.5 + 0.5 * math.sin(self._phase * 0.7))
            pts = [QPointF(x0 + x, cy + amp * math.sin(x * 0.12 + self._phase + layer * 0.9))
                   for x in range(0, int(aw) + 1, 3)]
            for a, b in zip(pts, pts[1:]):
                p.drawLine(a, b)

    def _draw_dots(self, p, w, h):
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, a in self._particles:
            p.setBrush(QColor(132, 204, 22, int(255 * max(0.0, min(1.0, a)))))
            p.drawEllipse(QPointF(x, y), 1.5, 1.5)

    def _draw_stars(self, p, w, h):
        x0, y0, aw, ah = self._area()
        cx, cy = x0 + aw / 2, y0 + ah / 2
        p.setPen(Qt.PenStyle.NoPen)
        for d, _, a in self._stars:
            x = cx + d * math.cos(a) * (aw / 2) / 60
            y = cy + d * math.sin(a) * (ah / 2) / 60
            if not (x0 <= x <= x0 + aw and y0 <= y <= y0 + ah):
                continue
            r = min(1.8, 0.4 + d / 60)
            alpha = int(min(255, 60 + d * 2))
            p.setBrush(QColor(132, 204, 22, alpha))
            p.drawEllipse(QPointF(x, y), r, r)

    def _draw_rain(self, p, w, h):
        x0, _, aw, _ = self._area()
        # Fondo que se atenúa para dejar estela
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(8, 10, 15, 60))
        p.drawRect(0, 0, w, h)
        for x, y, a, s in self._particles:
            if not (x0 <= x <= x0 + aw):
                continue
            p.setPen(QPen(QColor(132, 204, 22, int(255 * max(0.0, min(1.0, a)))), 1))
            p.drawLine(QPointF(x, y), QPointF(x, y - 4 * s))
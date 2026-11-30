import math
import random
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QBoxLayout, QStackedLayout, QLabel, QPushButton,
    QApplication
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QLineF, QPoint, QPointF, QSettings
from PyQt6.QtGui import QPainter, QPen, QColor, QBrush, QKeySequence, QShortcut
from PyQt6.QtWidgets import QGraphicsDropShadowEffect

from .player import MusicPlayer
from .icons import create_svg_icon
from .utils import extract_cover_art, get_track_duration, format_time
from .widgets import TrackInfoLabel, CoverArtWidget, JumpSlider
from .visualizer import VisualizerWidget, VIS_MODES
from .playlist_widget import Track, PlaylistListWidget
from .translations import UI_TRANSLATIONS
from .gestor_arrastre import GestorArrastreArchivos
from .window_menus import WindowMenusMixin
from .styles import (
    GREEN, BG, BORDER, TEXT, TEXT_MUTED, FONT_STACK,
    BTN_STYLE, BTN_ACTIVE_STYLE, BTN_CLOSE_STYLE, TOOLTIP_STYLE,
    METADATA_SEQUENCE, SEEK_BAND_PX, TIP_HOVER_PX,
)

PLAY_ICON_SIZE = 15


class IguanaWindow(WindowMenusMixin, QWidget):
    SETTINGS_ORG = "Iguana"
    SETTINGS_APP = "Iguana"

    def __init__(self):
        super().__init__()
        self.settings = QSettings(self.SETTINGS_ORG, self.SETTINGS_APP)

        self.player = MusicPlayer()
        self.tracks: list[Track] = []
        self.current_index = -1
        self.track_duration = 180.0
        self.progress = 0.0
        self.metadata_view_mode = 0
        self.current_language = self.settings.value("language", "Español")
        if self.current_language not in UI_TRANSLATIONS:
            self.current_language = "Español"

        # 0 = Normal, 1 = Loop, 2 = Single, 3 = Shuffle
        self.playback_mode = int(self.settings.value("playback_mode", 0))
        self._drag_pos = QPoint()
        self._moving = False
        self.is_vertical = False
        self._playlist_menu = None
        self._playlist_list = None
        self._tip_hover = False

        # Mudo: se guarda el volumen previo en lugar de poner 0
        self._muted = False
        self._volume_before_mute = 70

        self._last_elapsed_text = ""
        self._last_total_text = ""

        self.setAcceptDrops(True)
        self.setMouseTracking(True)

        # Timers creados antes de init_ui y de _restore_session, porque ambos los usan
        self.marquee_timer = QTimer(self)
        self.marquee_timer.setInterval(70)
        self.marquee_timer.timeout.connect(self._scroll_welcome_text)

        self.vol_timer = QTimer(self)
        self.vol_timer.setSingleShot(True)
        self.vol_timer.timeout.connect(self.restore_info_after_volume)
        self._was_marquee_active = False

        self.metadata_cycle_timer = QTimer(self)
        self.metadata_cycle_timer.setInterval(3500)
        self.metadata_cycle_timer.timeout.connect(self._auto_cycle_metadata)

        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.update_progress)

        # Guardado periódico de la posición para poder reanudar tras un cierre inesperado
        self.save_timer = QTimer(self)
        self.save_timer.setInterval(10000)
        self.save_timer.timeout.connect(self._save_position)
        self.save_timer.start()

        self.player.track_ended.connect(self.handle_track_ended)
        self.player.load_failed.connect(self._on_load_failed)

        self.init_ui()
        self._setup_shortcuts()
        self._restore_session()

        # Guardar también al salir por Esc o por el botón cerrar (no pasan por closeEvent)
        QApplication.instance().aboutToQuit.connect(self._save_session)

        raw_welcome = UI_TRANSLATIONS[self.current_language]["welcome"]
        self.welcome_text = "          " + raw_welcome + "          "

        if not self.tracks:
            self.marquee_timer.start()

    # ---------- Idioma ----------
    def tr(self, key):
        return UI_TRANSLATIONS.get(self.current_language, UI_TRANSLATIONS["Español"]).get(key, key)

    def _meta_value(self, meta, key):
        """Valor de un metadato para mostrar; si falta, el texto traducido de 'desconocido'."""
        return meta.get(key) or self.tr("unknown")

    def set_language(self, lang_name):
        if lang_name in UI_TRANSLATIONS:
            self.current_language = lang_name
            if not self.tracks:
                raw_welcome = self.tr("welcome")
                self.welcome_text = "          " + raw_welcome + "          "
            self.update_tooltips()
            self.update_metadata_display()
            self._save_session()

    def update_tooltips(self):
        self.btn_eject.setToolTip(self.tr("tooltip_eject"))
        self.btn_playlist.setToolTip(self.tr("tooltip_playlist"))
        self.btn_lang.setToolTip(self.tr("tooltip_lang"))
        self.btn_help.setToolTip(self.tr("tooltip_help"))
        self.btn_close.setToolTip(self.tr("tooltip_close"))
        self.update_button_visuals()

    # ---------- Interfaz ----------
    def init_ui(self):
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(TOOLTIP_STYLE + f"IguanaWindow {{ font-family: {FONT_STACK}; }}")

        self.cover_widget = CoverArtWidget(self)
        self._cover_glow = QGraphicsDropShadowEffect(self.cover_widget)
        self._cover_glow.setBlurRadius(14)
        self._cover_glow.setOffset(0, 0)
        self._cover_glow.setColor(QColor(GREEN))
        self._cover_glow.setEnabled(False)
        self.cover_widget.setGraphicsEffect(self._cover_glow)

        def make_btn(icon, size=15, w=26, h=26, style=BTN_STYLE, slot=None, tip_key=None):
            b = QPushButton(self)
            b.setIcon(create_svg_icon(icon, color=GREEN, size=size))
            b.setFixedSize(w, h)
            b.setStyleSheet(style)
            if tip_key:
                b.setToolTip(self.tr(tip_key))
            if slot:
                b.clicked.connect(slot)
            return b

        self.btn_eject = make_btn("eject", slot=self.show_load_menu, tip_key="tooltip_eject")
        self.btn_prev = make_btn("prev", slot=self.play_prev_track)
        self.btn_play = make_btn("play", slot=self.toggle_play)
        self.btn_next = make_btn("next", slot=self.play_next_track)
        self.btn_shuffle = make_btn("shuffle", size=14, slot=self.toggle_shuffle_mode, tip_key="tooltip_shuffle")
        self.btn_loop = make_btn("loop", size=14, slot=self.cycle_loop_mode, tip_key="tooltip_loop")
        self.btn_playlist = make_btn("playlist", size=14, slot=self.show_playlist_menu, tip_key="tooltip_playlist")
        self.btn_help = make_btn("help", size=13, slot=self.show_help_dialog, tip_key="tooltip_help")
        self.btn_lang = make_btn("lang", size=14, slot=self.show_language_menu, tip_key="tooltip_lang")
        self.btn_close = make_btn("close", size=13, style=BTN_CLOSE_STYLE,
                                  slot=QApplication.instance().quit, tip_key="tooltip_close")

        self.btn_eject.setAccessibleName("Cargar música")
        self.btn_play.setAccessibleName("Reproducir o pausar")
        self.btn_prev.setAccessibleName("Pista anterior")
        self.btn_next.setAccessibleName("Pista siguiente")

        # Título: clic = rotar metadatos (lo gestiona TrackInfoLabel)
        self.lbl_info = TrackInfoLabel(self)
        self.lbl_info.setStyleSheet(f"color: {TEXT}; font-size: 12px; font-weight: bold;")
        self.lbl_info.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # Visualizador: ocupa el mismo sitio que el título (se alternan con QStackedLayout)
        self.visualizer = VisualizerWidget(self)

        self.info_stack_host = QWidget(self)
        self.info_stack_host.setStyleSheet("background: transparent;")
        self.info_stack = QStackedLayout(self.info_stack_host)
        self.info_stack.setContentsMargins(0, 0, 0, 0)
        self.info_stack.addWidget(self.lbl_info)
        self.info_stack.addWidget(self.visualizer)

        self.lbl_time = QLabel("00:00 / 00:00", self)
        self.lbl_time.setStyleSheet(f"color: {GREEN}; font-size: 10px; font-weight: bold;")
        self.lbl_time.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.time_container_vert = QWidget(self)
        self.time_container_vert.setStyleSheet("background: transparent;")
        t_vert_layout = QVBoxLayout(self.time_container_vert)
        t_vert_layout.setContentsMargins(0, 0, 0, 0)
        t_vert_layout.setSpacing(1)
        t_vert_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_time_elapsed = QLabel("00:00", self.time_container_vert)
        self.lbl_time_elapsed.setStyleSheet(f"color: {GREEN}; font-size: 9px; font-weight: bold;")
        self.lbl_time_elapsed.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_time_total = QLabel("00:00", self.time_container_vert)
        self.lbl_time_total.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 9px; font-weight: bold;")
        self.lbl_time_total.setAlignment(Qt.AlignmentFlag.AlignCenter)

        t_vert_layout.addWidget(self.lbl_time_elapsed)
        t_vert_layout.addWidget(self.lbl_time_total)

        self.vol_container = QWidget(self)
        self.vol_container.setStyleSheet("background: transparent;")
        self.vol_container.setFixedWidth(78)
        vol_layout = QHBoxLayout(self.vol_container)
        vol_layout.setContentsMargins(0, 0, 0, 0)
        vol_layout.setSpacing(2)
        vol_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # Icono de volumen: clic alterna mudo
        self.lbl_vol = QLabel(self.vol_container)
        self.lbl_vol.setPixmap(create_svg_icon("volume", color=GREEN, size=11).pixmap(11, 11))
        self.lbl_vol.setFixedWidth(11)
        self.lbl_vol.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.lbl_vol.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_vol.setToolTip(self.tr("tooltip_mute"))
        self.lbl_vol.mousePressEvent = lambda event: self.toggle_mute() if event.button() == Qt.MouseButton.LeftButton else None

        self.vol_slider = JumpSlider(Qt.Orientation.Horizontal, self.vol_container)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(70)
        self.vol_slider.setFixedWidth(56)
        self.vol_slider.valueChanged.connect(self.change_volume)

        vol_layout.addWidget(self.lbl_vol)
        vol_layout.addWidget(self.vol_slider)

        self._root_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self._root_layout.setContentsMargins(6, 2, 6, 2)
        self._root_layout.setSpacing(4)
        self.apply_orientation(False)

        self.player.set_volume(0.7)
        self.update_button_visuals()

    def _setup_shortcuts(self):
        shortcuts = {
            Qt.Key.Key_Space: self.toggle_play,
            Qt.Key.Key_Left: self.play_prev_track,
            Qt.Key.Key_Right: self.play_next_track,
            Qt.Key.Key_Up: lambda: self.vol_slider.setValue(min(100, self.vol_slider.value() + 5)),
            Qt.Key.Key_Down: lambda: self.vol_slider.setValue(max(0, self.vol_slider.value() - 5)),
            Qt.Key.Key_M: self.toggle_mute,
            Qt.Key.Key_L: self.cycle_loop_mode,
            Qt.Key.Key_S: self.toggle_shuffle_mode,
            Qt.Key.Key_V: self._cycle_visual_mode,
            Qt.Key.Key_Escape: QApplication.instance().quit,
        }
        self._shortcuts = []
        for key, action in shortcuts.items():
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.ShortcutContext.WindowShortcut)
            sc.activated.connect(action)
            self._shortcuts.append(sc)

        # Supr: solo quita la pista actual cuando el foco NO está en la lista
        # y el menú de la lista no está abierto
        self._delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self)
        self._delete_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self._delete_shortcut.activated.connect(self._remove_current_track_if_no_list_focus)

    def _remove_current_track_if_no_list_focus(self):
        if self._playlist_menu is not None and self._playlist_menu.isVisible():
            return
        if isinstance(QApplication.focusWidget(), PlaylistListWidget):
            return
        self._remove_current_track()

    def _cycle_visual_mode(self):
        i = VIS_MODES.index(self.visualizer.mode) if self.visualizer.mode in VIS_MODES else 0
        self._set_visual_mode(VIS_MODES[(i + 1) % len(VIS_MODES)])

    def _resolve_duration(self, path):
        """Prefiere la duración real del reproductor cuando ya está disponible."""
        real = self.player.get_duration() if self.player.current_track == path else 0.0
        return real if real > 0 else get_track_duration(path)

    def _on_load_failed(self, path):
        name = Path(path).name
        self.lbl_info.setText(f"{self.tr('load_error')}: {name}")
        self._show_temporary_message(3000)

    def _set_play_icon(self, playing):
        """Muestra el icono de pausa si está sonando, o el de play si no."""
        icon = "pause" if playing else "play"
        self.btn_play.setIcon(create_svg_icon(icon, color=GREEN, size=PLAY_ICON_SIZE))
        self._cover_glow.setEnabled(playing)

    # ---------- Mudo ----------
    def _salir_de_mudo(self):
        """Quita el mudo sin disparar change_volume."""
        if self._muted:
            self._muted = False
            self._update_volume_icon()

    def toggle_mute(self):
        if self._muted:
            self._salir_de_mudo()
            self.vol_slider.blockSignals(True)
            self.vol_slider.setValue(self._volume_before_mute)
            self.vol_slider.blockSignals(False)
            self.player.set_volume(self._volume_before_mute / 100.0)
            self.lbl_info.setText(f"{self.tr('vol')}: {self._volume_before_mute}%")
        else:
            self._volume_before_mute = self.vol_slider.value()
            self._muted = True
            self.player.set_volume(0.0)
            self._update_volume_icon()
            self.lbl_info.setText(self.tr("muted"))
        self._show_temporary_message(1500)
        self._save_session()

    def _update_volume_icon(self):
        icon = "volume_off" if self._muted else "volume"
        self.lbl_vol.setPixmap(create_svg_icon(icon, color=GREEN, size=11).pixmap(11, 11))

    # ---------- Orientación ----------
    def apply_orientation(self, vertical):
        self.is_vertical = vertical
        layout = self._root_layout

        while layout.count():
            layout.takeAt(0)

        if vertical:
            layout.setDirection(QBoxLayout.Direction.TopToBottom)
            self.setFixedSize(52, 435)
            layout.setContentsMargins(4, 6, 4, 6)
            layout.setSpacing(6)
            layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.info_stack_host.hide()
            self.lbl_time.hide()
            self.time_container_vert.show()
            self.vol_container.setFixedWidth(35)
            self.vol_slider.setFixedWidth(22)

            for w in [self.cover_widget, self.btn_eject, self.btn_prev, self.btn_play,
                      self.btn_next, self.btn_shuffle, self.btn_loop, self.btn_playlist,
                      self.time_container_vert, self.vol_container, self.btn_help,
                      self.btn_lang, self.btn_close]:
                layout.addWidget(w, 0, Qt.AlignmentFlag.AlignCenter)
                w.show()
        else:
            layout.setDirection(QBoxLayout.Direction.LeftToRight)
            self.setFixedSize(700, 38)
            layout.setContentsMargins(6, 2, 6, 2)
            layout.setSpacing(4)
            layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            self.time_container_vert.hide()
            self.info_stack_host.show()
            self.lbl_time.show()
            self.vol_container.setFixedWidth(78)
            self.vol_slider.setFixedWidth(56)

            layout.addWidget(self.cover_widget, 0, Qt.AlignmentFlag.AlignCenter)
            for b in [self.btn_eject, self.btn_prev, self.btn_play, self.btn_next,
                      self.btn_shuffle, self.btn_loop, self.btn_playlist]:
                layout.addWidget(b, 0, Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(self.info_stack_host, 1)
            layout.addWidget(self.lbl_time)
            layout.addWidget(self.vol_container)
            for b in [self.btn_help, self.btn_lang, self.btn_close]:
                layout.addWidget(b, 0, Qt.AlignmentFlag.AlignCenter)

            for w in [self.cover_widget, self.btn_eject, self.btn_prev, self.btn_play,
                      self.btn_next, self.btn_shuffle, self.btn_loop, self.btn_playlist,
                      self.info_stack_host, self.lbl_time, self.vol_container,
                      self.btn_help, self.btn_lang, self.btn_close]:
                w.show()

        self._refresh_info_area()
        self.update()

    def _show_visualizer(self):
        return self.visualizer.mode != "off" and self.visualizer._playing

    def _refresh_info_area(self):
        target = self.visualizer if self._show_visualizer() else self.lbl_info
        self.info_stack.setCurrentWidget(target)

    def _set_visual_mode(self, mode):
        self.visualizer.set_mode(mode)
        self.settings.setValue("vis_mode", mode)
        self._refresh_info_area()

    def _change_audio_device(self, device):
        self.player.set_audio_device(device)
        self.lbl_info.setText(f" {self.tr('audio')}: {device.description()[:30]} ")
        self._show_temporary_message(2000)

    # ---------- Drag & Drop de archivos ----------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            archivos = GestorArrastreArchivos.procesar_elementos_arrastrados(event.mimeData().urls())
            if archivos:
                event.acceptProposedAction()
                if self.marquee_timer.isActive():
                    self._was_marquee_active = True
                    self.marquee_timer.stop()
                self.lbl_info.setText(self.tr("drop_here"))
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.restore_info_after_volume()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        archivos_validos = GestorArrastreArchivos.procesar_elementos_arrastrados(urls)
        omitidos = GestorArrastreArchivos.contar_omitidos(urls)
        if archivos_validos:
            self._append_audio_files(archivos_validos)
            self.lbl_info.setText(self.tr("added_tracks").format(n=len(archivos_validos)))
            self._show_temporary_message(2500)
        else:
            self.restore_info_after_volume()
        if omitidos:
            self.lbl_info.setText(self.tr("invalid_files").format(n=omitidos))
            self._show_temporary_message(2500)
        event.acceptProposedAction()

    # ---------- Progreso sobre el perímetro ----------
    def _perimeter_ratio(self, pos):
        """Si el punto está en el borde, devuelve su posición (0..1) a lo largo del perímetro
        (sentido horario desde la esquina superior izquierda). Si no, devuelve None."""
        w = self.width() - 2
        h = self.height() - 2
        x = pos.x() - 1
        y = pos.y() - 1
        d_top, d_right, d_bottom, d_left = y, w - x, h - y, x
        nearest = min(d_top, d_right, d_bottom, d_left)
        if nearest > SEEK_BAND_PX:
            return None
        if nearest == d_top:
            d = x
        elif nearest == d_right:
            d = w + y
        elif nearest == d_bottom:
            d = w + h + (w - x)
        else:
            d = 2 * w + h + (h - y)
        return max(0.0, min(1.0, d / (2 * (w + h))))

    def _perimeter_point(self, ratio):
        """Punto del perímetro correspondiente a una fracción (0..1). Inverso de _perimeter_ratio."""
        w = self.width() - 2
        h = self.height() - 2
        d = ratio * 2 * (w + h)
        if d <= w:
            x, y = 1 + d, 1
        elif d <= w + h:
            x, y = 1 + w, 1 + (d - w)
        elif d <= 2 * w + h:
            x, y = 1 + w - (d - w - h), 1 + h
        else:
            x, y = 1, 1 + h - (d - 2 * w - h)
        return QPointF(x, y)

    def _seek_to_ratio(self, ratio):
        if not self.tracks or self.current_index < 0 or self.track_duration <= 0:
            return
        target = ratio * self.track_duration
        self.player.seek(target)
        self.progress = ratio
        elapsed_s = format_time(target)
        total_s = format_time(self.track_duration)
        self.lbl_time.setText(f"{elapsed_s} / {total_s}")
        self.lbl_time_elapsed.setText(elapsed_s)
        self.lbl_time_total.setText(total_s)
        self.update()

    # ---------- Eventos de ratón ----------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            ratio = self._perimeter_ratio(event.position().toPoint())
            if ratio is not None and self.tracks and self.current_index >= 0:
                self._seek_to_ratio(ratio)
                event.accept()
                return
            self._moving = True
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._moving:
            self._moving = False
            self._save_session()
        event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._moving:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            self._check_edge_orientation()
            event.accept()
            return

        near = False
        if self.progress > 0:
            pos = event.position()
            tip = self._perimeter_point(self.progress)
            near = math.hypot(pos.x() - tip.x(), pos.y() - tip.y()) <= TIP_HOVER_PX
        if near != self._tip_hover:
            self._tip_hover = near
            self.update()

    def leaveEvent(self, event):
        if self._tip_hover:
            self._tip_hover = False
            self.update()
        super().leaveEvent(event)

    def _check_edge_orientation(self):
        screen_geo = self.screen().availableGeometry()
        win_geo = self.frameGeometry()
        margin = 40
        near_left = abs(win_geo.left() - screen_geo.left()) < margin
        near_right = abs(win_geo.right() - screen_geo.right()) < margin

        if (near_left or near_right) and not self.is_vertical:
            self.apply_orientation(True)
            x = screen_geo.left() if near_left else screen_geo.right() - self.width()
            self.move(x, win_geo.top())
        elif not (near_left or near_right) and self.is_vertical:
            self.apply_orientation(False)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta:
            self.vol_slider.setValue(self.vol_slider.value() + (5 if delta > 0 else -5))
        event.accept()

    def handle_track_scroll(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            self.play_prev_track()
        elif delta < 0:
            self.play_next_track()

    # ---------- Paint ----------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width() - 2
        h = self.height() - 2

        painter.setBrush(QBrush(QColor(BG)))
        painter.setPen(QPen(QColor(BORDER), 1))
        painter.drawRoundedRect(QRectF(1, 1, w, h), 4, 4)

        if self.progress > 0:
            painter.setPen(QPen(QColor(GREEN), 1.5))
            remaining = 2 * (w + h) * self.progress
            corners = [QPointF(1, 1), QPointF(1 + w, 1), QPointF(1 + w, 1 + h), QPointF(1, 1 + h), QPointF(1, 1)]
            edge_lengths = [w, h, w, h]
            for i in range(4):
                if remaining <= 0:
                    break
                a, b, length = corners[i], corners[i + 1], edge_lengths[i]
                take = min(remaining, length)
                end = a + (b - a) * (take / length)
                painter.drawLine(QLineF(a, end))
                remaining -= take

            if self._tip_hover:
                tip = self._perimeter_point(self.progress)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(QColor(GREEN)))
                painter.drawEllipse(tip, 3, 3)

        painter.end()

    # ---------- Mensajes temporales y marquee ----------
    def _show_temporary_message(self, ms):
        if self.marquee_timer.isActive():
            self._was_marquee_active = True
            self.marquee_timer.stop()
        self.vol_timer.stop()
        self.vol_timer.start(ms)

    def _scroll_welcome_text(self):
        # El desplazamiento lo hace TrackInfoLabel. Se pasa siempre el mismo texto
        # para que setText no reinicie el recorrido en cada tick.
        self.lbl_info.setText(self.welcome_text)

    def restore_info_after_volume(self):
        if self.tracks and self.current_index >= 0:
            self.update_metadata_display()
        elif self._was_marquee_active or not self.tracks:
            self.marquee_timer.start()

    def cycle_metadata_view(self):
        if not self.tracks or self.current_index < 0:
            return
        pos = METADATA_SEQUENCE.index(self.metadata_view_mode) if self.metadata_view_mode in METADATA_SEQUENCE else -1
        self.metadata_view_mode = METADATA_SEQUENCE[(pos + 1) % len(METADATA_SEQUENCE)]
        self.update_metadata_display()

    def _auto_cycle_metadata(self):
        if not self.tracks or self.current_index < 0 or not self.player.is_playing():
            return
        self.cycle_metadata_view()

    def update_metadata_display(self):
        if not self.tracks or self.current_index < 0:
            return
        track = self.tracks[self.current_index]
        meta = track.meta
        idx_str = f"[{self.current_index + 1}/{len(self.tracks)}]"
        artist = self._meta_value(meta, "artist")

        if self.metadata_view_mode == 0:
            text = f"{idx_str} {track.title} - {artist}"
        elif self.metadata_view_mode == 1:
            text = f"{idx_str} {self.tr('meta_date')}: {self._meta_value(meta, 'date')}"
        elif self.metadata_view_mode == 2:
            text = f"{idx_str} {self.tr('meta_album')}: {self._meta_value(meta, 'album')}"
        elif self.metadata_view_mode == 3:
            text = f"{idx_str} {self.tr('meta_track')}: {self._meta_value(meta, 'track')}"
        else:
            text = f"{idx_str} {self.tr('meta_genre')}: {self._meta_value(meta, 'genre')}"

        self.lbl_info.setText(text)

    # ---------- Modos de reproducción ----------
    def toggle_shuffle_mode(self):
        self.playback_mode = 0 if self.playback_mode == 3 else 3
        self.update_button_visuals()
        self._save_session()
        self.show_mode_feedback()

    def cycle_loop_mode(self):
        self.playback_mode = {0: 1, 1: 2, 2: 0, 3: 1}[self.playback_mode]
        self.update_button_visuals()
        self._save_session()
        self.show_mode_feedback()

    def update_button_visuals(self):
        self.btn_shuffle.setStyleSheet(BTN_ACTIVE_STYLE if self.playback_mode == 3 else BTN_STYLE)
        base_tip = self.tr("tooltip_loop")
        if self.playback_mode in (1, 2):
            self.btn_loop.setStyleSheet(BTN_ACTIVE_STYLE)
            suffix = " [1]" if self.playback_mode == 2 else " [∞]"
            self.btn_loop.setToolTip(base_tip + suffix)
        else:
            self.btn_loop.setStyleSheet(BTN_STYLE)
            self.btn_loop.setToolTip(base_tip)

    def show_mode_feedback(self):
        self.lbl_info.setText(f" {self.get_current_mode_text()} ")
        self._show_temporary_message(2000)

    def get_current_mode_text(self):
        return {
            0: self.tr("mode_normal"),
            1: self.tr("mode_loop"),
            2: self.tr("mode_single"),
            3: self.tr("mode_shuffle"),
        }.get(self.playback_mode, self.tr("mode_normal"))

    def change_volume(self, val):
        self._salir_de_mudo()
        self.player.set_volume(val / 100.0)
        self.lbl_info.setText(f"{self.tr('vol')}: {val}%")
        self.vol_slider.setToolTip(f"{self.tr('vol')}: {val}%")
        self._show_temporary_message(1500)
        self._save_session()

    # ---------- Reproducción ----------
    def play_track_by_index(self, index):
        if not self.tracks or index < 0 or index >= len(self.tracks):
            return
        self.vol_timer.stop()
        self.marquee_timer.stop()
        path = self.tracks[index].path

        if not self.player.load_track(path):
            self._stop_playing_visuals()
            self.lbl_info.setText(self.tr("no_tracks_found"))
            self._show_temporary_message(2500)
            return

        self.current_index = index
        self.metadata_view_mode = 0
        self.cover_widget.set_cover(extract_cover_art(path))
        self.track_duration = self._resolve_duration(path)
        self.progress = 0.0

        self.player.play()

        self._set_play_icon(True)
        self.update_metadata_display()
        self.timer.start()
        self.metadata_cycle_timer.start()
        self.visualizer.set_playing(True)
        self._refresh_info_area()

    def toggle_play(self):
        if not self.tracks:
            self.show_load_menu()
            return
        if self.current_index < 0:
            self.current_index = 0
        path = self.tracks[self.current_index].path

        if self.player.is_playing() and self.player.current_track == path:
            self._pause_playback()
        elif self.player.is_paused and self.player.current_track == path:
            self._resume_playback()
        else:
            self.play_track_by_index(self.current_index)

    def _stop_playing_visuals(self):
        self.timer.stop()
        self.metadata_cycle_timer.stop()
        self.visualizer.set_playing(False)
        self._set_play_icon(False)
        self._refresh_info_area()

    def _pause_playback(self):
        self.player.pause()
        self._stop_playing_visuals()

    def _resume_playback(self):
        self.player.play()
        self.timer.start()
        self.metadata_cycle_timer.start()
        self.visualizer.set_playing(True)
        self._set_play_icon(True)
        self._refresh_info_area()

    def _stop_at_end_of_list(self):
        self.player.stop()
        self._stop_playing_visuals()
        self.progress = 0.0
        self.lbl_info.setText(self.tr("end_of_list"))
        self._show_temporary_message(2500)
        self.update()

    def play_next_track(self):
        if not self.tracks:
            return
        if self.playback_mode == 3 and len(self.tracks) > 1:
            next_idx = self.current_index
            while next_idx == self.current_index:
                next_idx = random.randint(0, len(self.tracks) - 1)
        else:
            next_idx = self.current_index + 1
            if next_idx >= len(self.tracks):
                if self.playback_mode == 0:
                    self._stop_at_end_of_list()
                    return
                next_idx = 0
        self.play_track_by_index(next_idx)

    def play_prev_track(self):
        if not self.tracks:
            return
        if self.player.get_pos() > 3.0:
            self.play_track_by_index(self.current_index)
        else:
            prev_idx = self.current_index - 1 if self.current_index > 0 else len(self.tracks) - 1
            self.play_track_by_index(prev_idx)

    def handle_track_ended(self):
        if not self.tracks:
            return
        if self.playback_mode == 2:
            self.play_track_by_index(self.current_index)
        else:
            self.play_next_track()

    def update_progress(self):
        elapsed = self.player.get_pos()
        self.progress = min(1.0, elapsed / self.track_duration) if self.track_duration > 0 else 0.0

        elapsed_s = format_time(elapsed)
        total_s = format_time(self.track_duration)
        if elapsed_s != self._last_elapsed_text or total_s != self._last_total_text:
            self._last_elapsed_text, self._last_total_text = elapsed_s, total_s
            self.lbl_time.setText(f"{elapsed_s} / {total_s}")
            self.lbl_time_elapsed.setText(elapsed_s)
            self.lbl_time_total.setText(total_s)

        self.update()

    # ---------- Cierre ----------
    def closeEvent(self, event):
        self._save_session()
        super().closeEvent(event)
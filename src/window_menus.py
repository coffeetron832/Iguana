from pathlib import Path
from PyQt6.QtWidgets import QMenu, QWidgetAction, QListWidget, QListWidgetItem, QFileDialog, QApplication
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QAction

from .icons import create_svg_icon
from .utils import extract_cover_art, get_track_info
from .playlist_widget import Track, PlaylistListWidget
from .dialogs import HelpAboutDialog
from .translations import UI_TRANSLATIONS
from .visualizer import VIS_MODES
from .styles import (
    GREEN, MENU_STYLE, AUDIO_EXTENSIONS, AUDIO_FILTER,
    PLAYLIST_VISIBLE_ROWS, PLAYLIST_ROW_HEIGHT,
)


def _playlist_row_text(idx, track, is_current):
    """Texto de una fila: marcador de pista activa, número alineado y artista debajo."""
    marker = "▶" if is_current else " "
    return f"{marker} {idx + 1:02d}  {track.title}\n       {track.artist}"


class WindowMenusMixin:
    """Menús, lista de reproducción y persistencia de sesión de IguanaWindow.
    Se mezcla con QWidget a través de IguanaWindow; usa atributos y métodos de esa clase."""

    # ---------- Persistencia ----------
    def _restore_session(self):
        self._restore_window_position()

        # Restaurar volumen sin disparar change_volume (evita el aviso "Volumen: X%" al abrir)
        volume = int(self.settings.value("volume", 70))
        self.vol_slider.blockSignals(True)
        self.vol_slider.setValue(volume)
        self.vol_slider.blockSignals(False)
        self._volume_before_mute = volume
        self.player.set_volume(volume / 100.0)

        vis_mode = self.settings.value("vis_mode", "off")
        if vis_mode in VIS_MODES:
            self.visualizer.set_mode(vis_mode)

        paths = self.settings.value("playlist", []) or []
        if isinstance(paths, str):
            paths = [paths]
        valid = [p for p in paths if Path(p).is_file()]
        if valid:
            self._append_audio_files(valid, silent=True)
            self._restore_current_track()

        self._refresh_info_area()
        self.update_button_visuals()
        self.update_tooltips()

    def _restore_window_position(self):
        """Coloca la ventana donde estaba, pero solo si esa posición cae dentro de una pantalla conectada."""
        pos = self.settings.value("window_pos")
        if not isinstance(pos, QPoint):
            return
        rect = self.frameGeometry()
        rect.moveTopLeft(pos)
        for screen in QApplication.screens():
            if screen.availableGeometry().intersects(rect):
                self.move(pos)
                return
        # Ninguna pantalla contiene la ventana (monitor desconectado): centrar en la principal
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.center() - QPoint(self.width() // 2, self.height() // 2))

    def _restore_current_track(self):
        """Carga la última pista y su posición SIN reproducirla."""
        index = int(self.settings.value("current_index", -1))
        start_ms = int(self.settings.value("current_pos_ms", 0))
        if not (0 <= index < len(self.tracks)):
            return
        self.current_index = index
        path = self.tracks[index].path
        self.cover_widget.set_cover(extract_cover_art(path))
        self.track_duration = self._resolve_duration(path)
        if self.player.load_track(path, start_ms=start_ms):
            self.btn_play.setIcon(create_svg_icon("play", color=GREEN, size=15))
            self.metadata_view_mode = 0
            self.update_metadata_display()
            self._refresh_info_area()
            self.update_progress()

    def _save_position(self):
        if self.player.is_playing() or self.player.is_paused:
            self.settings.setValue("current_pos_ms", int(self.player.get_pos() * 1000))

    def _save_session(self):
        self.settings.setValue("window_pos", self.pos())
        self.settings.setValue("volume", self._volume_before_mute if self._muted else self.vol_slider.value())
        self.settings.setValue("playback_mode", self.playback_mode)
        self.settings.setValue("language", self.current_language)
        self.settings.setValue("playlist", [t.path for t in self.tracks])
        self.settings.setValue("current_index", self.current_index)
        self.settings.setValue("vis_mode", self.visualizer.mode)
        self._save_position()

    # ---------- Quitar y reordenar pistas ----------
    def _remove_current_track(self):
        if 0 <= self.current_index < len(self.tracks):
            self.remove_track(self.current_index)

    def remove_track(self, index):
        if not (0 <= index < len(self.tracks)):
            return
        removing_playing = (index == self.current_index)
        del self.tracks[index]

        if not self.tracks:
            self.player.stop()
            self._stop_playing_visuals()
            self.current_index = -1
            self.progress = 0.0
            self.cover_widget.set_cover(None)
            self.lbl_info.setText("")
            self.marquee_timer.start()
        elif removing_playing:
            new_index = min(index, len(self.tracks) - 1)
            self.current_index = -1
            self.play_track_by_index(new_index) if self.player.is_playing() else self._select_index(new_index)
        elif index < self.current_index:
            self.current_index -= 1

        self._save_session()
        self.update_metadata_display()
        self._show_temporary_message(1500)
        self._refresh_open_playlist()

    def _refresh_open_playlist(self):
        """Quitar pistas cambia el número de filas: se reconstruye el menú de forma diferida."""
        if self._playlist_menu is not None and self._playlist_menu.isVisible():
            QTimer.singleShot(0, self._rebuild_playlist_menu)

    def _rebuild_playlist_menu(self):
        if self._playlist_menu is not None:
            self._playlist_menu.close()
        self.show_playlist_menu()

    def _move_track(self, from_idx, to_idx):
        """Mueve una pista dentro de la lista. La pista que suena sigue sonando."""
        if not (0 <= from_idx < len(self.tracks)) or not (0 <= to_idx < len(self.tracks)):
            return
        if from_idx == to_idx:
            return

        playing_path = self.tracks[self.current_index].path if 0 <= self.current_index < len(self.tracks) else None

        track = self.tracks.pop(from_idx)
        self.tracks.insert(to_idx, track)

        if playing_path is not None:
            self.current_index = next(
                (i for i, t in enumerate(self.tracks) if t.path == playing_path), -1
            )

        self._save_session()
        self.update_metadata_display()
        self._renumber_playlist_items()

    def _renumber_playlist_items(self):
        """Tras reordenar, actualiza texto y UserRole de las filas sin reconstruir el menú."""
        lw = self._playlist_list
        if lw is None:
            return
        for i, track in enumerate(self.tracks):
            if i >= lw.count():
                break
            item = lw.item(i)
            item.setText(_playlist_row_text(i, track, i == self.current_index))
            item.setData(Qt.ItemDataRole.UserRole, i)

    def _on_playlist_order_changed(self, from_row, to_row):
        self._move_track(from_row, to_row)

    def _select_index(self, index):
        """Deja seleccionada una pista sin reproducirla (tras quitar la que sonaba)."""
        self.current_index = index
        path = self.tracks[index].path
        self.cover_widget.set_cover(extract_cover_art(path))
        self.track_duration = self._resolve_duration(path)
        self.player.load_track(path)
        self.progress = 0.0
        self.btn_play.setIcon(create_svg_icon("play", color=GREEN, size=15))
        self.update_metadata_display()
        self._refresh_info_area()

    # ---------- Carga de pistas ----------
    def show_load_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)

        file_action = QAction(self.tr("load_files"), self)
        file_action.triggered.connect(self.add_tracks)
        menu.addAction(file_action)

        folder_action = QAction(self.tr("load_folder"), self)
        folder_action.triggered.connect(self.add_folder)
        menu.addAction(folder_action)

        menu.exec(self.btn_eject.mapToGlobal(QPoint(0, self.btn_eject.height())))

    def add_tracks(self):
        files, _ = QFileDialog.getOpenFileNames(self, self.tr("dialog_title"), "", AUDIO_FILTER)
        if files:
            self._append_audio_files(files)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.tr("folder_title"))
        if not folder:
            return
        found = sorted(
            str(p) for p in Path(folder).rglob("*")
            if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
        )
        if found:
            self._append_audio_files(found)
        else:
            self.lbl_info.setText(self.tr("no_tracks_found"))
            self._show_temporary_message(2500)

    def _append_audio_files(self, file_paths, silent=False):
        initial_empty = len(self.tracks) == 0
        added = 0
        failed = 0
        for f in file_paths:
            try:
                meta = get_track_info(f)
            except Exception:
                failed += 1
                continue  # Archivo ilegible: se omite y se cuenta para informar
            self.tracks.append(Track(f, meta))
            added += 1

        if added and initial_empty:
            self.current_index = 0
            self.cover_widget.set_cover(extract_cover_art(self.tracks[0].path))
            self.track_duration = self._resolve_duration(self.tracks[0].path)
            self.marquee_timer.stop()
            self.update_metadata_display()
        elif not silent and not self.timer.isActive():
            self.update_metadata_display()
        if added:
            self._save_session()
        if failed and not silent:
            self.lbl_info.setText(self.tr("invalid_files").format(n=failed))
            self._show_temporary_message(2500)
        return added

    # ---------- Menús ----------
    def show_language_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)
        for lang in UI_TRANSLATIONS.keys():
            l_action = QAction(lang, self)
            l_action.setCheckable(True)
            l_action.setChecked(lang == self.current_language)
            l_action.triggered.connect(lambda chk, l=lang: self.set_language(l))
            menu.addAction(l_action)
        menu.exec(self.btn_lang.mapToGlobal(QPoint(0, self.btn_lang.height())))

    def show_playlist_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)
        self._playlist_menu = menu

        title = QAction(f"{self.tr('playlist')} ({len(self.tracks)})", self)
        title.setEnabled(False)
        menu.addAction(title)
        menu.addSeparator()

        if not self.tracks:
            empty = QAction(self.tr("playlist_empty"), self)
            empty.setEnabled(False)
            menu.addAction(empty)
            menu.exec(self.btn_playlist.mapToGlobal(QPoint(0, self.btn_playlist.height())))
            self._playlist_menu = None
            return

        list_widget = PlaylistListWidget(remove_text=self.tr("remove"))
        list_widget.setFixedWidth(420)
        self._playlist_list = list_widget

        for idx, track in enumerate(self.tracks):
            item = QListWidgetItem(_playlist_row_text(idx, track, idx == self.current_index))
            item.setData(Qt.ItemDataRole.UserRole, idx)
            list_widget.addItem(item)
            if idx == self.current_index:
                item.setSelected(True)
                list_widget.setCurrentItem(item)

        visible_count = min(PLAYLIST_VISIBLE_ROWS, len(self.tracks))
        list_widget.setFixedHeight(visible_count * PLAYLIST_ROW_HEIGHT + 6)
        if self.current_index >= 0:
            list_widget.scrollToItem(list_widget.item(self.current_index),
                                     QListWidget.ScrollHint.PositionAtCenter)

        def on_item_clicked(item):
            self.play_track_by_index(item.data(Qt.ItemDataRole.UserRole))
            menu.close()

        list_widget.itemClicked.connect(on_item_clicked)
        list_widget.remove_requested.connect(self.remove_track)
        list_widget.order_changed.connect(self._on_playlist_order_changed)

        widget_action = QWidgetAction(menu)
        widget_action.setDefaultWidget(list_widget)
        menu.addAction(widget_action)
        menu.exec(self.btn_playlist.mapToGlobal(QPoint(0, self.btn_playlist.height())))

        self._playlist_list = None
        self._playlist_menu = None

    def show_help_dialog(self):
        HelpAboutDialog(self, current_lang=self.current_language).exec()

    def show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)

        vis_menu = menu.addMenu(self.tr("visual_effects"))
        vis_menu.setStyleSheet(MENU_STYLE)
        for mode in VIS_MODES:
            act = QAction(self.tr(f"vis_{mode}"), self)
            act.setCheckable(True)
            act.setChecked(self.visualizer.mode == mode)
            act.triggered.connect(lambda chk, m=mode: self._set_visual_mode(m))
            vis_menu.addAction(act)

        devices_menu = menu.addMenu(self.tr("audio_output"))
        devices_menu.setStyleSheet(MENU_STYLE)
        current_dev_id = self.player.get_current_device_id()
        for dev in self.player.get_audio_devices():
            act = QAction(dev.description(), self)
            act.setCheckable(True)
            act.setChecked(dev.id() == current_dev_id)
            act.triggered.connect(lambda chk, d=dev: self._change_audio_device(d))
            devices_menu.addAction(act)

        menu.exec(pos)
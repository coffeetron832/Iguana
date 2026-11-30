from PyQt6.QtWidgets import QListWidget, QAbstractItemView, QMenu
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter, QAction

from .icons import create_svg_icon
from .styles import GREEN, MENU_STYLE, LIST_STYLE

DRAG_ICON = "drag"  # Icono de arrastre en la fila que tiene el ratón encima


class Track:
    """Una pista: ruta y metadatos en un solo objeto (evita listas paralelas)."""
    __slots__ = ("path", "meta")

    def __init__(self, path, meta):
        self.path = path
        self.meta = meta

    @property
    def title(self):
        return self.meta.get("title") or ""

    @property
    def artist(self):
        return self.meta.get("artist") or ""


class PlaylistListWidget(QListWidget):
    """Lista de reproducción con:
    - icono de arrastre a la izquierda de la fila con el ratón encima;
    - clic derecho sobre una fila: menú con la acción de quitar;
    - reordenamiento arrastrando filas (se aplica al soltar);
    - Supr para quitar la fila seleccionada (requiere foco en la lista)."""

    remove_requested = pyqtSignal(int)
    # Se emite al soltar una fila: (fila_origen, fila_destino)
    order_changed = pyqtSignal(int, int)

    def __init__(self, parent=None, remove_text="Quitar"):
        super().__init__(parent)
        self._remove_text = remove_text
        self._hover_row = -1
        self._drag_source_row = -1
        # Necesario para que la lista reciba Supr y las flechas dentro del menú
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet(LIST_STYLE)
        # Arrastre interno: reordena las filas de la propia lista
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragEnabled(True)
        self.setDropIndicatorShown(True)

    def _remove_row_deferred(self, index):
        # Diferido: no modificar la lista mientras aún está dentro de su propio evento o menú
        QTimer.singleShot(0, lambda i=index: self.remove_requested.emit(i))

    def mouseMoveEvent(self, event):
        row = self.indexAt(event.position().toPoint()).row()
        if row != self._hover_row:
            self._hover_row = row
            self.viewport().update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hover_row = -1
        self.viewport().update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            # Clic derecho: menú de la fila, sin seleccionarla ni dejarla lista para borrar
            row = self.indexAt(event.position().toPoint()).row()
            if row >= 0:
                index = self.item(row).data(Qt.ItemDataRole.UserRole)
                # Padre = ventana principal, para que el menú no herede estilos de la lista
                menu = QMenu(self.window())
                menu.setStyleSheet(MENU_STYLE)
                act = QAction(self._remove_text, menu)
                menu.addAction(act)
                chosen = menu.exec(event.globalPosition().toPoint())
                if chosen is act:
                    self._remove_row_deferred(index)
            event.accept()
            return

        self._drag_source_row = self.indexAt(event.position().toPoint()).row()
        super().mousePressEvent(event)

    def dropEvent(self, event):
        source = self._drag_source_row
        target_index = self.indexAt(event.position().toPoint())
        target = target_index.row() if target_index.isValid() else self.count() - 1
        # Qt mueve la fila visualmente
        super().dropEvent(event)
        self._drag_source_row = -1
        if source >= 0 and target >= 0 and source != target:
            # Diferido: no tocar la lista mientras aún está dentro de su propio evento
            QTimer.singleShot(0, lambda s=source, t=target: self.order_changed.emit(s, t))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete:
            item = self.currentItem()
            if item is not None:
                self._remove_row_deferred(item.data(Qt.ItemDataRole.UserRole))
                event.accept()
                return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._hover_row < 0 or self._hover_row >= self.count():
            return
        # Icono de arrastre a la izquierda de la fila
        if DRAG_ICON:
            row_rect = self.visualItemRect(self.item(self._hover_row))
            painter = QPainter(self.viewport())
            icon = create_svg_icon(DRAG_ICON, color=GREEN, size=12)
            icon_y = row_rect.center().y() - 6
            painter.drawPixmap(row_rect.left() + 3, icon_y, icon.pixmap(12, 12))
            painter.end()
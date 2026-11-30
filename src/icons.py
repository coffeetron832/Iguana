from PyQt6.QtCore import Qt, QByteArray
from PyQt6.QtGui import QPainter, QPixmap, QIcon
from PyQt6.QtSvg import QSvgRenderer

SVG_ICONS = {
    "play": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3" fill="{color}"/></svg>',
    "pause": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2"><rect x="6" y="4" width="4" height="16" fill="{color}"/><rect x="14" y="4" width="4" height="16" fill="{color}"/></svg>',
    "prev": '<svg viewBox="0 0 24 24" fill="{color}"><polygon points="11,6 2,12 11,18"/><polygon points="22,6 13,12 22,18"/></svg>',
    "next": '<svg viewBox="0 0 24 24" fill="{color}"><polygon points="13,6 22,12 13,18"/><polygon points="2,6 11,12 2,18"/></svg>',
    "eject": '<svg viewBox="0 0 24 24" fill="{color}"><polygon points="12,5 5,15 19,15"/><rect x="5" y="17" width="14" height="2"/></svg>',
    "volume": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"><path d="M11 5L6 9H2v6h4l5 4V5z" fill="{color}"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>',
    "volume_off": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5L6 9H2v6h4l5 4V5z" fill="{color}"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>',
    "help": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "close": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
    "shuffle": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/><line x1="4" y1="4" x2="9" y2="9"/></svg>',
    "loop": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>',
    "lang": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    "playlist": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>',
    "drag": '<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"><line x1="4" y1="8" x2="20" y2="8"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="16" x2="20" y2="16"/></svg>',
}

def create_svg_icon(symbol_type, color="#84cc16", size=16):
    svg_str = SVG_ICONS.get(symbol_type, "").format(color=color)
    renderer = QSvgRenderer(QByteArray(svg_str.encode('utf-8')))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)
import os
import mutagen
from mutagen.id3 import APIC
from mutagen.flac import Picture
from PyQt6.QtGui import QImage, QPixmap


def _clean(value):
    """Devuelve el texto recortado, o None si está vacío."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def extract_cover_art(file_path):
    """Devuelve un QPixmap con la carátula, o None si no hay imagen válida."""
    try:
        audio = mutagen.File(file_path)
        if audio is None:
            return None

        image_data = None
        if hasattr(audio, "tags") and audio.tags:
            for tag in audio.tags.values():
                if isinstance(tag, APIC):
                    image_data = tag.data
                    break

        if image_data is None and hasattr(audio, "pictures") and audio.pictures:
            for pic in audio.pictures:
                if isinstance(pic, Picture):
                    image_data = pic.data
                    break

        if image_data is None:
            return None

        img = QImage()
        img.loadFromData(image_data)
        if img.isNull():
            return None
        return QPixmap.fromImage(img)
    except Exception:
        return None


def get_track_info(file_path):
    """Devuelve los metadatos de la pista. Los campos sin dato valen None;
    la interfaz debe traducir el texto de esos casos con tr()."""
    base_name = os.path.splitext(os.path.basename(file_path))[0]

    info = {
        "title": _clean(base_name),
        "artist": None,
        "album": None,
        "date": None,
        "track": None,
        "genre": None,
    }
    try:
        audio = mutagen.File(file_path, easy=True)
        if audio:
            info["title"] = _clean(audio["title"][0]) if "title" in audio else info["title"]
            info["artist"] = _clean(audio["artist"][0]) if "artist" in audio else None
            info["album"] = _clean(audio["album"][0]) if "album" in audio else None

            if "date" in audio:
                info["date"] = _clean(audio["date"][0])
            elif "year" in audio:
                info["date"] = _clean(audio["year"][0])

            if "tracknumber" in audio:
                info["track"] = _clean(audio["tracknumber"][0])
            elif "track" in audio:
                info["track"] = _clean(audio["track"][0])

            if "genre" in audio:
                genres = [_clean(g) for g in audio["genre"]]
                genres = [g for g in genres if g]
                info["genre"] = ", ".join(genres) if genres else None
    except Exception:
        pass
    return info


def get_track_duration(file_path):
    try:
        audio = mutagen.File(file_path)
        if audio and hasattr(audio, "info") and hasattr(audio.info, "length"):
            return max(1.0, float(audio.info.length))
    except Exception:
        pass
    return 180.0


def format_time(seconds):
    """Formatea segundos como MM:SS, o como H:MM:SS si la pista supera una hora."""
    total = int(seconds)
    hours, rest = divmod(total, 3600)
    mins, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"
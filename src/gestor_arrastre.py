from pathlib import Path

from .styles import AUDIO_EXTENSIONS


class GestorArrastreArchivos:
    @staticmethod
    def procesar_elementos_arrastrados(urls):
        """Devuelve las rutas de audio válidas de una lista de QUrl (archivos o carpetas)."""
        return GestorArrastreArchivos._recopilar(urls)[0]

    @staticmethod
    def contar_omitidos(urls):
        """Devuelve cuántos archivos no válidos se omitirían de la lista de QUrl."""
        return GestorArrastreArchivos._recopilar(urls)[1]

    @staticmethod
    def _recopilar(urls):
        if not urls:
            return [], 0

        validos = []
        omitidos = 0

        for url in urls:
            local_path = url.toLocalFile()
            if not local_path:
                continue

            path_obj = Path(local_path)
            if path_obj.is_file():
                if path_obj.suffix.lower() in AUDIO_EXTENSIONS:
                    validos.append(str(path_obj))
                else:
                    omitidos += 1
            elif path_obj.is_dir():
                # Búsqueda recursiva si arrastran una carpeta completa
                for p in path_obj.rglob("*"):
                    if not p.is_file():
                        continue
                    if p.suffix.lower() in AUDIO_EXTENSIONS:
                        validos.append(str(p))
                    # Los archivos no audio dentro de carpetas no se cuentan como omitidos:
                    # serían casi siempre ruido (imágenes, .txt, etc.)

        validos.sort()
        return validos, omitidos
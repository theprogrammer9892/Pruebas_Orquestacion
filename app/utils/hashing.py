from pathlib import Path
import hashlib


def calculate_file_sha256(file_path: str | Path) -> str:
    """
    Calcula hash SHA256 de un archivo.
    Sirve para evitar reingestar el mismo JSON varias veces.
    """
    path = Path(file_path)
    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()
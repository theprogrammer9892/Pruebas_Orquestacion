from pathlib import Path
from typing import Any
import json


def load_json_file(file_path: str | Path) -> Any:
    """
    Carga un archivo JSON y devuelve su contenido Python.
    Acepta archivos .json o .txt siempre que el contenido sea JSON válido.
    """
    path = Path(file_path)

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)
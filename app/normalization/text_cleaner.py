import re
import unicodedata


def remove_accents(value: str) -> str:
    """
    Elimina tildes y diacríticos.
    Ejemplo: 'extorsión' -> 'extorsion'
    """
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def normalize_spaces(value: str) -> str:
    """
    Reduce espacios múltiples y limpia extremos.
    """
    return re.sub(r"\s+", " ", value).strip()


def normalize_text(value: str | None) -> str:
    """
    Normalización base para búsquedas:
    - maneja None
    - minúsculas
    - sin tildes
    - espacios limpios
    """
    if value is None:
        return ""

    value = str(value)
    value = value.lower()
    value = remove_accents(value)
    value = normalize_spaces(value)
    return value


def normalize_tag(value: str | None) -> str:
    """
    Normaliza tags para búsqueda y deduplicación.
    """
    return normalize_text(value)
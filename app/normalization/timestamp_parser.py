import re


FRAME_ID_PATTERN = re.compile(r"FRAME_(\d{2}):(\d{2}):(\d{2})")


def frame_id_to_seconds(frame_id: str | None) -> float | None:
    """
    Convierte frame_id tipo FRAME_00:01:33 a segundos.

    Ejemplo:
    FRAME_00:01:33 -> 93
    """
    if not frame_id:
        return None

    match = FRAME_ID_PATTERN.search(frame_id)

    if not match:
        return None

    hours = int(match.group(1))
    minutes = int(match.group(2))
    seconds = int(match.group(3))

    return float(hours * 3600 + minutes * 60 + seconds)
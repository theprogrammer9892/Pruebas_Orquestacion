from pathlib import Path

from app.core.config import settings
from app.ingestion.ingest_textual_json import ingest_textual_json_file
from app.ingestion.ingest_visual_json import ingest_visual_json_file


SUPPORTED_PATTERNS = ("*.json", "*.txt")


def find_files(directory: str) -> list[Path]:
    base_dir = Path(directory)

    if not base_dir.exists():
        print(f"Directory does not exist: {base_dir}")
        return []

    files: list[Path] = []

    for pattern in SUPPORTED_PATTERNS:
        files.extend(base_dir.glob(pattern))

    return sorted(files)


def print_result(result: dict) -> None:
    print("-" * 80)
    for key, value in result.items():
        print(f"{key}: {value}")


def main() -> None:
    textual_files = find_files(settings.textual_json_dir)
    visual_files = find_files(settings.visual_json_dir)

    print(f"Textual files found: {len(textual_files)}")
    print(f"Visual files found: {len(visual_files)}")

    print("\nINGESTING TEXTUAL JSON FILES")
    for file_path in textual_files:
        result = ingest_textual_json_file(file_path)
        print_result(result)

    print("\nINGESTING VISUAL JSON FILES")
    for file_path in visual_files:
        result = ingest_visual_json_file(file_path)
        print_result(result)


if __name__ == "__main__":
    main()
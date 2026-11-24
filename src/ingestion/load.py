import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion import config
from src.ingestion.storage import VolumeStorage

def main() -> None:
    storage = VolumeStorage(config.VOLUME_ROOT, config.DATABRICKS_HOST, config.DATABRICKS_TOKEN)
    content = storage.read_text("exports/gold_summary.json")

    if content is None:
        raise FileNotFoundError(
            f"No se encontró 'exports/gold_summary.json' dentro de {config.VOLUME_ROOT}"
        )

    output_path = PROJECT_ROOT / "docs" / "gold_summary.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(f"Descarga completada: {output_path}")

if __name__ == "__main__":
    main()
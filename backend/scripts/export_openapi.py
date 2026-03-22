import json
import sys
from pathlib import Path

from app.main import app


def export_openapi_schema(output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    schema = app.openapi()
    output_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    return output_path


def main() -> int:
    default_output_path = Path(__file__).resolve().parents[1] / "openapi.json"
    output_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_output_path
    export_openapi_schema(output_path.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

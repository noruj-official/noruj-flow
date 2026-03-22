import csv
from typing import Any

from app.domain.entities.transformation import (
    TransformationRequest,
    TransformationResult,
)
from app.domain.interfaces.transformer import Transformer
from app.infrastructure.transformers._common import apply_field_map


class CsvTransformer(Transformer):
    @property
    def transformer_type(self) -> str:
        return "csv"

    def transform(self, request: TransformationRequest) -> TransformationResult:
        records = self._normalize_payload(request.payload)
        field_map = request.options.get("field_map", {})
        transformed_records = apply_field_map(records, field_map)
        return TransformationResult(
            records=transformed_records,
            metadata={"record_count": len(transformed_records)},
        )

    def _normalize_payload(self, payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, str):
            reader = csv.DictReader(payload.splitlines())
            return [dict(row) for row in reader]
        if isinstance(payload, list):
            return [dict(item) for item in payload]
        raise ValueError("CSV transformer payload must be a CSV string or list of records")

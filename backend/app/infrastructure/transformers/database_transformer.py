from typing import Any

from app.domain.entities.transformation import (
    TransformationRequest,
    TransformationResult,
)
from app.domain.interfaces.transformer import Transformer
from app.infrastructure.transformers._common import apply_field_map


class DatabaseTransformer(Transformer):
    @property
    def transformer_type(self) -> str:
        return "database"

    def transform(self, request: TransformationRequest) -> TransformationResult:
        records = self._normalize_payload(request.payload)
        field_map = request.options.get("field_map", {})
        transformed_records = apply_field_map(records, field_map)
        return TransformationResult(
            records=transformed_records,
            metadata={"record_count": len(transformed_records)},
        )

    def _normalize_payload(self, payload: Any) -> list[dict[str, Any]]:
        if not isinstance(payload, list):
            raise ValueError("Database transformer payload must be a list of row records")
        return [dict(row) for row in payload]

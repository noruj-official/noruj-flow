import json
from typing import Any

from app.domain.entities.transformation import (
    TransformationRequest,
    TransformationResult,
)
from app.domain.interfaces.transformer import Transformer
from app.infrastructure.transformers._common import apply_field_map


class JsonTransformer(Transformer):
    @property
    def transformer_type(self) -> str:
        return "json"

    def transform(self, request: TransformationRequest) -> TransformationResult:
        records = self._normalize_payload(request.payload)
        field_map = request.options.get("field_map", {})
        transformed_records = apply_field_map(records, field_map)
        return TransformationResult(
            records=transformed_records,
            metadata={"record_count": len(transformed_records)},
        )

    def _normalize_payload(self, payload: Any) -> list[dict[str, Any]]:
        normalized_payload = payload
        if isinstance(payload, str):
            normalized_payload = json.loads(payload)
        if isinstance(normalized_payload, dict):
            return [dict(normalized_payload)]
        if isinstance(normalized_payload, list):
            return [dict(item) for item in normalized_payload]
        raise ValueError("JSON transformer payload must be JSON object, array, or JSON string")

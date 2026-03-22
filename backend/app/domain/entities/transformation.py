from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TransformationRequest:
    transformer_type: str
    payload: Any
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TransformationResult:
    records: list[dict[str, Any]]
    metadata: dict[str, Any] = field(default_factory=dict)

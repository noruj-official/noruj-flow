from app.domain.entities.transformation import (
    TransformationRequest,
    TransformationResult,
)
from app.domain.interfaces.transformer import Transformer


class TransformerRegistry:
    def __init__(self) -> None:
        self._transformers: dict[str, Transformer] = {}

    def register(self, transformer: Transformer) -> None:
        self._transformers[transformer.transformer_type] = transformer

    def resolve(self, transformer_type: str) -> Transformer:
        transformer = self._transformers.get(transformer_type)
        if transformer is None:
            raise ValueError(f"Transformer '{transformer_type}' is not registered")
        return transformer

    def available_types(self) -> tuple[str, ...]:
        return tuple(sorted(self._transformers.keys()))


class TransformationPipeline:
    def __init__(self, registry: TransformerRegistry) -> None:
        self._registry = registry

    def execute(self, request: TransformationRequest) -> TransformationResult:
        transformer = self._registry.resolve(request.transformer_type)
        return transformer.transform(request)

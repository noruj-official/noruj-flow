from abc import ABC, abstractmethod

from app.domain.entities.transformation import (
    TransformationRequest,
    TransformationResult,
)


class Transformer(ABC):
    @property
    @abstractmethod
    def transformer_type(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def transform(self, request: TransformationRequest) -> TransformationResult:
        raise NotImplementedError

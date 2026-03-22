from app.application.services.transformation_pipeline import (
    TransformationPipeline,
    TransformerRegistry,
)
from app.infrastructure.transformers.csv_transformer import CsvTransformer
from app.infrastructure.transformers.database_transformer import DatabaseTransformer
from app.infrastructure.transformers.json_transformer import JsonTransformer


def build_transformation_pipeline() -> TransformationPipeline:
    registry = TransformerRegistry()
    registry.register(CsvTransformer())
    registry.register(JsonTransformer())
    registry.register(DatabaseTransformer())
    return TransformationPipeline(registry)

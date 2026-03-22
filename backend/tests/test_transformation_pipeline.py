import unittest

from app.application.services.transformation_pipeline import (
    TransformationPipeline,
    TransformerRegistry,
)
from app.application.services.transformation_service import build_transformation_pipeline
from app.domain.entities.transformation import (
    TransformationRequest,
    TransformationResult,
)
from app.domain.interfaces.transformer import Transformer


class UpperCaseTransformer(Transformer):
    @property
    def transformer_type(self) -> str:
        return "uppercase"

    def transform(self, request: TransformationRequest) -> TransformationResult:
        value = str(request.payload).upper()
        return TransformationResult(records=[{"value": value}], metadata={"record_count": 1})


class TransformationPipelineTests(unittest.TestCase):
    def test_default_pipeline_executes_csv_json_and_database_transformers(self) -> None:
        pipeline = build_transformation_pipeline()

        csv_result = pipeline.execute(
            TransformationRequest(
                transformer_type="csv",
                payload="name,age\nAlice,30\nBob,34",
                options={"field_map": {"name": "full_name"}},
            )
        )
        json_result = pipeline.execute(
            TransformationRequest(
                transformer_type="json",
                payload='[{"country":"NO"},{"country":"SE"}]',
                options={"field_map": {"country": "code"}},
            )
        )
        database_result = pipeline.execute(
            TransformationRequest(
                transformer_type="database",
                payload=[{"id": 1, "amount": 100}],
                options={"field_map": {"id": "order_id"}},
            )
        )

        self.assertEqual(csv_result.records[0]["full_name"], "Alice")
        self.assertEqual(json_result.records[1]["code"], "SE")
        self.assertEqual(database_result.records[0]["order_id"], 1)

    def test_registry_supports_custom_transformer_registration(self) -> None:
        registry = TransformerRegistry()
        registry.register(UpperCaseTransformer())
        pipeline = TransformationPipeline(registry)

        result = pipeline.execute(
            TransformationRequest(transformer_type="uppercase", payload="noruj-flow")
        )

        self.assertEqual(result.records[0]["value"], "NORUJ-FLOW")
        self.assertEqual(result.metadata["record_count"], 1)


if __name__ == "__main__":
    unittest.main()

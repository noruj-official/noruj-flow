from typing import Any


def apply_field_map(
    records: list[dict[str, Any]],
    field_map: dict[str, str],
) -> list[dict[str, Any]]:
    if not field_map:
        return [dict(record) for record in records]
    transformed: list[dict[str, Any]] = []
    for record in records:
        transformed_record: dict[str, Any] = {}
        for source_key, target_key in field_map.items():
            transformed_record[target_key] = record.get(source_key)
        transformed.append(transformed_record)
    return transformed

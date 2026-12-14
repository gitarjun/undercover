"""Tests for the backend API contract."""

from fastapi.testclient import TestClient


def test_every_operation_follows_api_rules(client: TestClient):
    schema = client.get("/openapi.json").json()
    for path in schema["paths"].values():
        for operation in path.values():
            assert operation["operationId"]
            assert "\n" not in operation["description"].strip()
            for parameter in operation.get("parameters", []):
                assert parameter["required"] is True

            body = operation.get("requestBody")
            if body is None:
                continue
            assert body["required"] is True
            schema_ref = body["content"]["application/json"]["schema"]
            if "$ref" in schema_ref:
                name = schema_ref["$ref"].rsplit("/", maxsplit=1)[-1]
                body_schema = schema["components"]["schemas"][name]
            else:
                body_schema = schema_ref
            assert set(body_schema.get("properties", {})) == set(
                body_schema.get("required", [])
            )

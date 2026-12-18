"""Read spec/empowsec-api.yaml: operations, examples and schemas for the offline tests."""

from __future__ import annotations

import functools
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

SPEC_PATH = Path(__file__).resolve().parent.parent / "spec" / "empowsec-api.yaml"
HTTP_METHODS = ("get", "post", "put", "patch", "delete")


@dataclass(frozen=True)
class SpecOperation:
    operation_id: str
    method: str
    path: str
    raw: dict[str, Any]

    @property
    def scopes(self) -> frozenset[str]:
        return frozenset(
            scope for requirement in self.raw.get("security", []) for scopes in requirement.values() for scope in scopes
        )


@functools.lru_cache(maxsize=1)
def load_spec() -> dict[str, Any]:
    with SPEC_PATH.open(encoding="utf-8") as handle:
        spec: dict[str, Any] = yaml.safe_load(handle)
    return spec


def operations() -> dict[str, SpecOperation]:
    result: dict[str, SpecOperation] = {}
    for path, item in load_spec()["paths"].items():
        for method in HTTP_METHODS:
            if method in item:
                raw = item[method]
                result[raw["operationId"]] = SpecOperation(raw["operationId"], method.upper(), path, raw)
    return result


def resolve(node: Any) -> Any:
    """Follow a local ``$ref``."""
    while isinstance(node, dict) and "$ref" in node:
        node = pointer(node["$ref"].lstrip("#"))
    return node


def pointer(path: str) -> Any:
    """Resolve a JSON pointer such as ``/components/schemas/PartnerCompany``."""
    node: Any = load_spec()
    for part in path.strip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def _first_example(content: dict[str, Any]) -> Any:
    if "examples" in content:
        return next(iter(content["examples"].values()))["value"]
    return content.get("example")


def success_example(operation_id: str) -> tuple[int, Any]:
    """Status code and example body of the operation's success answer."""
    raw = operations()[operation_id].raw
    for status in sorted(raw["responses"]):
        if status.startswith("2"):
            response = resolve(raw["responses"][status])
            if "content" not in response:  # 204 No Content
                return int(status), None
            return int(status), _first_example(response["content"]["application/json"])
    raise LookupError(operation_id)


def success_headers(operation_id: str) -> dict[str, str]:
    """The example values of the headers of the operation's success answer."""
    raw = operations()[operation_id].raw
    for status in sorted(raw["responses"]):
        if status.startswith("2"):
            headers = resolve(raw["responses"][status]).get("headers", {})
            return {name: str(resolve(header)["example"]) for name, header in headers.items() if "example" in header}
    raise LookupError(operation_id)


def request_example(operation_id: str) -> Any:
    raw = operations()[operation_id].raw
    if "requestBody" not in raw:
        return None
    return _first_example(raw["requestBody"]["content"]["application/json"])


def error_examples() -> list[tuple[str, int, Any]]:
    """Every documented error example: (operationId, status, body)."""
    found: list[tuple[str, int, Any]] = []
    for operation in operations().values():
        for status, response in operation.raw["responses"].items():
            if status.startswith("2"):
                continue
            content = resolve(response).get("content", {}).get("application/json", {})
            examples = [item["value"] for item in content.get("examples", {}).values()]
            if "example" in content:
                examples.append(content["example"])
            found.extend((operation.operation_id, int(status), body) for body in examples)
    return found


def object_schema(schema: Any) -> tuple[set[str], set[str]]:
    """Property names and required names of an object schema (``allOf`` merged)."""
    schema = resolve(schema)
    properties: set[str] = set(schema.get("properties", {}))
    required: set[str] = set(schema.get("required", []))
    for part in schema.get("allOf", []):
        more_properties, more_required = object_schema(part)
        properties |= more_properties
        required |= more_required
    return properties, required

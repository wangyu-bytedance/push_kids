"""Read-only EDU-00 proposal probe. Run with isolated OpenAPI validation dependencies."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

HERE = Path(__file__).resolve().parent
raw = (HERE / "EDU-CONTRACTS-02.openapi.json").read_bytes()
doc = json.loads(raw)
delta = json.loads((HERE / "contract-03.delta.json").read_bytes())
cases = json.loads((HERE / "examples-03.json").read_bytes())
assert hashlib.sha256(raw).hexdigest() == delta["base_sha256"]
operations = {o["operationId"]: o for route in doc["paths"].values() for o in route.values()}
schemas = doc["components"]["schemas"]


def valid(name, payload):
    root = {"components": doc["components"], "$ref": f"#/components/schemas/{name}"}
    return Draft202012Validator(root, format_checker=FormatChecker()).is_valid(payload)


def data_schema(operation):
    success = next(v for code, v in operation["responses"].items() if code.startswith("2"))
    return success["content"]["application/json"]["schema"]["properties"]


assert operations["cancelPending"]["requestBody"]["content"]["application/json"]["schema"] == {
    "$ref": "#/components/schemas/Version"
}
assert valid("Version", {"expected_revision": 1})
assert not valid("Version", cases["pass"][0][1])
assert not valid("Select", cases["pass"][1][1])
assert not valid("Select", cases["fail"][2][1])
assert not any("receipt" in path for path in doc["paths"] if "{batch_id}" in path)
assert all("operation_id" not in schemas[k]["properties"] for k in ("Batch", "Aggregate"))
assert all("{operation_id}" in path for path in doc["paths"] if "receipts" in path)
print("02 reproduced C01 version only / C02 no exclusions or 123 ids / C03 no batch receipt index")

assert not schemas.keys() & delta["schemas"].keys()
schemas.update(delta["schemas"])
doc["info"]["version"] = delta["version"]
addition = delta["add"]
new = deepcopy(operations[addition["template"]])
new["operationId"] = addition["operationId"]
new["parameters"] = [p for p in new["parameters"] if p["name"] in addition["parameters"]]
assert [p["name"] for p in new["parameters"]] == addition["parameters"]
assert addition["path"] not in doc["paths"]
doc["paths"][addition["path"]] = {"get": new}
data_schema(new)["data"] = {"$ref": "#/components/schemas/" + addition["response"]}
for name, change in delta["changes"].items():
    op = operations[name]
    if "response" in change:
        data_schema(op)["data"] = {"$ref": "#/components/schemas/" + change["response"]}
    if "request" in change:
        op["requestBody"]["content"]["application/json"]["schema"] = {
            "$ref": "#/components/schemas/" + change["request"]
        }
for op in [new, *(operations[k] for k in delta["changes"])]:
    header = next(p for p in op["parameters"] if p["name"] == "X-Client-Capabilities")
    header["schema"] = {
        "type": "string",
        "maxLength": 512,
        "allOf": [header["schema"], {"pattern": r"(^|,)[ ]*education-2\.1[ ]*(,|$)"}],
    }
    next(v for k, v in op["responses"].items() if k.startswith("2"))["description"] = delta[
        "version"
    ]
validate(doc)
for label, expected in (("pass", True), ("fail", False)):
    for index, (schema, data) in enumerate(cases[label]):
        assert valid(schema, data) == expected, (schema, label, index)
print(
    "03 DRAFT",
    len(doc["paths"]),
    len(operations) + 1,
    len(schemas),
    len(cases["pass"]),
    len(cases["fail"]),
)

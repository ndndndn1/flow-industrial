from __future__ import annotations

import uuid
from typing import Any

SCHEMA_VERSION = "1.1.0"


def op_telemetry_protocol(data):
    required = data.get("required_fields", ["timestamp", "value"])
    valid, invalid = [], []
    for index, sample in enumerate(data.get("samples", [])):
        (valid if all(key in sample for key in required) else invalid).append(index if any(key not in sample for key in required) else sample)
    valid = sorted((x for x in valid if isinstance(x, dict)), key=lambda x: str(x.get("timestamp")))
    return {"samples": valid, "invalid_indexes": invalid, "protocol": data.get("protocol", "generic")}
def op_spc_traceability(data):
    import math
    values = [float(x) for x in data.get("values", [])]
    mean = sum(values)/len(values) if values else 0.0
    sigma = math.sqrt(sum((x-mean)**2 for x in values)/len(values)) if values else 0.0
    return {"center": mean, "ucl": mean+3*sigma, "lcl": mean-3*sigma, "out_of_control": [i for i, x in enumerate(values) if abs(x-mean) > 3*sigma], "trace_ids": list(dict.fromkeys(data.get("trace_ids", [])))}


OPERATIONS = {
    "telemetry-protocol": op_telemetry_protocol,
    "spc-traceability": op_spc_traceability
}


def dispatch(envelope: dict[str, Any]) -> dict[str, Any]:
    module = envelope.get("module")
    if module not in OPERATIONS:
        raise ValueError(f"unknown module: {module}")
    run_id = str(envelope.get("run_id") or uuid.uuid4())
    output = OPERATIONS[module](envelope.get("input") or {})
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "module": module,
        "output": output,
        "lineage": {"run_id": run_id, "module": module},
    }

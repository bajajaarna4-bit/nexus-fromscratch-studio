from __future__ import annotations

import json
import uuid
from typing import Any, Dict, Optional


class ArtifactSizeError(ValueError):
    pass


class ArtifactStore:
    """Typed artifact store for inter-node data passing with size limits and reference pointers."""

    def __init__(self, max_inline_bytes: int = 8192, max_total_bytes: int = 5_000_000) -> None:
        self.max_inline_bytes = max_inline_bytes
        self.max_total_bytes = max_total_bytes
        self._store: Dict[str, Dict[str, Any]] = {}

    def put(self, run_id: str, node_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        serialized = json.dumps(data, default=str).encode("utf-8")
        size = len(serialized)
        if size > self.max_total_bytes:
            raise ArtifactSizeError(
                f"Artifact from node '{node_id}' exceeds max allowed size ({size} > {self.max_total_bytes} bytes)"
            )

        if size <= self.max_inline_bytes:
            return data

        artifact_id = f"art_{uuid.uuid4().hex[:12]}"
        self._store[artifact_id] = {
            "run_id": run_id,
            "node_id": node_id,
            "size_bytes": size,
            "data": data,
        }
        return {
            "artifact_ref": f"artifact://{artifact_id}",
            "size_bytes": size,
            "node_id": node_id,
        }

    def get(self, artifact_ref: str) -> Optional[Dict[str, Any]]:
        if not artifact_ref.startswith("artifact://"):
            return None
        art_id = artifact_ref.removeprefix("artifact://")
        entry = self._store.get(art_id)
        return entry["data"] if entry else None

    def resolve_inputs(self, inputs: Dict[str, Any], node_outputs: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Resolves references like 'node_a.field' or 'artifact://...' from prior node outputs."""
        resolved: Dict[str, Any] = {}
        for k, v in inputs.items():
            if isinstance(v, str) and v.startswith("artifact://"):
                art = self.get(v)
                resolved[k] = art if art is not None else v
            elif isinstance(v, str) and "." in v:
                parts = v.split(".", 1)
                src_node, src_field = parts[0], parts[1]
                if src_node in node_outputs and isinstance(node_outputs[src_node], dict):
                    resolved[k] = node_outputs[src_node].get(src_field, v)
                else:
                    resolved[k] = v
            else:
                resolved[k] = v
        return resolved

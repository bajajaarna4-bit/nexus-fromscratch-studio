from __future__ import annotations

import collections
from typing import Dict, List, Set

from backend.app.domain.schemas import DAGDefinition
from backend.app.security.sanitizer import OutputSanitizer


class DAGValidationError(ValueError):
    pass


class DAGValidator:
    """Validates DAG topology (cycle-free), capability existence, and security allow-lists."""

    @classmethod
    def validate(
        cls,
        dag: DAGDefinition,
        known_capabilities: Set[str] | None = None,
        enforce_action_allowlist: bool = True,
    ) -> List[str]:
        """Validates the DAG and returns a valid topological execution order of node_ids."""
        if not dag.nodes:
            raise DAGValidationError("DAG must contain at least one node")

        node_ids = [n.node_id for n in dag.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise DAGValidationError("DAG contains duplicate node_id values")

        node_set = set(node_ids)
        adj: Dict[str, List[str]] = collections.defaultdict(list)
        in_degree: Dict[str, int] = {nid: 0 for nid in node_ids}

        # Validate capabilities and dependencies
        for node in dag.nodes:
            if enforce_action_allowlist and not OutputSanitizer.validate_planner_action(node.capability):
                raise DAGValidationError(
                    f"Security Violation: Capability '{node.capability}' on node '{node.node_id}' is not in the planner allow-list"
                )
            if known_capabilities is not None and node.capability not in known_capabilities:
                raise DAGValidationError(
                    f"Unknown capability '{node.capability}' requested by node '{node.node_id}'"
                )

            for dep in node.dependencies:
                if dep not in node_set:
                    raise DAGValidationError(
                        f"Node '{node.node_id}' depends on unknown node '{dep}'"
                    )
                if dep == node.node_id:
                    raise DAGValidationError(f"Self-loop detected on node '{node.node_id}'")
                adj[dep].append(node.node_id)
                in_degree[node.node_id] += 1

        # Kahn's algorithm for cycle detection & topological sort
        queue = collections.deque([nid for nid, deg in in_degree.items() if deg == 0])
        topo_order: List[str] = []

        while queue:
            curr = queue.popleft()
            topo_order.append(curr)
            for nxt in adj[curr]:
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    queue.append(nxt)

        if len(topo_order) != len(node_ids):
            raise DAGValidationError("Cycle detected in workflow DAG; execution graphs must be acyclic")

        return topo_order

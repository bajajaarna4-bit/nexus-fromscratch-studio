"""Sandboxed workspace file reader with path traversal protection."""

from __future__ import annotations
import os
from pathlib import Path
from typing import Any
from backend.app.tools.base import BaseTool, ToolPermissionScope


ALLOWED_BASE_DIR = Path(os.getcwd()).resolve()


class WorkspaceFileReaderTool(BaseTool):
    """Safely inspects authorized project files in the workspace."""

    name = "workspace_file_reader"
    description = (
        "Read contents of a file within the workspace. "
        "Strictly verifies path traversal boundaries and rejects unauthorized directory escapes."
    )
    scope = ToolPermissionScope.READ_ONLY
    is_sandboxed = True

    parameters_schema = {
        "type": "object",
        "properties": {
            "relative_path": {
                "type": "string",
                "description": "Path relative to workspace root, e.g. 'README.md' or 'docs/plan.md'"
            },
            "max_lines": {
                "type": "integer",
                "default": 100,
                "description": "Maximum number of lines to return"
            }
        },
        "required": ["relative_path"]
    }

    async def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        rel_path = str(arguments.get("relative_path", "")).strip()
        max_lines = min(int(arguments.get("max_lines", 100)), 500)

        if not rel_path:
            return {"error": "Path cannot be empty."}

        # Resolve path and check boundaries
        target_path = (ALLOWED_BASE_DIR / rel_path).resolve()
        try:
            target_path.relative_to(ALLOWED_BASE_DIR)
        except ValueError:
            return {
                "error": f"Path traversal attack blocked: '{rel_path}' escapes allowed workspace boundaries."
            }

        if not target_path.exists():
            return {"error": f"File '{rel_path}' does not exist."}

        if not target_path.is_file():
            return {"error": f"Path '{rel_path}' is not a regular file."}

        # Read lines safely
        with open(target_path, "r", encoding="utf-8", errors="replace") as f:
            lines = [f.readline() for _ in range(max_lines)]

        return {
            "file_path": rel_path,
            "line_count": len(lines),
            "content": "".join(lines)
        }

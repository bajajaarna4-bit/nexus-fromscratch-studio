"""Secure AST-isolated Sandboxed Python Execution Engine."""

from __future__ import annotations
import ast
import asyncio
import io
import math
import statistics
import sys
from typing import Any
from backend.app.tools.base import BaseTool, ToolPermissionScope


BLOCKED_MODULES = {
    "os", "sys", "subprocess", "socket", "urllib", "requests", "http",
    "shutil", "posix", "nt", "importlib", "ctypes", "threading", "multiprocessing",
    "asyncio", "signal", "builtins", "__builtin__", "pty", "commands"
}

BLOCKED_CALLS = {
    "eval", "exec", "compile", "open", "__import__", "globals", "locals",
    "getattr", "setattr", "delattr", "hasattr", "breakpoint", "input",
    "memoryview", "super"
}

BLOCKED_ATTRS = {
    "__subclasses__", "__bases__", "__class__", "__code__", "__globals__",
    "__dict__", "__module__", "__closure__", "__builtins__"
}


class ASTSafetyChecker(ast.NodeVisitor):
    """Inspects Python Abstract Syntax Tree to block hazardous operations."""

    def __init__(self) -> None:
        self.violations: list[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            base_module = alias.name.split(".")[0]
            if base_module in BLOCKED_MODULES:
                self.violations.append(f"Import of forbidden module '{alias.name}' is strictly blocked.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module:
            base_module = node.module.split(".")[0]
            if base_module in BLOCKED_MODULES:
                self.violations.append(f"Import from forbidden module '{node.module}' is strictly blocked.")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
            self.violations.append(f"Invocation of dangerous builtin '{node.func.id}()' is prohibited.")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in BLOCKED_ATTRS:
            self.violations.append(f"Access to internal reflection attribute '{node.attr}' is prohibited.")
        self.generic_visit(node)


def build_safe_globals() -> dict[str, Any]:
    """Provide a curated dictionary of safe builtins and math libraries."""
    safe_builtins: dict[str, Any] = {
        "abs": abs,
        "all": all,
        "any": any,
        "bin": bin,
        "bool": bool,
        "chr": chr,
        "dict": dict,
        "divmod": divmod,
        "enumerate": enumerate,
        "filter": filter,
        "float": float,
        "format": format,
        "frozenset": frozenset,
        "hex": hex,
        "int": int,
        "isinstance": isinstance,
        "issubclass": issubclass,
        "iter": iter,
        "len": len,
        "list": list,
        "map": map,
        "max": max,
        "min": min,
        "next": next,
        "oct": oct,
        "ord": ord,
        "pow": pow,
        "print": print,
        "range": range,
        "repr": repr,
        "reversed": reversed,
        "round": round,
        "set": set,
        "slice": slice,
        "sorted": sorted,
        "str": str,
        "sum": sum,
        "tuple": tuple,
        "type": type,
        "zip": zip,
    }

    return {
        "__builtins__": safe_builtins,
        "math": math,
        "statistics": statistics,
    }


def execute_sandboxed_sync(code: str) -> dict[str, Any]:
    """Execute Python code in memory with redirected stdout and safe environment."""
    parsed = ast.parse(code)
    checker = ASTSafetyChecker()
    checker.visit(parsed)

    if checker.violations:
        return {
            "success": False,
            "error": "Security Sandbox Violation: " + "; ".join(checker.violations),
            "output": "",
        }

    stdout_buffer = io.StringIO()
    safe_globals = build_safe_globals()
    safe_locals: dict[str, Any] = {}

    old_stdout = sys.stdout
    sys.stdout = stdout_buffer
    try:
        compiled = compile(parsed, filename="<sandbox>", mode="exec")
        exec(compiled, safe_globals, safe_locals)  # noqa: S102
        output = stdout_buffer.getvalue()
        
        # Check if last statement is an expression or result variable
        last_val = safe_locals.get("result", safe_locals.get("ans", None))
        return {
            "success": True,
            "stdout": output.strip(),
            "result_variable": last_val,
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"{type(exc).__name__}: {str(exc)}",
            "stdout": stdout_buffer.getvalue().strip(),
        }
    finally:
        sys.stdout = old_stdout


class PythonCodeRunnerTool(BaseTool):
    """Executes verified Python computations in an isolated sandbox."""

    name = "python_code_runner"
    description = (
        "Execute Python computational scripts inside an AST-isolated sandbox. "
        "Allows math, statistics, data manipulation, loops, and print(). "
        "Network, OS access, and subprocesses are strictly prohibited."
    )
    scope = ToolPermissionScope.SANDBOX_EXECUTE
    is_sandboxed = True
    timeout_seconds = 8.0

    parameters_schema = {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "Python source code to execute. Store output in 'result' variable or use print()."
            }
        },
        "required": ["code"]
    }

    async def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        code = str(arguments.get("code", "")).strip()
        if not code:
            return {"error": "No code provided to execute."}

        try:
            # Run in worker thread with timeout
            result = await asyncio.wait_for(
                asyncio.to_thread(execute_sandboxed_sync, code),
                timeout=self.timeout_seconds
            )
            return result
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"Execution timed out after {self.timeout_seconds} seconds limit.",
            }

"""Symbolic and arithmetic math calculator tool."""

from __future__ import annotations
import ast
import math
import operator
from typing import Any
from backend.app.tools.base import BaseTool, ToolPermissionScope


ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

ALLOWED_MATH_FUNCS = {
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "ceil": math.ceil,
    "floor": math.floor,
    "factorial": math.factorial,
    "comb": math.comb,
    "gcd": math.gcd,
    "pi": math.pi,
    "e": math.e,
}


def safe_eval_math_expr(node: ast.AST) -> Any:
    """Recursively evaluate an AST node containing mathematical expressions."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError(f"Literal {node.value!r} is not a valid number.")

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in ALLOWED_OPERATORS:
            raise ValueError(f"Operator {op_type.__name__} is not allowed.")
        left = safe_eval_math_expr(node.left)
        right = safe_eval_math_expr(node.right)
        return ALLOWED_OPERATORS[op_type](left, right)

    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in ALLOWED_OPERATORS:
            raise ValueError(f"Unary operator {op_type.__name__} is not allowed.")
        operand = safe_eval_math_expr(node.operand)
        return ALLOWED_OPERATORS[op_type](operand)

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only standard math function names are supported.")
        func_name = node.func.id
        if func_name not in ALLOWED_MATH_FUNCS:
            raise ValueError(f"Math function '{func_name}' is not supported.")
        fn = ALLOWED_MATH_FUNCS[func_name]
        args = [safe_eval_math_expr(arg) for arg in node.args]
        return fn(*args)

    if isinstance(node, ast.Name):
        if node.id in ALLOWED_MATH_FUNCS:
            return ALLOWED_MATH_FUNCS[node.id]
        raise ValueError(f"Unknown math identifier '{node.id}'.")

    raise ValueError(f"Unsupported syntax expression: {type(node).__name__}")


class CalculatorTool(BaseTool):
    """High-precision arithmetic and scientific calculator."""

    name = "math_calculator"
    description = (
        "Evaluate mathematical, arithmetic, and statistical formulas safely. "
        "Supports +, -, *, /, //, %, **, sqrt, log, log10, exp, sin, cos, factorial, pi, e."
    )
    scope = ToolPermissionScope.READ_ONLY
    is_sandboxed = True

    parameters_schema = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Math expression to evaluate, e.g. '(1500000 * (1 + 0.08)**5) - 1500000' or 'sqrt(144) + log(10)'"
            }
        },
        "required": ["expression"]
    }

    async def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        expr = str(arguments.get("expression", "")).strip()
        if not expr:
            return {"error": "Expression is empty."}

        try:
            parsed = ast.parse(expr, mode="eval")
            result = safe_eval_math_expr(parsed.body)
            # Format nicely
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return {
                "expression": expr,
                "result": result,
                "formatted": f"{result:,}" if isinstance(result, (int, float)) and not math.isnan(result) else str(result)
            }
        except Exception as err:
            return {
                "expression": expr,
                "error": f"Math calculation failed: {type(err).__name__}: {str(err)}"
            }

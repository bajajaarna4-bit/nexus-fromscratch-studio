#!/usr/bin/env python3
"""Isolated code execution runner harness for SelfLearner sandbox."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict


def _build_isolation_preamble(
    network_enabled: bool = False,
    memory_limit_mb: int = 256,
    cpu_seconds: int = 10,
) -> str:
    """Build a Python preamble enforcing resource limits and network isolation inside the child process."""
    lines = [
        "# --- SANDBOX ISOLATION PREAMBLE ---",
        "try:",
        "    import resource as _res",
        f"    _mem_bytes = {int(memory_limit_mb)} * 1024 * 1024",
        "    _res.setrlimit(_res.RLIMIT_AS, (_mem_bytes, _mem_bytes))",
        f"    _res.setrlimit(_res.RLIMIT_CPU, ({int(cpu_seconds)}, {int(cpu_seconds)}))",
        "except Exception:",
        "    pass",
    ]
    if not network_enabled:
        lines.extend([
            "import socket as _socket",
            "def _blocked_network(*args, **kwargs):",
            "    raise PermissionError('Sandbox network access is disabled.')",
            "_socket.socket = _blocked_network",
            "_socket.create_connection = _blocked_network",
            "_socket.getaddrinfo = _blocked_network",
        ])
    lines.append("# --- USER CODE ---")
    return "\n".join(lines) + "\n"


def execute_code(
    code: str,
    timeout_seconds: int = 30,
    memory_limit_mb: int = 256,
    cpu_seconds: int = 10,
    network_enabled: bool = False,
    max_output_bytes: int = 65536,
) -> Dict[str, Any]:
    """Execute code string inside a temporary file with subprocess isolation, no network, and resource limits."""
    start_time = time.perf_counter()

    preamble = _build_isolation_preamble(
        network_enabled=network_enabled,
        memory_limit_mb=memory_limit_mb,
        cpu_seconds=cpu_seconds,
    )
    wrapped_code = preamble + code

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, dir="/sandbox/workspace" if os.path.exists("/sandbox/workspace") else None, encoding="utf-8") as tmp:
        tmp.write(wrapped_code)
        tmp_path = tmp.name

    # Strip sensitive host environment variables from child process
    safe_env = {
        k: v for k, v in os.environ.items()
        if not any(secret in k.upper() for secret in ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL"))
    }
    safe_env["SANDBOX_NETWORK_ENABLED"] = "false" if not network_enabled else "true"

    try:
        process = subprocess.run(
            [sys.executable, tmp_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_seconds,
            env=safe_env,
        )
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "success": process.returncode == 0,
            "exit_code": process.returncode,
            "stdout": process.stdout[:max_output_bytes],
            "stderr": process.stderr[:max_output_bytes],
            "duration_ms": duration_ms,
            "timed_out": False,
            "network_enabled": network_enabled,
            "memory_limit_mb": memory_limit_mb,
        }
    except subprocess.TimeoutExpired as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "success": False,
            "exit_code": -1,
            "stdout": exc.stdout if isinstance(exc.stdout, str) else "",
            "stderr": f"Execution timed out after {timeout_seconds} seconds",
            "duration_ms": duration_ms,
            "timed_out": True,
        }
    except Exception as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "success": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": f"Sandbox runner error: {str(exc)}",
            "duration_ms": duration_ms,
            "timed_out": False,
        }
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def main() -> None:
    parser = argparse.ArgumentParser(description="SelfLearner Sandbox Runner")
    parser.add_argument("--code", type=str, help="Python code string to execute")
    parser.add_argument("--file", type=str, help="Path to Python script to execute")
    parser.add_argument("--timeout", type=int, default=30, help="Execution timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Output result as structured JSON")

    args = parser.parse_args()

    code_to_run = ""
    if args.code:
        code_to_run = args.code
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            code_to_run = f.read()
    elif not sys.stdin.isatty():
        input_data = sys.stdin.read()
        try:
            parsed = json.loads(input_data)
            code_to_run = parsed.get("code", "")
            if "timeout" in parsed:
                args.timeout = int(parsed["timeout"])
        except json.JSONDecodeError:
            code_to_run = input_data
    else:
        parser.print_help()
        sys.exit(1)

    result = execute_code(code_to_run, timeout_seconds=args.timeout)

    if args.json or not sys.stdin.isatty():
        print(json.dumps(result, indent=2))
    else:
        if result["stdout"]:
            print(result["stdout"], end="")
        if result["stderr"]:
            print(result["stderr"], file=sys.stderr, end="")
        sys.exit(result["exit_code"] if result["exit_code"] != -1 else 1)


if __name__ == "__main__":
    main()

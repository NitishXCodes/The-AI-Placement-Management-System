
import json
import shutil
import subprocess
import time
import uuid


# Runs LeetCode-style Python solutions inside an isolated Docker container.
# Test case format:
# {"args": [[2, 7, 11, 15], 9], "expected": [0, 1]}


RUNNER_SCRIPT = r'''
import contextlib
import io
import json
import sys
import time
import traceback
from typing import List, Optional, Dict, Set, Tuple
from collections import deque, Counter, defaultdict

payload = json.load(sys.stdin)

source = payload["code"]
method_name = payload["method_name"]
test_cases = payload["test_cases"]

namespace = {
    "__builtins__": __builtins__,
    "List": List,
    "Optional": Optional,
    "Dict": Dict,
    "Set": Set,
    "Tuple": Tuple,
    "deque": deque,
    "Counter": Counter,
    "defaultdict": defaultdict,
}

results = []
passed = 0
start = time.time()

try:
    exec(compile(source, "<student_submission>", "exec"), namespace)

    if "Solution" not in namespace:
        raise ValueError("Your code must define a Solution class.")

    solution = namespace["Solution"]()

    if not hasattr(solution, method_name):
        raise ValueError("Expected method not found: " + method_name)

    for index, case in enumerate(test_cases):
        output_buffer = io.StringIO()

        try:
            with contextlib.redirect_stdout(output_buffer):
                actual = getattr(solution, method_name)(*case["args"])

            expected = case["expected"]

            actual_json = json.dumps(actual, sort_keys=True, default=str)
            expected_json = json.dumps(expected, sort_keys=True, default=str)

            is_passed = actual_json == expected_json

            if is_passed:
                passed += 1

            results.append({
                "test_case": index + 1,
                "status": "Passed" if is_passed else "Failed",
                "expected": expected,
                "actual": actual,
                "error": None
            })

        except Exception as exc:
            results.append({
                "test_case": index + 1,
                "status": "Runtime Error",
                "expected": case.get("expected"),
                "actual": None,
                "error": str(exc)
            })

    response = {
        "success": True,
        "passed": passed,
        "total": len(test_cases),
        "results": results,
        "execution_time": round(time.time() - start, 4)
    }

except Exception as exc:
    response = {
        "success": False,
        "passed": passed,
        "total": len(test_cases),
        "results": results,
        "error": str(exc),
        "traceback": traceback.format_exc()
    }

print(json.dumps(response, default=str))
'''


def run_python_solution(
    code,
    method_name,
    test_cases,
    timeout_seconds=5,
    memory_limit="128m",
    cpu_limit="0.5"
):
    """
    Execute a Python LeetCode-style Solution class in Docker.

    Returns a dictionary containing test results or an error.
    """

    if not shutil.which("docker"):
        return {
            "success": False,
            "error": "Docker CLI not found. Start Docker Desktop and check PATH."
        }

    if not isinstance(code, str) or not code.strip():
        return {"success": False, "error": "Please submit your Python code."}

    if not isinstance(method_name, str) or not method_name.strip():
        return {"success": False, "error": "Invalid method name."}

    if not isinstance(test_cases, list) or not test_cases:
        return {"success": False, "error": "No test cases provided."}

    if len(test_cases) > 50:
        return {"success": False, "error": "Maximum 50 test cases allowed."}

    for case in test_cases:
        if (
            not isinstance(case, dict)
            or not isinstance(case.get("args"), list)
            or "expected" not in case
        ):
            return {
                "success": False,
                "error": "Invalid test case format."
            }

    payload = {
        "code": code,
        "method_name": method_name,
        "test_cases": test_cases
    }

    container_name = "leetcode-runner-" + uuid.uuid4().hex[:12]

    command = [
        "docker", "run",
        "--name", container_name,
        "--interactive",
        "--network", "none",
        "--memory", memory_limit,
        "--cpus", cpu_limit,
        "--pids-limit", "64",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "65534:65534",
        "--env", "PYTHONDONTWRITEBYTECODE=1",
        "--workdir", "/tmp",
        "python:3.11-slim",
        "python", "-I", "-c", RUNNER_SCRIPT
    ]

    start_time = time.time()

    try:
        process = subprocess.run(
            command,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=timeout_seconds + 20
        )

        if process.returncode != 0:
            return {
                "success": False,
                "error": "Docker execution failed.",
                "details": process.stderr[-2000:]
            }

        output = process.stdout.strip()

        if not output:
            return {
                "success": False,
                "error": "The execution container returned no output."
            }

        try:
            result = json.loads(output)
        except json.JSONDecodeError:
            return {
                "success": False,
                "error": "Could not parse execution result.",
                "details": output[-2000:]
            }

        result["total_wall_time"] = round(time.time() - start_time, 4)
        return result

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": f"Execution timed out (limit: {timeout_seconds} seconds)."
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc)
        }

    finally:
        # Remove the container even if execution fails or times out.
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
            text=True,
            timeout=10
        )

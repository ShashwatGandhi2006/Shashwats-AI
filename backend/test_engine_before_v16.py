
import math

from code_engine import extract_code_blocks
from execution_engine import execute_python


def get_test_cases(task):

    task = task.lower().strip()

    if task == "factorial":

        return [
            {
                "input": f"{n}\n",
                "expected": str(math.factorial(n))
            }
            for n in [0, 1, 5, 10, 20]
        ]

    if task == "prime":

        return [
            {"input": "1\n", "expected": "false"},
            {"input": "2\n", "expected": "true"},
            {"input": "17\n", "expected": "true"},
            {"input": "25\n", "expected": "false"},
            {"input": "97\n", "expected": "true"}
        ]

    if task == "fibonacci":

        def fibonacci(n):

            a, b = 0, 1

            for _ in range(n):
                a, b = b, a + b

            return a

        return [
            {
                "input": f"{n}\n",
                "expected": str(fibonacci(n))
            }
            for n in [0, 1, 2, 7, 10]
        ]

    if task == "palindrome":

        return [
            {
                "input": value + "\n",
                "expected": str(
                    value == value[::-1]
                ).lower()
            }
            for value in [
                "madam",
                "hello",
                "racecar",
                "a",
                "ab"
            ]
        ]

    return []


def normalize_output(output):

    return " ".join(
        output.strip().split()
    ).lower()


def run_tests(code, test_cases):

    results = []

    for case in test_cases[:5]:

        execution = execute_python(
            code,
            case["input"]
        )

        actual = execution.get("stdout", "")
        status = execution["status"]

        if status == "success":

            if normalize_output(actual) == normalize_output(
                case["expected"]
            ):
                status = "passed"

            else:
                status = "failed"

        results.append({
            "input": case["input"].strip(),
            "expected": case["expected"],
            "actual": actual.strip()[:500],
            "status": status,
            "error": execution.get("stderr", "")[:500]
        })

        if status in (
            "unavailable",
            "sandbox_error",
            "busy",
            "rejected"
        ):
            break

    return results


def verify_runtime(answer, task):

    blocks = extract_code_blocks(answer)

    python_blocks = [
        block
        for block in blocks
        if block["language"] == "python"
    ]

    if len(python_blocks) != 1:
        return []

    test_cases = get_test_cases(task)

    if not test_cases:
        return []

    return run_tests(
        python_blocks[0]["code"],
        test_cases
    )


def has_runtime_errors(results):

    return any(
        item["status"] in (
            "failed",
            "runtime_error",
            "timeout",
            "output_limit"
        )
        for item in results
    )


def build_runtime_correction_prompt(results):

    lines = []

    for item in results:

        if item["status"] in (
            "failed",
            "runtime_error",
            "timeout",
            "output_limit"
        ):

            lines.append(
                f"Input: {item['input']}\n"
                f"Expected: {item['expected']}\n"
                f"Actual: {item['actual']}\n"
                f"Status: {item['status']}\n"
                f"Error: {item['error']}\n"
            )

    return "\n".join(lines)[:3000]


def safe_cell(value):

    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "&#124;")
        .replace("`", "&#96;")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def format_runtime_report(results):

    if not results:

        return (
            "\n\n**Runtime verification skipped:** "
            "No supported complete program found."
        )

    passed = sum(
        item["status"] == "passed"
        for item in results
    )

    lines = [
        "\n\n---",
        "\n### Runtime verification report\n",
        f"**Passed: {passed}/5 planned tests**\n",
        f"Attempted: {len(results)}\n",
        "| Input | Expected | Actual | Status |",
        "|---|---|---|---|"
    ]

    for item in results:

        row = " | ".join(
            safe_cell(item[key])
            for key in (
                "input",
                "expected",
                "actual"
            )
        )

        lines.append(
            "| " + row + " | "
            + safe_cell(item["status"].upper())
            + " |"
        )

    for item in results:

        if item["error"]:

            lines.append(
                "\n> " + safe_cell(item["error"])
            )

    if passed == 5:

        lines.append(
            "\n**All predefined tests passed.**"
        )

    else:

        lines.append(
            "\n**Runtime verification did not fully pass.**"
        )

    lines.append(
        "\n*Passing predefined tests does not prove "
        "correctness for all possible inputs.*"
    )

    return "\n".join(lines) + "\n"

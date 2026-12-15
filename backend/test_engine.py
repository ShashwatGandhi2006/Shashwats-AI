
import math

from language_engine import (
    normalize_language,
    extract_programs
)

from execution_engine import execute_code

MAX_TEST_CASES = 5
MAX_EXPECTED_OUTPUT = 4096

INFRASTRUCTURE_ERRORS = {
    "unavailable",
    "sandbox_error",
    "busy",
    "rejected",
    "output_limit"
}


def make_cases(values, function):

    return [
        {
            "input": str(value) + "\n",
            "expected": str(
                function(value)
            ).lower()
        }
        for value in values
    ]


def fibonacci(n):

    a, b = 0, 1

    for _ in range(n):
        a, b = b, a + b

    return a


def is_prime(n):

    if n < 2:
        return False

    for i in range(2, math.isqrt(n) + 1):

        if n % i == 0:
            return False

    return True


def get_test_cases(task):

    task = task.lower().strip()

    if task == "factorial":

        return make_cases(
            [0, 1, 5, 10, 20],
            math.factorial
        )

    if task == "prime":

        return make_cases(
            [1, 2, 17, 25, 97],
            is_prime
        )

    if task == "fibonacci":

        return make_cases(
            [0, 1, 2, 7, 10],
            fibonacci
        )

    if task == "palindrome":

        return make_cases(
            ["madam", "hello", "racecar", "a", "ab"],
            lambda value: value == value[::-1]
        )

    if task == "even_odd":

        return make_cases(
            [0, 1, 2, -3, -8],
            lambda n: "even" if n % 2 == 0 else "odd"
        )

    if task == "reverse_string":

        return make_cases(
            ["hello", "abc", "a", "12345", "nexus ai"],
            lambda value: value[::-1]
        )

    if task == "sum_digits":

        return make_cases(
            [0, 5, 123, 999, 10001],
            lambda n: sum(
                int(digit)
                for digit in str(n)
            )
        )

    if task == "gcd":

        pairs = [
            (12, 18),
            (7, 13),
            (0, 5),
            (100, 25),
            (48, 180)
        ]

        return [
            {
                "input": f"{a} {b}\n",
                "expected": str(math.gcd(a, b))
            }
            for a, b in pairs
        ]

    if task == "lcm":

        pairs = [
            (4, 6),
            (7, 13),
            (0, 5),
            (10, 10),
            (12, 18)
        ]

        return [
            {
                "input": f"{a} {b}\n",
                "expected": str(math.lcm(a, b))
            }
            for a, b in pairs
        ]

    if task == "armstrong":

        return make_cases(
            [0, 153, 370, 9474, 123],
            lambda n: n == sum(
                int(digit) ** len(str(n))
                for digit in str(n)
            )
        )

    if task == "leap_year":

        return make_cases(
            [2000, 1900, 2024, 2023, 2100],
            lambda year: (
                year % 400 == 0
                or (
                    year % 4 == 0
                    and year % 100 != 0
                )
            )
        )

    if task == "sorting":

        arrays = [
            [5, 2, 8, 1, 3],
            [1],
            [3, 3, 3],
            [-2, 5, 0, -1],
            [9, 8, 7, 6, 5]
        ]

        return [
            {
                "input": (
                    str(len(array))
                    + "\n"
                    + " ".join(map(str, array))
                    + "\n"
                ),
                "expected": " ".join(
                    map(str, sorted(array))
                )
            }
            for array in arrays
        ]

    return []


def get_supported_tasks():

    return [
        "factorial",
        "prime",
        "fibonacci",
        "palindrome",
        "even_odd",
        "reverse_string",
        "sum_digits",
        "gcd",
        "lcm",
        "armstrong",
        "leap_year",
        "sorting"
    ]


def get_task_specification(task):

    specifications = {
        "factorial":
            "Read one nonnegative integer. Print its factorial.",

        "prime":
            "Read one integer. Print true if prime, otherwise false.",

        "fibonacci":
            "Read n. Print the nth Fibonacci number, F(0)=0, F(1)=1.",

        "palindrome":
            "Read one line. Print true if it is an exact palindrome, otherwise false.",

        "even_odd":
            "Read one integer. Print even or odd.",

        "reverse_string":
            "Read one full line. Print its reversed characters.",

        "sum_digits":
            "Read one nonnegative integer. Print the sum of its digits.",

        "gcd":
            "Read two nonnegative integers. Print their GCD.",

        "lcm":
            "Read two nonnegative integers. Print their LCM.",

        "armstrong":
            "Read one nonnegative integer. Print true if Armstrong, otherwise false.",

        "leap_year":
            "Read one year. Print true if it is a Gregorian leap year, otherwise false.",

        "sorting":
            "Read n, then n integers. Print them in ascending order separated by spaces."
    }

    specification = specifications.get(
        task.lower().strip(),
        ""
    )

    if specification:

        specification += (
            " Read from standard input. "
            "Print only the required result. "
            "Do not print input prompts."
        )

    return specification


def normalize_output(output):

    return (
        str(output)
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .rstrip("\n")
    )


def compare_output(
    actual,
    expected,
    comparison="whitespace"
):

    actual = normalize_output(actual)
    expected = normalize_output(expected)

    if comparison == "exact":

        return actual == expected

    if comparison == "whitespace":

        return (
            actual.split()
            == expected.split()
        )

    if comparison == "case_insensitive":

        return (
            actual.casefold().split()
            == expected.casefold().split()
        )

    if comparison == "numeric":

        try:

            actual_number = float(actual.strip())
            expected_number = float(expected.strip())

            if not (
                math.isfinite(actual_number)
                and math.isfinite(expected_number)
            ):
                return False

            return math.isclose(
                actual_number,
                expected_number,
                rel_tol=1e-6,
                abs_tol=1e-9
            )

        except ValueError:
            return False

    raise ValueError("Unsupported comparison mode.")


def validate_test_cases(test_cases):

    if not isinstance(test_cases, list):
        raise ValueError("Test cases must be a list.")

    if not 1 <= len(test_cases) <= MAX_TEST_CASES:

        raise ValueError(
            "Provide between one and five test cases."
        )

    validated = []

    for case in test_cases:

        if not isinstance(case, dict):
            raise ValueError("Invalid test case.")

        user_input = case.get("input", "")
        expected = case.get("expected")

        if not isinstance(user_input, str):
            raise ValueError("Input must be a string.")

        if not isinstance(expected, str):
            raise ValueError("Expected output must be a string.")

        if len(user_input.encode("utf-8")) > 4096:
            raise ValueError("Test input is too large.")

        if len(expected.encode("utf-8")) > MAX_EXPECTED_OUTPUT:
            raise ValueError("Expected output is too large.")

        validated.append({
            "input": user_input,
            "expected": expected
        })

    return validated


def run_tests(
    code,
    test_cases,
    language="python",
    comparison="whitespace"
):

    language = normalize_language(language)

    if language not in {
        "python",
        "c",
        "cpp",
        "java",
        "javascript"
    }:

        raise ValueError(
            "Unsupported language for program tests."
        )

    if comparison not in {
        "exact",
        "whitespace",
        "case_insensitive",
        "numeric"
    }:

        raise ValueError(
            "Unsupported comparison mode."
        )

    cases = validate_test_cases(test_cases)

    results = []

    for index, case in enumerate(cases, start=1):

        execution = execute_code(
            language,
            code,
            case["input"]
        )

        status = execution["status"]

        actual = execution.get(
            "stdout",
            ""
        )

        if status == "success":

            matched = compare_output(
                actual,
                case["expected"],
                comparison
            )

            status = (
                "passed" if matched else "failed"
            )

        results.append({
            "test_number": index,
            "language": language,
            "input": case["input"],
            "expected": case["expected"],
            "actual": actual[:4096],
            "status": status,
            "error": execution.get(
                "stderr",
                ""
            )[:2000],
            "execution_time_ms": execution.get(
                "execution_time_ms"
            )
        })

        if status in INFRASTRUCTURE_ERRORS or status in {
            "compile_error",
            "compile_timeout"
        }:

            for remaining in range(
                index,
                len(cases)
            ):

                results.append({
                    "test_number": remaining + 1,
                    "language": language,
                    "input": cases[remaining]["input"],
                    "expected": cases[remaining]["expected"],
                    "actual": "",
                    "status": "not_run",
                    "error": "Testing stopped after an earlier error.",
                    "execution_time_ms": None
                })

            break

    return results


def run_custom_tests(
    language,
    code,
    test_cases,
    comparison="whitespace"
):

    return run_tests(
        code,
        test_cases,
        language,
        comparison
    )


def verify_runtime(answer, task, language=None):

    programs = extract_programs(answer)

    if language:

        language = normalize_language(language)

        programs = [
            program
            for program in programs
            if program["language"] == language
        ]

    programs = [
        program
        for program in programs
        if program["language"] != "sql"
    ]

    if len(programs) != 1:
        return []

    cases = get_test_cases(task)

    if not cases:
        return []

    program = programs[0]

    comparison = "whitespace"

    if task.lower().strip() in {
        "prime",
        "palindrome",
        "armstrong",
        "leap_year",
        "even_odd"
    }:

        comparison = "case_insensitive"

    if task.lower().strip() == "reverse_string":

        comparison = "exact"

    return run_tests(
        program["code"],
        cases,
        program["language"],
        comparison
    )


def summarize_tests(results):

    passed = sum(
        item["status"] == "passed"
        for item in results
    )

    failed = sum(
        item["status"] in {
            "failed",
            "runtime_error",
            "compile_error",
            "timeout",
            "compile_timeout"
        }
        for item in results
    )

    not_run = sum(
        item["status"] == "not_run"
        for item in results
    )

    infrastructure_errors = sum(
        item["status"] in INFRASTRUCTURE_ERRORS
        for item in results
    )

    total = len(results)

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "not_run": not_run,
        "infrastructure_errors": infrastructure_errors,
        "success_rate": round(
            passed / total * 100,
            2
        ) if total else 0,
        "all_passed": (
            total > 0 and passed == total
        )
    }


def has_runtime_errors(results):

    return any(
        item["status"] in {
            "failed",
            "runtime_error",
            "compile_error",
            "timeout",
            "compile_timeout"
        }
        for item in results
    )


def build_runtime_correction_prompt(results):

    failures = []

    for item in results:

        if item["status"] not in {
            "failed",
            "runtime_error",
            "compile_error",
            "timeout",
            "compile_timeout"
        }:

            continue

        failures.append(
            f"Input: {item['input']}\n"
            f"Expected: {item['expected']}\n"
            f"Actual: {item['actual']}\n"
            f"Status: {item['status']}\n"
            f"Error: {item.get('error', '')}"
        )

    return "\n\n".join(failures)[:4000]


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

    summary = summarize_tests(results)

    lines = [
        "\n\n---",
        "\n### Runtime Verification Report\n",
        f"**Passed: {summary['passed']}/{summary['total']} tests**",
        "",
        f"**Success rate: {summary['success_rate']}%**",
        "",
        "| Test | Input | Expected | Actual | Status |",
        "|---|---|---|---|---|"
    ]

    for index, item in enumerate(
        results,
        start=1
    ):

        lines.append(
            "| "
            + str(item.get("test_number", index))
            + " | "
            + safe_cell(item["input"][:300])
            + " | "
            + safe_cell(item["expected"][:300])
            + " | "
            + safe_cell(item["actual"][:300])
            + " | "
            + safe_cell(item["status"].upper())
            + " |"
        )

    for item in results:

        if item.get("error"):

            lines.append(
                "\n> Test "
                + str(item.get("test_number", "?"))
                + ": "
                + safe_cell(item["error"][:500])
            )

    if summary["all_passed"]:

        lines.append(
            "\n**All supplied test cases passed.**"
        )

    elif summary["infrastructure_errors"]:

        lines.append(
            "\n**Verification incomplete:** "
            "An execution environment error occurred."
        )

    else:

        lines.append(
            "\n**Verification did not pass all tests.**"
        )

    lines.append(
        "\n*Passing these tests does not prove "
        "correctness for every possible input.*"
    )

    return "\n".join(lines) + "\n"

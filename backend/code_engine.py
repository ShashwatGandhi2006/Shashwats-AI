
import ast
import os
import re
import shutil
import subprocess
import tempfile

from pathlib import Path


MAX_CODE_SIZE = 20000
MAX_CODE_BLOCKS = 4
CHECK_TIMEOUT = 10

LANGUAGE_ALIASES = {
    "python": "python",
    "py": "python",
    "c": "c",
    "cpp": "cpp",
    "c++": "cpp",
    "cxx": "cpp",
    "javascript": "javascript",
    "js": "javascript",
    "java": "java",
    "typescript": "typescript",
    "ts": "typescript",
    "sql": "sql",
    "html": "html",
    "css": "css"
}


def extract_code_blocks(answer):

    pattern = r"```([a-zA-Z0-9_+#-]*)[ \t]*\r?\n(.*?)```"

    matches = re.findall(
        pattern,
        answer,
        re.DOTALL
    )

    blocks = []

    for language, code in matches:

        language = language.lower().strip()

        if not language:
            continue

        language = LANGUAGE_ALIASES.get(
            language,
            language
        )

        code = code.strip()

        if code:
            blocks.append({
                "language": language,
                "code": code
            })

    return blocks[:MAX_CODE_BLOCKS]


def result(language, status, message):

    return {
        "language": language,
        "status": status,
        "message": message
    }


def check_python(code):

    try:

        tree = ast.parse(code)

        compile(
            tree,
            "<generated_code>",
            "exec"
        )

        return result(
            "python",
            "passed",
            "Python syntax and compilation checks passed. "
            "The program was not executed."
        )

    except SyntaxError as error:

        return result(
            "python",
            "failed",
            f"Line {error.lineno}: {error.msg}"
        )

    except Exception as error:

        return result(
            "python",
            "skipped",
            str(error)
        )


def check_external(code, language):

    configurations = {
        "c": {
            "compiler": "gcc",
            "extension": ".c",
            "arguments": [
                "-std=c17",
                "-Wall",
                "-Wextra",
                "-fsyntax-only"
            ]
        },
        "cpp": {
            "compiler": "g++",
            "extension": ".cpp",
            "arguments": [
                "-std=c++17",
                "-Wall",
                "-Wextra",
                "-fsyntax-only"
            ]
        },
        "javascript": {
            "compiler": "node",
            "extension": ".mjs",
            "arguments": ["--check"]
        }
    }

    config = configurations.get(language)

    if not config:

        return result(
            language,
            "skipped",
            "Automatic verification is not supported "
            "for this language yet."
        )

    compiler = shutil.which(
        config["compiler"]
    )

    if not compiler:

        return result(
            language,
            "skipped",
            f"{config['compiler']} is not installed "
            "or is not available in PATH."
        )

    if language in ("c", "cpp"):

        enabled = os.environ.get(
            "NEXUS_ENABLE_COMPILER_CHECKS"
        ) == "1"

        if not enabled:

            return result(
                language,
                "skipped",
                "Native compiler checks are disabled."
            )

        # Reduce accidental access to local headers.
        # This is not a security sandbox.

        for line in code.splitlines():

            if re.match(
                r"\s*#\s*include",
                line
            ):

                if not re.fullmatch(
                    r"\s*#\s*include\s*"
                    r"<[a-zA-Z0-9_./]+>\s*",
                    line
                ) or ".." in line:

                    return result(
                        language,
                        "skipped",
                        "Non-standard include directive "
                        "requires manual review."
                    )

    try:

        with tempfile.TemporaryDirectory(
            prefix="nexus_check_"
        ) as folder:

            source_file = (
                Path(folder)
                / ("program" + config["extension"])
            )

            source_file.write_text(
                code,
                encoding="utf-8"
            )

            command = [
                compiler,
                *config["arguments"],
                str(source_file)
            ]

            environment = os.environ.copy()

            for key in (
                "NODE_OPTIONS",
                "NODE_PATH",
                "CPATH",
                "C_INCLUDE_PATH",
                "CPLUS_INCLUDE_PATH",
                "GCC_EXEC_PREFIX",
                "COMPILER_PATH"
            ):

                environment.pop(key, None)

            process = subprocess.run(
                command,
                cwd=folder,
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=CHECK_TIMEOUT,
                shell=False
            )

            diagnostics = (
                process.stderr
                or process.stdout
                or ""
            ).strip()[:2000]

            diagnostics = diagnostics.replace(
                str(source_file),
                source_file.name
            )

            if process.returncode == 0:

                message = (
                    "Static compiler check passed. "
                    "The program was not executed."
                )

                if diagnostics:

                    message += (
                        "\nCompiler diagnostics:\n"
                        + diagnostics
                    )

                return result(
                    language,
                    "passed",
                    message
                )

            return result(
                language,
                "failed",
                diagnostics or "Compiler check failed."
            )

    except subprocess.TimeoutExpired:

        return result(
            language,
            "skipped",
            "Compiler check exceeded the time limit."
        )

    except Exception as error:

        return result(
            language,
            "skipped",
            str(error)
        )


def verify_code(language, code):

    if len(code) > MAX_CODE_SIZE:

        return result(
            language,
            "skipped",
            "Code exceeds the verification size limit."
        )

    if language == "python":

        return check_python(code)

    return check_external(
        code,
        language
    )


def verify_answer(answer):

    blocks = extract_code_blocks(answer)

    results = []

    for index, block in enumerate(blocks, 1):

        verification = verify_code(
            block["language"],
            block["code"]
        )

        verification["block"] = index

        results.append(verification)

    return results


def has_errors(results):

    return any(
        item["status"] == "failed"
        for item in results
    )


def build_correction_prompt(results):

    errors = []

    for item in results:

        if item["status"] == "failed":

            errors.append(
                f"Code block {item['block']} "
                f"({item['language']}):\n"
                f"{item['message']}"
            )

    return "\n\n".join(errors)[:3000]


def format_verification(results):

    if not results:
        return ""

    lines = [
        "\n\n---",
        "\n### Code verification report\n"
    ]

    for item in results:

        language = item["language"].upper()
        status = item["status"]

        if status == "passed":
            label = "PASSED"

        elif status == "failed":
            label = "FAILED"

        else:
            label = "NOT CHECKED"

        lines.append(
            f"**Block {item['block']} "
            f"({language}): {label}**\n"
        )

        message = item["message"]

        for line in message.splitlines():

            lines.append(
                "> " + line.replace("`", "'")
            )

        lines.append("")

    lines.append(
        "*Static verification does not guarantee "
        "correct logic, runtime behavior or security.*"
    )

    return "\n".join(lines) + "\n"

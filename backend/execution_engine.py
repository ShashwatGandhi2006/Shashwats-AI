
import json
import shutil
import subprocess
import threading
import time
import uuid

from language_engine import (
    normalize_language,
    get_language_config
)

MAX_CODE = 20000
MAX_INPUT = 4096
MAX_RESPONSE = 262144

execution_lock = threading.Lock()


def failure(status, message, language=None):

    return {
        "status": status,
        "language": language,
        "stdout": "",
        "stderr": message,
        "return_code": None,
        "execution_time_ms": 0
    }


def execute_code(language, code, user_input=""):

    language = normalize_language(language)

    if language == "sql":

        from sql_engine import execute_sql

        return execute_sql(code)

    config = get_language_config(language)

    if config is None:

        return failure(
            "rejected",
            "Unsupported programming language.",
            language
        )

    if not isinstance(code, str):

        return failure(
            "rejected",
            "Source code must be a string.",
            language
        )

    if not isinstance(user_input, str):

        return failure(
            "rejected",
            "Input must be a string.",
            language
        )

    if not code.strip():

        return failure(
            "rejected",
            "Source code is empty.",
            language
        )

    if len(code.encode("utf-8")) > MAX_CODE:

        return failure(
            "rejected",
            "Source code exceeds 20 KB.",
            language
        )

    if len(user_input.encode("utf-8")) > MAX_INPUT:

        return failure(
            "rejected",
            "Standard input exceeds 4 KB.",
            language
        )

    docker = shutil.which("docker")

    if not docker:

        return failure(
            "unavailable",
            "Docker is not installed or available.",
            language
        )

    if not execution_lock.acquire(blocking=False):

        return failure(
            "busy",
            "Another sandbox execution is active.",
            language
        )

    name = "nexus-" + uuid.uuid4().hex

    command = [
        docker,
        "run",
        "--rm",
        "--interactive",
        "--name", name,
        "--pull", "never",
        "--network", "none",
        "--memory", config["memory"],
        "--memory-swap", config["memory"],
        "--cpus", "1.0",
        "--pids-limit", str(config["pids"]),
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt",
        "no-new-privileges=true",
        "--user", "65534:65534",
        "--tmpfs",
        "/tmp:" + config["tmpfs"],
        "--log-driver", "none",
        config["image"]
    ]

    payload = json.dumps({
        "language": language,
        "code": code,
        "input": user_input
    }).encode("utf-8")

    process = None
    reader = None
    writer = None

    output_buffer = bytearray()

    overflow = threading.Event()
    io_errors = []

    started = time.perf_counter()

    try:

        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            shell=False
        )

        def read_output():

            try:

                while True:

                    chunk = process.stdout.read(4096)

                    if not chunk:
                        break

                    if (
                        len(output_buffer) + len(chunk)
                        > MAX_RESPONSE
                    ):

                        overflow.set()
                        process.kill()
                        break

                    output_buffer.extend(chunk)

            except Exception as error:

                io_errors.append(str(error))

        def write_input():

            try:

                process.stdin.write(payload)
                process.stdin.flush()

            except Exception as error:

                io_errors.append(str(error))

            finally:

                try:
                    process.stdin.close()
                except Exception:
                    pass

        reader = threading.Thread(
            target=read_output,
            daemon=True
        )

        writer = threading.Thread(
            target=write_input,
            daemon=True
        )

        reader.start()
        writer.start()

        process.wait(
            timeout=config["timeout"]
        )

        reader.join(timeout=3)
        writer.join(timeout=3)

        if overflow.is_set():

            return failure(
                "output_limit",
                "Sandbox response exceeded its limit.",
                language
            )

        if reader.is_alive() or writer.is_alive():

            return failure(
                "sandbox_error",
                "Sandbox communication did not finish.",
                language
            )

        output = output_buffer.decode(
            "utf-8",
            errors="replace"
        ).strip()

        if process.returncode != 0:

            return failure(
                "sandbox_error",
                output[:2000],
                language
            )

        if io_errors:

            return failure(
                "sandbox_error",
                io_errors[0][:2000],
                language
            )

        result = json.loads(output)

        if not isinstance(result, dict):

            return failure(
                "sandbox_error",
                "Invalid sandbox response.",
                language
            )

        valid_statuses = {
            "success",
            "runtime_error",
            "compile_error",
            "compile_timeout",
            "timeout",
            "sandbox_error"
        }

        if result.get("status") not in valid_statuses:

            return failure(
                "sandbox_error",
                "Invalid execution status.",
                language
            )

        for field in ("stdout", "stderr"):

            if not isinstance(
                result.get(field), str
            ):

                return failure(
                    "sandbox_error",
                    "Invalid sandbox output.",
                    language
                )

        result["stdout"] = result["stdout"][:16384]
        result["stderr"] = result["stderr"][:16384]

        result["language"] = language

        result.setdefault(
            "execution_time_ms",
            None
        )

        result["total_time_ms"] = round(
            (time.perf_counter() - started) * 1000,
            2
        )

        return result

    except subprocess.TimeoutExpired:

        return failure(
            "timeout",
            "Container exceeded its total time limit.",
            language
        )

    except Exception as error:

        return failure(
            "sandbox_error",
            str(error)[:2000],
            language
        )

    finally:

        try:

            if process is not None:

                if process.poll() is None:
                    process.kill()

                process.wait(timeout=3)

        except Exception:
            pass

        try:

            subprocess.run(
                [docker, "rm", "-f", name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                shell=False
            )

        except Exception:
            pass

        if reader is not None:
            reader.join(timeout=1)

        if writer is not None:
            writer.join(timeout=1)

        execution_lock.release()


def execute_python(code, user_input=""):

    return execute_code(
        "python",
        code,
        user_input
    )


def execute_c(code, user_input=""):

    return execute_code(
        "c",
        code,
        user_input
    )


def execute_cpp(code, user_input=""):

    return execute_code(
        "cpp",
        code,
        user_input
    )


def execute_java(code, user_input=""):

    return execute_code(
        "java",
        code,
        user_input
    )


def execute_javascript(code, user_input=""):

    return execute_code(
        "javascript",
        code,
        user_input
    )


def get_execution_status():

    docker = shutil.which("docker")

    if not docker:

        return {
            "docker": "unavailable",
            "languages": []
        }

    try:

        process = subprocess.run(
            [
                docker,
                "info",
                "--format",
                "{{.ServerVersion}}"
            ],
            capture_output=True,
            text=True,
            timeout=10,
            shell=False
        )

        if process.returncode != 0:

            return {
                "docker": "offline",
                "languages": []
            }

        available = []

        for language in [
            "python",
            "c",
            "cpp",
            "java",
            "javascript"
        ]:

            config = get_language_config(language)

            check = subprocess.run(
                [
                    docker,
                    "image",
                    "inspect",
                    config["image"]
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                shell=False
            )

            if check.returncode == 0:
                available.append(language)

        if "python" in available:
            available.append("sql")

        return {
            "docker": "online",
            "languages": available,
            "busy": execution_lock.locked()
        }

    except Exception as error:

        return {
            "docker": "offline",
            "languages": [],
            "error": str(error)
        }

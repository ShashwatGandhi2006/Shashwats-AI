
import json
import os
import resource
import subprocess
import sys
import tempfile
import time

MAX_CODE = 20000
MAX_INPUT = 4096
MAX_OUTPUT = 16384

COMPILE_TIMEOUT = 15
EXECUTION_TIMEOUT = 5


def result(status, stdout="", stderr="",
           return_code=None, execution_time=0):

    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "return_code": return_code,
        "execution_time_ms": round(execution_time, 2)
    }


def run_process(command, folder, timeout, user_input=""):

    start = time.perf_counter()

    with tempfile.TemporaryFile() as output:
        with tempfile.TemporaryFile() as errors:

            try:

                process = subprocess.run(
                    command,
                    input=user_input.encode("utf-8"),
                    stdout=output,
                    stderr=errors,
                    cwd=folder,
                    timeout=timeout,
                    shell=False
                )

                status = (
                    "success"
                    if process.returncode == 0
                    else "runtime_error"
                )

                return_code = process.returncode

            except subprocess.TimeoutExpired:

                status = "timeout"
                return_code = None

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            output.seek(0)
            errors.seek(0)

            stdout = output.read(
                MAX_OUTPUT
            ).decode("utf-8", errors="replace")

            stderr = errors.read(
                MAX_OUTPUT
            ).decode("utf-8", errors="replace")

            return result(
                status,
                stdout,
                stderr,
                return_code,
                elapsed
            )


def main():

    try:

        payload = json.loads(
            sys.stdin.buffer.read(200000)
        )

        language = payload.get("language", "cpp")
        code = payload["code"]
        user_input = payload.get("input", "")

        if language not in ("c", "cpp"):
            raise ValueError("Unsupported language")

        if not isinstance(code, str):
            raise ValueError("Invalid source code")

        if not isinstance(user_input, str):
            raise ValueError("Invalid input")

        if len(code.encode("utf-8")) > MAX_CODE:
            raise ValueError("Source code too large")

        if len(user_input.encode("utf-8")) > MAX_INPUT:
            raise ValueError("Input too large")

        with tempfile.TemporaryDirectory(
            dir="/tmp"
        ) as folder:

            extension = "c" if language == "c" else "cpp"

            source = os.path.join(
                folder,
                f"main.{extension}"
            )

            executable = os.path.join(
                folder,
                "program"
            )

            with open(
                source,
                "w",
                encoding="utf-8"
            ) as file:

                file.write(code)

            resource.setrlimit(
                resource.RLIMIT_CORE,
                (0, 0)
            )

            resource.setrlimit(
                resource.RLIMIT_FSIZE,
                (8388608, 8388608)
            )

            if language == "c":

                command = [
                    "gcc",
                    "-std=c17",
                    "-O0",
                    "-Wall",
                    "-Wextra",
                    source,
                    "-o",
                    executable,
                    "-lm"
                ]

            else:

                command = [
                    "g++",
                    "-std=c++17",
                    "-O0",
                    "-Wall",
                    "-Wextra",
                    source,
                    "-o",
                    executable
                ]

            compilation = run_process(
                command,
                folder,
                COMPILE_TIMEOUT
            )

            if compilation["status"] != "success":

                compilation["status"] = (
                    "compile_timeout"
                    if compilation["status"] == "timeout"
                    else "compile_error"
                )

                print(json.dumps(compilation))
                return

            resource.setrlimit(
                resource.RLIMIT_FSIZE,
                (MAX_OUTPUT, MAX_OUTPUT)
            )

            execution = run_process(
                [executable],
                folder,
                EXECUTION_TIMEOUT,
                user_input
            )

            execution["compile_time_ms"] = (
                compilation["execution_time_ms"]
            )

            execution["compiler_warnings"] = (
                compilation["stderr"]
            )

            print(json.dumps(execution))

    except Exception as error:

        print(json.dumps(
            result(
                "sandbox_error",
                stderr=str(error)
            )
        ))


if __name__ == "__main__":
    main()

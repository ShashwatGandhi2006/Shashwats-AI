
import json
import os
import resource
import subprocess
import sys
import tempfile

MAX_CODE = 20000
MAX_INPUT = 4096
MAX_OUTPUT = 16384


def main():
    try:
        payload = json.loads(
            sys.stdin.buffer.read(200000)
        )

        code = payload["code"]
        user_input = payload.get("input", "")

        if not isinstance(code, str):
            raise ValueError("Invalid code")

        if not isinstance(user_input, str):
            raise ValueError("Invalid input")

        if len(code.encode("utf-8")) > MAX_CODE:
            raise ValueError("Code too large")

        if len(user_input.encode("utf-8")) > MAX_INPUT:
            raise ValueError("Input too large")

        with tempfile.TemporaryDirectory(
            dir="/tmp"
        ) as folder:

            source = os.path.join(
                folder, "program.py"
            )

            with open(
                source, "w", encoding="utf-8"
            ) as file:
                file.write(code)

            resource.setrlimit(
                resource.RLIMIT_FSIZE,
                (MAX_OUTPUT, MAX_OUTPUT)
            )

            resource.setrlimit(
                resource.RLIMIT_CORE,
                (0, 0)
            )

            with tempfile.TemporaryFile() as output:
                with tempfile.TemporaryFile() as errors:

                    try:
                        process = subprocess.run(
                            [sys.executable, "-I", source],
                            input=user_input.encode("utf-8"),
                            stdout=output,
                            stderr=errors,
                            cwd=folder,
                            timeout=5,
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

                    output.seek(0)
                    errors.seek(0)

                    stdout = output.read(
                        MAX_OUTPUT
                    ).decode(errors="replace")

                    stderr = errors.read(
                        MAX_OUTPUT
                    ).decode(errors="replace")

                    print(json.dumps({
                        "status": status,
                        "stdout": stdout,
                        "stderr": stderr,
                        "return_code": return_code
                    }))

    except Exception as error:
        print(json.dumps({
            "status": "sandbox_error",
            "stdout": "",
            "stderr": str(error),
            "return_code": None
        }))


if __name__ == "__main__":
    main()

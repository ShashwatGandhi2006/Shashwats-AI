
import re

LANGUAGE_ALIASES = {
    "py": "python",
    "python": "python",
    "python3": "python",
    "c": "c",
    "cpp": "cpp",
    "c++": "cpp",
    "cxx": "cpp",
    "java": "java",
    "js": "javascript",
    "javascript": "javascript",
    "node": "javascript",
    "nodejs": "javascript",
    "sql": "sql",
    "sqlite": "sql"
}

LANGUAGE_CONFIG = {
    "python": {
        "name": "Python",
        "extension": ".py",
        "image": "nexus-python-sandbox:1.0",
        "memory": "256m",
        "pids": 32,
        "tmpfs": "rw,noexec,nosuid,nodev,size=16m,mode=1777",
        "timeout": 20
    },
    "c": {
        "name": "C",
        "extension": ".c",
        "image": "nexus-cpp-sandbox:1.0",
        "memory": "384m",
        "pids": 64,
        "tmpfs": "rw,exec,nosuid,nodev,size=64m,mode=1777",
        "timeout": 35
    },
    "cpp": {
        "name": "C++",
        "extension": ".cpp",
        "image": "nexus-cpp-sandbox:1.0",
        "memory": "384m",
        "pids": 64,
        "tmpfs": "rw,exec,nosuid,nodev,size=64m,mode=1777",
        "timeout": 35
    },
    "java": {
        "name": "Java",
        "extension": ".java",
        "image": "nexus-java-sandbox:1.0",
        "memory": "512m",
        "pids": 64,
        "tmpfs": "rw,noexec,nosuid,nodev,size=64m,mode=1777",
        "timeout": 40
    },
    "javascript": {
        "name": "JavaScript",
        "extension": ".js",
        "image": "nexus-javascript-sandbox:1.0",
        "memory": "256m",
        "pids": 64,
        "tmpfs": "rw,noexec,nosuid,nodev,size=32m,mode=1777",
        "timeout": 25
    }
}


def normalize_language(language):

    if not isinstance(language, str):
        return None

    return LANGUAGE_ALIASES.get(
        language.lower().strip()
    )


def get_language_config(language):

    language = normalize_language(language)

    return LANGUAGE_CONFIG.get(language)


def get_supported_languages():

    return [
        "python",
        "c",
        "cpp",
        "java",
        "javascript",
        "sql"
    ]


def is_supported(language):

    return (
        normalize_language(language)
        in get_supported_languages()
    )


def detect_language(code):

    if not isinstance(code, str):
        return None

    code = code.strip()

    fenced = re.match(
        r"^```([a-zA-Z0-9_+#-]+)",
        code
    )

    if fenced:

        language = normalize_language(
            fenced.group(1)
        )

        if language:
            return language

    if re.search(
        r"\bpublic\s+class\b|"
        r"\bpublic\s+static\s+void\s+main\b|"
        r"System\.out\.println",
        code
    ):
        return "java"

    if re.search(
        r"#include\s*[<\"]"
        r"(iostream|vector|string|algorithm|bits/)|"
        r"\bstd::|\bcout\b|\bcin\b",
        code
    ):
        return "cpp"

    if re.search(
        r"#include\s*[<\"]"
        r"(stdio\.h|stdlib\.h|math\.h|string\.h)|"
        r"\bprintf\s*\(|\bscanf\s*\(",
        code
    ):
        return "c"

    if re.search(
        r"\bconsole\.log\s*\(|"
        r"\brequire\s*\(|"
        r"\bfunction\s+\w+\s*\(|"
        r"\b(?:let|const|var)\s+\w+\s*=",
        code
    ):
        return "javascript"

    if re.match(
        r"^\s*(SELECT|CREATE\s+TABLE|"
        r"INSERT\s+INTO|UPDATE|DELETE\s+FROM|"
        r"DROP\s+TABLE|WITH)\b",
        code,
        re.IGNORECASE
    ):
        return "sql"

    if re.search(
        r"\bdef\s+\w+\s*\(|"
        r"\bprint\s*\(|"
        r"\bimport\s+\w+|"
        r"\bfrom\s+\w+\s+import\b|"
        r"\bfor\s+\w+\s+in\b",
        code
    ):
        return "python"

    return None


def extract_programs(answer):

    pattern = (
        r"```([a-zA-Z0-9_+#-]*)"
        r"[ \t]*\r?\n(.*?)```"
    )

    matches = re.findall(
        pattern,
        answer,
        re.DOTALL
    )

    programs = []

    for label, code in matches[:4]:

        language = normalize_language(label)

        if not label:
            language = detect_language(code)

        if language:

            programs.append({
                "language": language,
                "code": code.strip()
            })

    return programs

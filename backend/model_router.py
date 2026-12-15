
import re

MODELS = {
    "fast": "qwen2.5-coder:3b",
    "advanced": "qwen2.5-coder:7b-instruct",
    "general": "qwen3.5:4b"
}

CODING_KEYWORDS = [
    "code", "coding", "program", "programming",
    "python", "java", "javascript", "typescript",
    "c++", "c#", "c language", "c program",
    "html", "css", "sql", "algorithm",
    "debug", "compiler", "syntax", "leetcode",
    "function", "recursion", "linked list",
    "binary search", "sorting", "data structure",
    "react", "fastapi", "php", "rust", "golang",
    "kotlin", "swift", "query", "api",
    "segmentation fault", "source code",
    "implementation", "backend", "frontend"
]

ADVANCED_KEYWORDS = [
    "advanced", "complex", "optimize",
    "optimization", "dynamic programming",
    "system design", "multithreading",
    "concurrency", "memory leak",
    "time limit exceeded", "deadlock",
    "race condition", "refactor",
    "architecture", "performance bottleneck",
    "distributed system", "backtracking",
    "graph algorithm", "segment tree"
]

FOLLOWUP_PREFIXES = (
    "explain this", "explain it",
    "why", "continue", "simplify",
    "make it", "without", "give example",
    "what about", "modify it",
    "fix it", "convert it", "shorter",
    "line by line"
)


def contains_keyword(text, keywords):

    return any(
        re.search(
            r"(?<!\w)" + re.escape(word) + r"(?!\w)",
            text,
            re.IGNORECASE
        )
        for word in keywords
    )


def select_model(
    question,
    mode="auto",
    previous_model=None
):

    if mode in MODELS:
        return MODELS[mode]

    question = question.lower().strip()

    coding = contains_keyword(
        question, CODING_KEYWORDS
    )

    advanced = contains_keyword(
        question, ADVANCED_KEYWORDS
    )

    if coding and advanced:
        return MODELS["advanced"]

    if coding:
        return MODELS["fast"]

    if (
        previous_model in MODELS.values()
        and len(question.split()) <= 15
        and question.startswith(FOLLOWUP_PREFIXES)
    ):

        if advanced and previous_model in (
            MODELS["fast"],
            MODELS["advanced"]
        ):
            return MODELS["advanced"]

        return previous_model

    return MODELS["general"]

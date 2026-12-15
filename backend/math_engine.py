import ast
import re
import sympy as sp

x = sp.Symbol("x")


def safe_expression(text):

    text = text.strip()
    text = text.replace("²", "^2")
    text = text.replace("³", "^3")
    text = text.replace("−", "-")
    text = text.replace("×", "*")
    text = text.replace("÷", "/")
    text = text.replace("^", "**")

    text = re.sub(
        r"(?<=\d)(?=x|\()",
        "*",
        text
    )

    if len(text) > 120:
        raise ValueError("Expression too long")

    tree = ast.parse(text, mode="eval")

    if sum(1 for _ in ast.walk(tree)) > 50:
        raise ValueError("Expression too complex")

    def convert(node):

        if isinstance(node, ast.Expression):
            return convert(node.body)

        if isinstance(node, ast.Constant):

            if type(node.value) not in (int, float):
                raise ValueError("Invalid number")

            if abs(node.value) > 1000000:
                raise ValueError("Number too large")

            return sp.Rational(str(node.value))

        if isinstance(node, ast.Name):

            if node.id == "x":
                return x

            raise ValueError("Unknown variable")

        if isinstance(node, ast.UnaryOp):

            value = convert(node.operand)

            if isinstance(node.op, ast.USub):
                return -value

            if isinstance(node.op, ast.UAdd):
                return value

        if isinstance(node, ast.BinOp):

            left = convert(node.left)
            right = convert(node.right)

            if isinstance(node.op, ast.Add):
                return left + right

            if isinstance(node.op, ast.Sub):
                return left - right

            if isinstance(node.op, ast.Mult):
                return left * right

            if isinstance(node.op, ast.Div):

                if right == 0:
                    raise ValueError("Division by zero")

                return left / right

            if isinstance(node.op, ast.Pow):

                if not isinstance(
                    node.right, ast.Constant
                ):
                    raise ValueError("Invalid exponent")

                if not right.is_Integer:
                    raise ValueError("Invalid exponent")

                if abs(right) > 10:
                    raise ValueError("Exponent too large")

                if left.has(x):
                    if not left.is_polynomial(x):
                        raise ValueError("Invalid polynomial")

                    if sp.degree(left, x) * right > 10:
                        raise ValueError("Degree too large")

                return left ** right

        raise ValueError("Unsupported expression")

    result = convert(tree)

    if result.has(sp.zoo, sp.oo, sp.nan):
        raise ValueError("Undefined result")

    return result


def verify_math(question):

    text = question.lower().strip()
    text = text.rstrip("?")

    try:

        if text.startswith("calculate:"):

            expression = safe_expression(
                text.split(":", 1)[1]
            )

            if expression.has(x):
                return None

            return (
                "Arithmetic result: "
                + str(expression)
            )

        if text.startswith("solve:"):

            equation = text.split(":", 1)[1]

            left, right = equation.split("=")

            expression = (
                safe_expression(left)
                - safe_expression(right)
            )

            if not expression.is_polynomial(x):
                return None

            degree = sp.degree(expression, x)

            if degree not in (1, 2):
                return None

            solutions = sp.solveset(
                expression,
                x,
                domain=sp.S.Reals
            )

            return (
                "Real solutions: "
                + str(solutions)
            )

        if text.startswith("differentiate:"):

            expression = safe_expression(
                text.split(":", 1)[1]
            )

            if not expression.is_polynomial(x):
                return None

            result = sp.diff(expression, x)

            return "Derivative: " + str(result)

        if text.startswith("integrate:"):

            expression = safe_expression(
                text.split(":", 1)[1]
            )

            if not expression.is_polynomial(x):
                return None

            result = sp.integrate(expression, x)

            return (
                "Indefinite integral: "
                + str(result)
                + " + C"
            )

    except Exception:
        return None

    return None

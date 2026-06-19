"""
tools.py — Custom tools for the playground agent.

KEY IDEA (read this first):
A "tool" in ADK is just a normal Python function. ADK reads the function's
**type hints** and **docstring** to tell the LLM:
  - what the tool does          -> the summary line of the docstring
  - what arguments it takes      -> the `Args:` section + type hints
  - what it returns              -> the `Returns:` section

So the docstring is NOT decoration — it is the tool's API contract that the
model reads to decide when and how to call it. Write it carefully.

CONVENTION: tools should return a dict with a "status" key. This lets the model
distinguish success from failure and react accordingly.
"""

from __future__ import annotations

import ast
import operator
from datetime import datetime
from zoneinfo import ZoneInfo


# ---------------------------------------------------------------------------
# Tool 1: a safe calculator
# ---------------------------------------------------------------------------
# We deliberately do NOT use eval(). We parse the expression into an AST and
# only allow arithmetic. This is a good habit: never hand raw eval() to an LLM.

_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("Unsupported expression")


def calculate(expression: str) -> dict:
    """Evaluate a basic arithmetic expression and return the numeric result.

    Use this whenever the user asks for a calculation. Supports + - * / % and
    ** (power), parentheses, and negative numbers. Does NOT support variables
    or functions.

    Args:
        expression: An arithmetic expression, e.g. "12 * (3 + 4) / 2".

    Returns:
        A dict with "status" ("success" or "error"). On success it includes
        "result" (the number). On error it includes "error_message".
    """
    try:
        tree = ast.parse(expression, mode="eval")
        return {"status": "success", "expression": expression, "result": _eval_node(tree.body)}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "error_message": f"Could not evaluate: {exc}"}


# ---------------------------------------------------------------------------
# Tool 2: a mock weather lookup
# ---------------------------------------------------------------------------
# Mocked so the playground runs with ZERO external API keys. Swap the body for
# a real API call (e.g. open-meteo) once you are comfortable.

_FAKE_WEATHER = {
    "london": ("cloudy", 14),
    "tokyo": ("clear", 22),
    "bhopal": ("sunny", 33),
    "new york": ("rainy", 18),
    "sydney": ("windy", 20),
}


def get_weather(city: str) -> dict:
    """Get the current (mock) weather for a city.

    Args:
        city: The city name, e.g. "Tokyo". Case-insensitive.

    Returns:
        A dict with "status". On success: "city", "condition", "temperature_c".
        On error: "error_message" (city not in the demo dataset).
    """
    key = city.strip().lower()
    if key not in _FAKE_WEATHER:
        known = ", ".join(sorted(_FAKE_WEATHER))
        return {"status": "error", "error_message": f"No data for '{city}'. Try: {known}."}
    condition, temp = _FAKE_WEATHER[key]
    return {"status": "success", "city": city, "condition": condition, "temperature_c": temp}


# ---------------------------------------------------------------------------
# Tool 3: current time in a timezone
# ---------------------------------------------------------------------------


def get_current_time(timezone: str = "UTC") -> dict:
    """Return the current date and time for an IANA timezone.

    Args:
        timezone: An IANA timezone string, e.g. "Asia/Kolkata", "Europe/London".
            Defaults to "UTC".

    Returns:
        A dict with "status". On success: "timezone" and "datetime" (ISO 8601).
        On error: "error_message".
    """
    try:
        now = datetime.now(ZoneInfo(timezone))
        return {"status": "success", "timezone": timezone, "datetime": now.isoformat(timespec="seconds")}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "error_message": f"Unknown timezone '{timezone}': {exc}"}


# ---------------------------------------------------------------------------
# Tool 4: tiny text utility (good for testing multi-tool reasoning)
# ---------------------------------------------------------------------------


def count_words(text: str) -> dict:
    """Count the words and characters in a piece of text.

    Args:
        text: Any string.

    Returns:
        A dict with "status": "success", "word_count", and "char_count".
    """
    words = text.split()
    return {"status": "success", "word_count": len(words), "char_count": len(text)}


# A list you can import elsewhere. Order doesn't matter to the model.
ALL_TOOLS = [calculate, get_weather, get_current_time, count_words]

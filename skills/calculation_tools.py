from __future__ import annotations

import ast
import math
import operator
import re
from typing import Any

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_ALLOWED_NAMES = {"pi": math.pi, "e": math.e, "tau": math.tau}
_ALLOWED_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        return _ALLOWED_BINOPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Name) and node.id in _ALLOWED_NAMES:
        return _ALLOWED_NAMES[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _ALLOWED_FUNCS:
        args = [_eval_node(arg) for arg in node.args]
        return _ALLOWED_FUNCS[node.func.id](*args)
    raise ValueError("Unsupported expression")


def safe_calculate(expression: str) -> str:
    expression = str(expression or "").strip()
    expression = re.sub(r"^(calculate|calc|what is|what's)\s+", "", expression, flags=re.I).strip(" ?")
    if not expression:
        return "Calculation expression is missing."
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_node(tree)
        return f"{expression} = {result}"
    except Exception as exc:
        return f"I could not calculate that safely: {exc}"


def convert_temperature(value: float, from_unit: str, to_unit: str) -> str:
    v = float(value)
    f = from_unit.lower()[0]
    t = to_unit.lower()[0]
    c = v if f == "c" else (v - 32) * 5 / 9 if f == "f" else v - 273.15
    result = c if t == "c" else c * 9 / 5 + 32 if t == "f" else c + 273.15
    return f"{v:g} {from_unit} = {result:.2f} {to_unit}"


def convert_length(value: float, from_unit: str, to_unit: str) -> str:
    factors = {
        "mm": 0.001, "millimeter": 0.001, "millimeters": 0.001,
        "cm": 0.01, "centimeter": 0.01, "centimeters": 0.01,
        "m": 1.0, "meter": 1.0, "meters": 1.0,
        "km": 1000.0, "kilometer": 1000.0, "kilometers": 1000.0,
        "in": 0.0254, "inch": 0.0254, "inches": 0.0254,
        "ft": 0.3048, "foot": 0.3048, "feet": 0.3048,
        "yd": 0.9144, "yard": 0.9144, "yards": 0.9144,
        "mi": 1609.344, "mile": 1609.344, "miles": 1609.344,
    }
    fu, tu = from_unit.lower(), to_unit.lower()
    if fu not in factors or tu not in factors:
        return "Unsupported length unit. Try cm, m, km, inches, feet, or miles."
    result = float(value) * factors[fu] / factors[tu]
    return f"{float(value):g} {from_unit} = {result:.4g} {to_unit}"


def convert_mass(value: float, from_unit: str, to_unit: str) -> str:
    factors = {
        "mg": 0.001, "g": 1.0, "gram": 1.0, "grams": 1.0,
        "kg": 1000.0, "kilogram": 1000.0, "kilograms": 1000.0,
        "oz": 28.349523125, "ounce": 28.349523125, "ounces": 28.349523125,
        "lb": 453.59237, "lbs": 453.59237, "pound": 453.59237, "pounds": 453.59237,
    }
    fu, tu = from_unit.lower(), to_unit.lower()
    if fu not in factors or tu not in factors:
        return "Unsupported mass unit. Try g, kg, oz, or lb."
    result = float(value) * factors[fu] / factors[tu]
    return f"{float(value):g} {from_unit} = {result:.4g} {to_unit}"


def convert_speed(value: float, from_unit: str, to_unit: str) -> str:
    factors = {"m/s": 1.0, "ms": 1.0, "km/h": 0.2777777778, "kmh": 0.2777777778, "mph": 0.44704, "knot": 0.514444, "knots": 0.514444}
    fu, tu = from_unit.lower(), to_unit.lower()
    if fu not in factors or tu not in factors:
        return "Unsupported speed unit. Try m/s, km/h, mph, or knots."
    result = float(value) * factors[fu] / factors[tu]
    return f"{float(value):g} {from_unit} = {result:.4g} {to_unit}"


def calculate_bmi(weight_kg: float, height_cm: float) -> str:
    h = float(height_cm) / 100.0
    if h <= 0:
        return "Height must be positive."
    bmi = float(weight_kg) / (h * h)
    category = "underweight" if bmi < 18.5 else "normal" if bmi < 25 else "overweight" if bmi < 30 else "obese"
    return f"BMI = {bmi:.1f} ({category})"


def calculation_parse_and_run(command: str) -> str | None:
    text = str(command or "").strip()
    lower = text.lower()
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*(celsius|fahrenheit|kelvin|c|f|k)\s+(?:to|in)\s+(celsius|fahrenheit|kelvin|c|f|k)", lower)
    if m:
        return convert_temperature(float(m.group(1)), m.group(2), m.group(3))
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*([a-z/]+)\s+(?:to|in)\s+([a-z/]+)", lower)
    if m:
        value, fu, tu = float(m.group(1)), m.group(2), m.group(3)
        for fn in (convert_length, convert_mass, convert_speed):
            result = fn(value, fu, tu)
            if not result.startswith("Unsupported"):
                return result
    m = re.search(r"bmi.*?(\d+(?:\.\d+)?)\s*kg.*?(\d+(?:\.\d+)?)\s*cm", lower)
    if m:
        return calculate_bmi(float(m.group(1)), float(m.group(2)))
    if lower.startswith(("calculate ", "calc ", "what is ", "what's ")) or re.fullmatch(r"[0-9+\-*/(). %^sqrtlogsincotaepi\s]+", lower.replace("^", "**")):
        return safe_calculate(text.replace("^", "**"))
    return None

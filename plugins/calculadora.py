"""Calculadora segura: avalia expressões matemáticas sem eval()."""

import ast
import math
import operator

PLUGIN = {
    "name": "calculadora",
    "description": (
        "Calcula uma expressão matemática exata ('quanto é 17% de 340', "
        "'raiz de 2 vezes pi', '(3+4)^2'). Use em vez de fazer contas de cabeça. "
        "Aceita + - * / ^ %, parênteses, sqrt, sin, cos, tan, log, ln, pi, e. "
        "Para juros e parcelas use financeiro; para unidades use conversor_unidades."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "expressao": {"type": "STRING", "description": "A expressão, ex.: 0.17*340 ou sqrt(2)*pi"},
        },
        "required": ["expressao"],
    },
}

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
        ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCS = {"sqrt": math.sqrt, "raiz": math.sqrt, "sin": math.sin, "sen": math.sin,
          "cos": math.cos, "tan": math.tan, "log": math.log10, "ln": math.log,
          "abs": abs, "round": round, "arredondar": round, "fatorial": math.factorial,
          "factorial": math.factorial, "exp": math.exp, "floor": math.floor, "ceil": math.ceil}
_CONSTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("expoente grande demais")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    if isinstance(node, ast.Name) and node.id in _CONSTS:
        return _CONSTS[node.id]
    raise ValueError("expressão não suportada")


def calcular(expr: str) -> float:
    e = (expr or "").lower().replace("^", "**").replace("×", "*").replace("÷", "/")
    e = e.replace(",", ".").replace("π", "pi")
    import re
    e = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*de\s*", r"\1/100*", e)     # 17% de 340
    e = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", e)
    v = _eval(ast.parse(e, mode="eval"))
    # 0.17*340 is 57.800000000000004 in binary floating point; 12 significant
    # digits is more than any spoken answer needs and hides that noise.
    return float(f"{v:.12g}") if isinstance(v, float) else v


def run(parameters: dict, player=None, session_memory=None) -> str:
    expr = (parameters or {}).get("expressao", "")
    try:
        v = calcular(expr)
        txt = f"{v:.10g}".replace(".", ",") if isinstance(v, float) else str(v)
        return f"{expr} = {txt}"
    except ZeroDivisionError:
        return "Divisão por zero não tem resultado."
    except Exception as e:
        return f"Não consegui calcular '{expr}': {e}"

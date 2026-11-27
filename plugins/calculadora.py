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


# Spoken operators, longest first so "dividido por" wins over "por".
_WORDS = [("elevado ao quadrado", "**2"), ("ao quadrado", "**2"), ("ao cubo", "**3"),
          ("elevado a", "**"), ("elevado", "**"), ("dividido por", "/"), ("vezes", "*"),
          ("multiplicado por", "*"), ("mais", "+"), ("menos", "-"), ("raiz quadrada de", "sqrt"),
          ("raiz de", "sqrt"), ("x", "*")]


def _normalise(expr: str) -> str:
    import re
    e = (expr or "").lower().replace("^", "**").replace("×", "*").replace("÷", "/").replace("π", "pi")
    for word, op in _WORDS:
        e = re.sub(rf"(?<![a-z]){word}(?![a-z])", f" {op} ", e)
    e = re.sub(r"sqrt\s+(\d+(?:[.,]\d+)?)", r"sqrt(\1)", e)            # "raiz de 16"
    # Brazilian numbers: 1.000,50 → 1000.50 (a dot followed by exactly three
    # digits is a thousands separator), then the decimal comma becomes a dot.
    e = re.sub(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\d.])",
               lambda m: m.group(0).replace(".", "").replace(",", "."), e)
    e = re.sub(r"(\d),(\d)", r"\1.\2", e)
    # "200 + 10%" is how people say "200 plus ten percent of it" → 220, not
    # 200.1; and each further "- 10%" applies to the running total, so
    # "100 - 10% - 10%" is 81. Everything left of the sign is the base.
    pct = re.compile(r"([+-])\s*(\d+(?:\.\d+)?)\s*%(?!\s*de\b)")
    while True:
        m = pct.search(e)
        if not m or not e[:m.start()].strip():
            break
        e = f"({e[:m.start()].strip()})*(1{m.group(1)}{m.group(2)}/100)" + e[m.end():]
    e = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*de\s*", r"\1/100*", e)          # 17% de 340
    e = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", e)
    return e.strip()                    # a leading space is a syntax error to ast


def calcular(expr: str) -> float:
    v = _eval(ast.parse(_normalise(expr), mode="eval"))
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

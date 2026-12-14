"""Safe evaluation of CST-style parameter expressions (numbers, names, + - * / ^, parentheses)."""
import ast
import operator

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.BitXor: operator.pow}


def ev(expr, values):
    """Evaluate one expression string with the already-known parameter values."""
    src = str(expr).strip()
    if src == "":
        return 0.0
    tree = ast.parse(src, mode="eval")

    def walk(n):
        if isinstance(n, ast.Expression):
            return walk(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name):
            if n.id not in values:
                raise ValueError(f"unknown parameter '{n.id}' in '{src}'")
            return values[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](walk(n.left), walk(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = walk(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        raise ValueError(f"unsupported expression '{src}'")

    return walk(tree)


def evaluate_all(params):
    """params: {name: (expr, desc)} in definition order -> {name: float}."""
    values = {}
    for name, (expr, _desc) in params.items():
        values[name] = ev(expr, values)
    return values

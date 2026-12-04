"""Symbolic-equivalence fallback for analysis_a.py (pure Python stdlib).

analysis_a.py grades SOLVE answers with parsers_extended.grade_answer, which only
evaluates expressions without free variables. Answers such as "2n^2 - 2n" against
"2n(n-1)", or "m = 2n + 2" against "2n+2", were therefore graded wrong. This module
is used only when that grader returns False. It is written independently of the
grader in analysis_b.py (which compares ASTs): here both expressions are converted
to Python, then compared exactly (Fraction arithmetic) when they have no variables,
or at several random points when they do.

Added 30 Nov 2026 after the outside review of v2.4; see v2/reanalysis/c6_grading_check.py.
"""
from fractions import Fraction
import unicode_math
import math
import random
import re
from typing import Dict, List, Optional

FUNCS = {"sqrt", "abs", "comb", "exp", "log", "ln", "sin", "cos", "tan"}
GREEK = {
    "alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta", "theta", "lambda",
    "mu", "nu", "xi", "rho", "sigma", "tau", "phi", "varphi", "chi", "psi", "omega",
    "Gamma", "Delta", "Theta", "Lambda", "Sigma", "Phi", "Psi", "Omega",
}
CONSTS = {"pi", "e"}


def _strip(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^\\\(|\\\)$", "", s).strip()
    s = re.sub(r"^\\\[|\\\]$", "", s).strip()
    s = s.strip("$ ").rstrip(".")
    if "=" in s:  # keep the right-hand side of "x = ..."
        s = s.split("=")[-1]
    return s.strip()


def _braced(s: str, i: int):
    """Return (content, index after closing brace) for s[i] == '{'."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError("unbalanced braces")


def _latex_to_py(s: str) -> str:
    s = s.replace("\\left", "").replace("\\right", "").replace("\\cdot", "*").replace("\\times", "*")
    s = s.replace("\\,", "").replace("\\!", "").replace("\\;", "").replace(" ", "")
    s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")
    out = []
    i = 0
    while i < len(s):
        if s.startswith("\\frac", i) or s.startswith("\\binom", i):
            is_frac = s.startswith("\\frac", i)
            i += 5 if is_frac else 6
            a, i = _braced(s, i)
            b, i = _braced(s, i)
            a, b = _latex_to_py(a), _latex_to_py(b)
            out.append(f"(({a})/({b}))" if is_frac else f"comb({a},{b})")
        elif s.startswith("\\sqrt", i):
            i += 5
            a, i = _braced(s, i)
            out.append(f"sqrt({_latex_to_py(a)})")
        elif s[i] == "\\":
            m = re.match(r"\\([A-Za-z]+)", s[i:])
            name = m.group(1)
            out.append(f" {name} ")
            i += len(m.group(0))
        elif s[i] == "{":
            a, i = _braced(s, i)
            out.append(f"({_latex_to_py(a)})")
        elif s[i] == "^":
            out.append("**")
            i += 1
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def _tokens(py: str) -> List[str]:
    return re.findall(r"\*\*|\d+\.\d+|\d+|[A-Za-z]+|[()+\-*/,|]", py)


def _with_implicit_mul(toks: List[str]) -> str:
    # split letter runs into function names, greek names, constants or single-letter variables
    split: List[str] = []
    for t in toks:
        if t.isalpha() and t not in FUNCS and t not in GREEK and t not in CONSTS:
            split.extend(list(t))
        else:
            split.append(t)
    # absolute value bars -> abs( ... ), alternating open/close
    bars, fixed = 0, []
    for t in split:
        if t == "|":
            fixed.append("abs(" if bars % 2 == 0 else ")")
            bars += 1
        else:
            fixed.append(t)
    res: List[str] = []
    for t in fixed:
        if res:
            p = res[-1]
            p_end = p[-1].isalnum() or p == ")"
            t_start = t[0].isalnum() or t.startswith("abs(") or t == "("
            if p_end and t_start and not (p in FUNCS and t == "("):
                res.append("*")
        res.append(t)
    return "".join(res).replace("abs(*", "abs(").replace("ln(", "log(")


def to_python(expr: str) -> Optional[str]:
    try:
        return _with_implicit_mul(_tokens(_latex_to_py(_strip(expr))))
    except Exception:
        return None


def _variables(py: str) -> List[str]:
    names = set(re.findall(r"[A-Za-z]+", py))
    return sorted(n for n in names if n not in FUNCS and n not in CONSTS)


def _eval(py: str, env: Dict[str, object]):
    return eval(py, {"__builtins__": {}}, env)  # noqa: S307 (restricted namespace, no builtins)


def equivalent(a: str, b: str, trials: int = 6) -> bool:
    a, b = unicode_math.normalise(a), unicode_math.normalise(b)  # fix 4 Dec 2026 (v2.5 review 3.1)
    pa, pb = to_python(a), to_python(b)
    if not pa or not pb:
        return False
    va, vb = _variables(pa), _variables(pb)
    if set(va) != set(vb):
        return False
    fenv = {"sqrt": math.sqrt, "abs": abs, "comb": math.comb, "exp": math.exp, "log": math.log,
            "sin": math.sin, "cos": math.cos, "tan": math.tan, "pi": math.pi, "e": math.e}
    if not va:
        # exact comparison when possible (handles huge binomials), else float
        exact = {**fenv, "F": Fraction, "comb": lambda n, k: Fraction(math.comb(int(n), int(k)))}
        try:
            ea = _eval(re.sub(r"(?<![\w.])(\d+)(?![\w.])", r"F(\1)", pa), exact)
            eb = _eval(re.sub(r"(?<![\w.])(\d+)(?![\w.])", r"F(\1)", pb), exact)
            if isinstance(ea, (int, Fraction)) and isinstance(eb, (int, Fraction)):
                return ea == eb
            return math.isclose(float(ea), float(eb), rel_tol=1e-9, abs_tol=1e-12)
        except Exception:
            pass
    rng = random.Random(20261130)
    ok = 0
    for _ in range(trials):
        env = dict(fenv)
        for v in va:
            env[v] = rng.uniform(1.3, 2.9)
        try:
            x, y = float(_eval(pa, env)), float(_eval(pb, env))
        except Exception:
            return False
        if not math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12):
            return False
        ok += 1
    return ok == trials

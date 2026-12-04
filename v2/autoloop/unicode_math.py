"""Shared pre-normalisation of answer strings for both analysis graders (added 4 Dec 2026).

Dhruv Dubey's review of v2.5 (section 3.1) found 14 cross-family solving attempts graded
wrong although their answers equal the reference. Both graders missed the same forms:
Unicode math (sqrt sign, pi, Greek letters, middle dot, subscript digits, narrow spaces),
"beta = 1/alpha" style left-hand sides written in Unicode, log with a base (log_3 2),
function words without parentheses (ln 2026), and opaque function values such as d(2,q)
written in a different order. This module rewrites those forms into the LaTeX-like ASCII
both graders already read. It is the only grading code the two analysis programs share.
"""
import hashlib
import re

_GREEK = {
    "α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ε": r"\epsilon",
    "θ": r"\theta", "λ": r"\lambda", "μ": r"\mu", "ν": r"\nu", "ρ": r"\rho", "σ": r"\sigma",
    "τ": r"\tau", "φ": r"\phi", "ψ": r"\psi", "ω": r"\omega", "π": r"\pi",
    "Γ": r"\Gamma", "Δ": r"\Delta", "Θ": r"\Theta", "Λ": r"\Lambda", "Σ": r"\Sigma",
    "Φ": r"\Phi", "Ψ": r"\Psi", "Ω": r"\Omega",
}
_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUP = {"²": "^{2}", "³": "^{3}", "⁴": "^{4}"}
_FUNCS = ("ln", "log", "sin", "cos", "tan", "exp")


def _paren_end(s: str, i: int, op: str, cl: str) -> int:
    depth = 0
    for j in range(i, len(s)):
        if s[j] == op:
            depth += 1
        elif s[j] == cl:
            depth -= 1
            if depth == 0:
                return j
    return -1


def _sqrt_sign(s: str) -> str:
    while "√" in s:
        i = s.index("√")
        j = i + 1
        while j < len(s) and s[j] == " ":
            j += 1
        if j < len(s) and s[j] in "({":
            k = _paren_end(s, j, s[j], ")" if s[j] == "(" else "}")
            if k == -1:
                return s.replace("√", r"\sqrt", 1)
            s = s[:i] + r"\sqrt{" + s[j + 1:k] + "}" + s[k + 1:]
            continue
        m = re.match(r"\d+(?:\.\d+)?|\\[A-Za-z]+|[A-Za-z]", s[j:])
        if not m:
            return s.replace("√", r"\sqrt", 1)
        s = s[:i] + r"\sqrt{" + m.group(0) + "}" + s[j + m.end():]
    return s


def _log_base(s: str) -> str:
    # \log_{b} x, \log_b x, log_b(x)  ->  (\ln{x}/\ln{b})
    pat = re.compile(r"\\?log_(?:\{([^{}]+)\}|([0-9A-Za-z]))\s*(\{[^{}]*\}|\([^()]*\)|\d+(?:\.\d+)?|[A-Za-z])")
    def rep(m):
        base = m.group(1) or m.group(2)
        arg = m.group(3)
        if arg[0] in "({":
            arg = arg[1:-1]
        return r"(\ln{" + arg + r"}/\ln{" + base + "})"
    return pat.sub(rep, s)


def _bare_func_args(s: str) -> str:
    # "ln 2026" or "\ln 2026" -> "\ln{2026}"; only a plain number or one letter as argument
    return re.sub(r"\\?\b(" + "|".join(_FUNCS) + r")\s+(\d+(?:\.\d+)?|[A-Za-z])(?![A-Za-z0-9])",
                  lambda m: "\\" + m.group(1) + "{" + m.group(2) + "}", s)


def _opaque_calls(s: str) -> str:
    # an undefined one-letter function of several arguments, e.g. d(2,q): replace each call
    # by one fixed number derived from its text, so equal calls match in any order
    def rep(m):
        key = re.sub(r"\s+", "", m.group(0))
        h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)
        return "(" + str(1 + (h % 7919) / 7919.0)[:8] + ")"
    return re.sub(r"(?<![A-Za-z\\])([A-Za-z])\(\s*[^()]*,[^()]*\)", rep, s)


def normalise(s):
    if not isinstance(s, str):
        return s
    for ch in ("\u202f", "\u2009", "\u2008", "\u200a", "\u00a0", "\u2005"):
        s = s.replace(ch, " ")
    s = s.replace("\u2212", "-").replace("·", r"\cdot ").replace("×", r"\times ").replace("⋅", r"\cdot ")
    for k, v in _SUP.items():
        s = s.replace(k, v)
    s = re.sub(r"([₀₁₂₃₄₅₆₇₈₉]+)", lambda m: "_{" + m.group(1).translate(_SUB) + "}", s)
    for k, v in _GREEK.items():
        s = s.replace(k, v + " ")
    s = _sqrt_sign(s)
    s = _log_base(s)
    s = _bare_func_args(s)
    s = _opaque_calls(s)
    return s

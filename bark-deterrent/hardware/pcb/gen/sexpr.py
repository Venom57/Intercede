"""Minimal S-expression reader/writer for KiCad files.

Lists are Python lists, atoms are str, quoted strings are Q (a str subclass)
so they round-trip with their quotes.
"""

from __future__ import annotations


class Q(str):
    """A quoted string atom."""


def parse(text: str):
    tokens = _tokenize(text)
    pos = 0

    def read():
        nonlocal pos
        tok = tokens[pos]
        pos += 1
        if tok == "(":
            out = []
            while tokens[pos] != ")":
                out.append(read())
            pos += 1
            return out
        return tok

    result = read()
    return result


def _tokenize(text: str):
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            out.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == "\\":
                    nxt = text[j + 1]
                    buf.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"'}.get(nxt, "\\" + nxt))
                    j += 2
                else:
                    buf.append(text[j])
                    j += 1
            out.append(Q("".join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            out.append(text[i:j])
            i = j
    return out


def _atom(a) -> str:
    if isinstance(a, Q):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(a, float):
        s = f"{a:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(expr, indent: int = 0) -> str:
    if not isinstance(expr, list):
        return _atom(expr)
    if all(not isinstance(e, list) for e in expr):
        return "(" + " ".join(_atom(e) for e in expr) + ")"
    pad = "  " * (indent + 1)
    head = []
    rest = []
    for e in expr:
        if not rest and not isinstance(e, list):
            head.append(_atom(e))
        else:
            rest.append(e)
    lines = ["(" + " ".join(head)]
    for e in rest:
        lines.append(pad + dump(e, indent + 1))
    return "\n".join(lines) + "\n" + "  " * indent + ")"


def find(expr, key):
    """First child list whose head is key."""
    for e in expr:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None


def find_all(expr, key):
    return [e for e in expr if isinstance(e, list) and e and e[0] == key]

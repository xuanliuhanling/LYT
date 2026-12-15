# LYT 词法分析器：把源代码切分为 Token 流
from .errors import LytError

KEYWORDS = {
    "let", "var", "fn", "struct", "if", "elif", "else",
    "while", "for", "in", "break", "continue", "return",
    "true", "false", "nil", "and", "or", "not",
}

TWO_CHAR_OPS = {"==", "!=", "<=", ">=", "|>"}
ONE_CHAR_OPS = set("+-*/%<>=(){}[],:.")
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}


class Token:
    __slots__ = ("kind", "value", "line")

    def __init__(self, kind, value, line):
        self.kind = kind      # INT / STRING / IDENT / KW / OP / NEWLINE / EOF
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Token({self.kind}, {self.value!r}, line={self.line})"


def tokenize(source):
    tokens = []
    i = 0
    line = 1
    n = len(source)
    bracket_depth = 0  # 在 () 和 [] 内部忽略换行，支持跨行数组/参数

    while i < n:
        c = source[i]

        if c in " \t\r":
            i += 1
            continue

        if c == "\n":
            if bracket_depth == 0 and (not tokens or tokens[-1].kind != "NEWLINE"):
                tokens.append(Token("NEWLINE", "\n", line))
            line += 1
            i += 1
            continue

        if c == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue

        if c.isdigit():
            start = i
            while i < n and (source[i].isdigit() or source[i] == "_"):
                i += 1
            text = source[start:i].replace("_", "")
            tokens.append(Token("INT", int(text), line))
            continue

        if c == '"':
            start_line = line
            i += 1
            buf = []
            while True:
                if i >= n:
                    raise LytError("字符串未闭合", start_line, "词法错误")
                ch = source[i]
                if ch == '"':
                    i += 1
                    break
                if ch == "\\":
                    i += 1
                    if i >= n:
                        raise LytError("字符串转义不完整", line, "词法错误")
                    esc = source[i]
                    if esc not in ESCAPES:
                        raise LytError(f"未知转义字符 \\{esc}", line, "词法错误")
                    buf.append(ESCAPES[esc])
                    i += 1
                else:
                    if ch == "\n":
                        line += 1
                    buf.append(ch)
                    i += 1
            tokens.append(Token("STRING", "".join(buf), start_line))
            continue

        if c.isalpha() or c == "_":
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
            word = source[start:i]
            if word in KEYWORDS:
                tokens.append(Token("KW", word, line))
            else:
                tokens.append(Token("IDENT", word, line))
            continue

        two = source[i:i + 2]
        if two in TWO_CHAR_OPS:
            tokens.append(Token("OP", two, line))
            i += 2
            continue

        if c in ONE_CHAR_OPS:
            if c in "([":
                bracket_depth += 1
            elif c in ")]":
                bracket_depth = max(0, bracket_depth - 1)
            tokens.append(Token("OP", c, line))
            i += 1
            continue

        raise LytError(f"无法识别的字符 '{c}'", line, "词法错误")

    tokens.append(Token("EOF", "", line))
    return tokens

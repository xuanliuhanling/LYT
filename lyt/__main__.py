# 命令行入口：python -m lyt <脚本.lyt>
import sys

from .errors import LytError
from .lexer import tokenize
from .parser import Parser
from .interpreter import Interpreter


def main(argv):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if not argv:
        print("用法: python -m lyt <脚本.lyt>", file=sys.stderr)
        return 2

    path = argv[0]
    try:
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
    except OSError as exc:
        print(f"[LYT 错误] 无法读取文件 {path}: {exc}", file=sys.stderr)
        return 2

    try:
        tokens = tokenize(source)
        program = Parser(tokens).parse_program()
        Interpreter().run(program)
    except LytError as exc:
        print(exc.format(), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# LYT 解释器包
from .errors import LytError
from .lexer import tokenize
from .parser import Parser
from .interpreter import Interpreter


def run_source(source):
    """解析并执行一段 LYT 源代码。"""
    program = Parser(tokenize(source)).parse_program()
    Interpreter().run(program)

# LYT 抽象语法树节点定义

# ---------- 表达式 ----------
class Literal:
    def __init__(self, value, line):
        self.value = value
        self.line = line


class Name:
    def __init__(self, name, line):
        self.name = name
        self.line = line


class ArrayLit:
    def __init__(self, items, line):
        self.items = items
        self.line = line


class UnaryOp:
    def __init__(self, op, operand, line):
        self.op = op
        self.operand = operand
        self.line = line


class BinaryOp:
    def __init__(self, op, left, right, line):
        self.op = op
        self.left = left
        self.right = right
        self.line = line


class LogicalOp:
    def __init__(self, op, left, right, line):
        self.op = op
        self.left = left
        self.right = right
        self.line = line


class Call:
    def __init__(self, func, args, line):
        self.func = func
        self.args = args
        self.line = line


class Index:
    def __init__(self, obj, index, line):
        self.obj = obj
        self.index = index
        self.line = line


class Field:
    def __init__(self, obj, name, line):
        self.obj = obj
        self.name = name
        self.line = line


class Lambda:
    def __init__(self, params, body, line):
        self.params = params
        self.body = body
        self.line = line


class Pipeline:
    def __init__(self, left, right, line):
        self.left = left
        self.right = right
        self.line = line


# ---------- 语句 ----------
class LetStmt:
    def __init__(self, name, value, is_const, line):
        self.name = name
        self.value = value
        self.is_const = is_const
        self.line = line


class AssignStmt:
    def __init__(self, target, value, line):
        self.target = target
        self.value = value
        self.line = line


class FnDecl:
    def __init__(self, name, params, body, line):
        self.name = name
        self.params = params
        self.body = body
        self.line = line


class StructDecl:
    def __init__(self, name, fields, line):
        self.name = name
        self.fields = fields  # [(字段名, 默认值表达式, 行号), ...]
        self.line = line


class IfStmt:
    def __init__(self, branches, else_body, line):
        self.branches = branches  # [(条件表达式, 语句列表), ...]
        self.else_body = else_body
        self.line = line


class WhileStmt:
    def __init__(self, cond, body, line):
        self.cond = cond
        self.body = body
        self.line = line


class ForStmt:
    def __init__(self, var_name, iterable, body, line):
        self.var_name = var_name
        self.iterable = iterable
        self.body = body
        self.line = line


class BreakStmt:
    def __init__(self, line):
        self.line = line


class ContinueStmt:
    def __init__(self, line):
        self.line = line


class ReturnStmt:
    def __init__(self, value, line):
        self.value = value
        self.line = line


class ExprStmt:
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line

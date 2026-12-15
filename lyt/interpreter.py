# LYT 解释器：环境、运行时值与语法树求值器
import json
import sys

from .errors import LytError
from . import nodes as N


# ---------- 运行时值 ----------
class LytArray:
    __slots__ = ("items",)

    def __init__(self, items=None):
        self.items = list(items) if items is not None else []


class StructType:
    def __init__(self, name, fields, closure_env):
        self.name = name
        self.fields = fields  # [(字段名, 默认值表达式, 行号), ...]
        self.closure_env = closure_env


class StructInstance:
    __slots__ = ("type_def", "values")

    def __init__(self, type_def, values):
        self.type_def = type_def
        self.values = values  # dict，保持字段声明顺序


class LytFunction:
    __slots__ = ("name", "params", "body", "closure")

    def __init__(self, name, params, body, closure):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure


class BuiltinFunction:
    __slots__ = ("name", "func")

    def __init__(self, name, func):
        self.name = name
        self.func = func


class Binding:
    __slots__ = ("value", "is_const")

    def __init__(self, value, is_const):
        self.value = value
        self.is_const = is_const


class Env:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def define(self, name, value, is_const, line):
        if name in self.vars:
            raise LytError(f"标识符 '{name}' 已在当前作用域中定义", line)
        self.vars[name] = Binding(value, is_const)

    def get(self, name, line):
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name].value
            env = env.parent
        raise LytError(f"未定义的标识符 '{name}'", line)

    def assign(self, name, value, line):
        env = self
        while env is not None:
            if name in env.vars:
                binding = env.vars[name]
                if binding.is_const:
                    raise LytError(f"不能给 let 常量 '{name}' 重新赋值（可变变量请用 var 声明）", line)
                binding.value = value
                return
            env = env.parent
        raise LytError(f"未定义的标识符 '{name}'", line)


# ---------- 控制流信号 ----------
class _ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


# ---------- 值的格式化与类型 ----------
def type_name(value):
    if value is None:
        return "nil"
    if type(value) is bool:
        return "bool"
    if type(value) is int:
        return "int"
    if type(value) is str:
        return "string"
    if isinstance(value, LytArray):
        return "array"
    if isinstance(value, StructInstance):
        return "struct"
    if isinstance(value, StructType):
        return "struct_type"
    if isinstance(value, (LytFunction, BuiltinFunction)):
        return "function"
    return "unknown"


def format_nested(value):
    if type(value) is str:
        return json.dumps(value, ensure_ascii=False)
    return format_value(value)


def format_value(value):
    if value is None:
        return "nil"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int:
        return str(value)
    if type(value) is str:
        return value
    if isinstance(value, LytArray):
        return "[" + ", ".join(format_nested(x) for x in value.items) + "]"
    if isinstance(value, StructInstance):
        parts = [f"{k} = {format_nested(v)}" for k, v in value.values.items()]
        return f"{value.type_def.name}(" + ", ".join(parts) + ")"
    if isinstance(value, StructType):
        return f"<struct {value.name}>"
    if isinstance(value, LytFunction):
        return f"<fn {value.name}>"
    if isinstance(value, BuiltinFunction):
        return f"<builtin {value.name}>"
    return str(value)


def is_truthy(value):
    if value is None:
        return False
    if type(value) is bool:
        return value
    return True


def lyt_equal(a, b):
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if a is None or b is None:
        return a is None and b is None
    if type(a) is int and type(b) is int:
        return a == b
    if type(a) is str and type(b) is str:
        return a == b
    if isinstance(a, LytArray) and isinstance(b, LytArray):
        if len(a.items) != len(b.items):
            return False
        return all(lyt_equal(x, y) for x, y in zip(a.items, b.items))
    if isinstance(a, StructInstance) and isinstance(b, StructInstance):
        if a.type_def.name != b.type_def.name:
            return False
        if set(a.values.keys()) != set(b.values.keys()):
            return False
        return all(lyt_equal(a.values[k], b.values[k]) for k in a.values)
    return False


def is_int(value):
    return type(value) is int


# ---------- 内置函数 ----------
def _check_arity(name, args, low, high, line):
    if len(args) < low or len(args) > high:
        if low == high:
            expect = f"{low}"
        else:
            expect = f"{low}~{high}"
        raise LytError(f"{name} 需要 {expect} 个参数，实际传入 {len(args)} 个", line)


def builtin_print(interp, args, line):
    print(" ".join(format_value(a) for a in args))
    return None


def builtin_input(interp, args, line):
    _check_arity("input", args, 0, 1, line)
    if len(args) == 1:
        sys.stdout.write(format_value(args[0]))
        sys.stdout.flush()
    text = sys.stdin.readline()
    if text == "":
        return None
    return text.rstrip("\r\n")


def builtin_len(interp, args, line):
    _check_arity("len", args, 1, 1, line)
    value = args[0]
    if isinstance(value, LytArray):
        return len(value.items)
    if type(value) is str:
        return len(value)
    raise LytError(f"len 不支持 {type_name(value)} 类型", line)


def builtin_typeof(interp, args, line):
    _check_arity("typeof", args, 1, 1, line)
    return type_name(args[0])


def builtin_str(interp, args, line):
    _check_arity("str", args, 1, 1, line)
    return format_value(args[0])


def builtin_int(interp, args, line):
    _check_arity("int", args, 1, 1, line)
    value = args[0]
    if is_int(value):
        return value
    if type(value) is str:
        text = value.strip()
        if text == "":
            raise LytError("int 无法把空字符串转换为整数", line)
        digits = text[1:] if text[0] in "+-" else text
        if digits == "" or not digits.isdigit():
            raise LytError(f"int 无法把字符串 {json.dumps(value, ensure_ascii=False)} 转换为整数", line)
        return int(text)
    raise LytError(f"int 不支持 {type_name(value)} 类型", line)


def builtin_push(interp, args, line):
    _check_arity("push", args, 2, 2, line)
    arr = args[0]
    if not isinstance(arr, LytArray):
        raise LytError(f"push 的第一个参数必须是数组，实际为 {type_name(arr)}", line)
    arr.items.append(args[1])
    return arr


def builtin_pop(interp, args, line):
    _check_arity("pop", args, 1, 1, line)
    arr = args[0]
    if not isinstance(arr, LytArray):
        raise LytError(f"pop 的参数必须是数组，实际为 {type_name(arr)}", line)
    if not arr.items:
        raise LytError("不能对空数组调用 pop", line)
    return arr.items.pop()


def builtin_range(interp, args, line):
    _check_arity("range", args, 1, 3, line)
    for a in args:
        if not is_int(a):
            raise LytError(f"range 的参数必须是整数，实际为 {type_name(a)}", line)
    if len(args) == 1:
        start, end, step = 0, args[0], 1
    elif len(args) == 2:
        start, end, step = args[0], args[1], 1
    else:
        start, end, step = args[0], args[1], args[2]
    if step == 0:
        raise LytError("range 的步长不能为 0", line)
    return LytArray(list(range(start, end, step)))


def builtin_assert(interp, args, line):
    _check_arity("assert", args, 1, 2, line)
    if not is_truthy(args[0]):
        message = format_value(args[1]) if len(args) == 2 else "断言失败"
        raise LytError(f"assert 失败：{message}", line)
    return None


def builtin_assert_eq(interp, args, line):
    _check_arity("assert_eq", args, 2, 3, line)
    if not lyt_equal(args[0], args[1]):
        suffix = f"（{format_value(args[2])}）" if len(args) == 3 else ""
        raise LytError(
            f"assert_eq 失败{suffix}：期望 {format_value(args[1])}，实际 {format_value(args[0])}",
            line,
        )
    return None


BUILTINS = {
    "print": builtin_print,
    "input": builtin_input,
    "len": builtin_len,
    "typeof": builtin_typeof,
    "str": builtin_str,
    "int": builtin_int,
    "push": builtin_push,
    "pop": builtin_pop,
    "range": builtin_range,
    "assert": builtin_assert,
    "assert_eq": builtin_assert_eq,
}


# ---------- 求值器 ----------
class Interpreter:
    def __init__(self):
        self.global_env = Env()
        for name, func in BUILTINS.items():
            self.global_env.define(name, BuiltinFunction(name, func), True, None)
        self.loop_depth = 0
        self.func_depth = 0

    def run(self, program):
        for stmt in program:
            self.eval_stmt(stmt, self.global_env)

    def run_block(self, stmts, env):
        for stmt in stmts:
            self.eval_stmt(stmt, env)

    # ---------- 语句 ----------
    def eval_stmt(self, node, env):
        if isinstance(node, N.LetStmt):
            value = self.eval_expr(node.value, env)
            env.define(node.name, value, node.is_const, node.line)
            return None

        if isinstance(node, N.AssignStmt):
            target = node.target
            if isinstance(target, N.Name):
                value = self.eval_expr(node.value, env)
                env.assign(target.name, value, node.line)
            elif isinstance(target, N.Field):
                obj = self.eval_expr(target.obj, env)
                value = self.eval_expr(node.value, env)
                self.set_field(obj, target.name, value, node.line)
            elif isinstance(target, N.Index):
                obj = self.eval_expr(target.obj, env)
                index = self.eval_expr(target.index, env)
                value = self.eval_expr(node.value, env)
                self.set_index(obj, index, value, node.line)
            else:
                raise LytError("无效的赋值目标", node.line)
            return None

        if isinstance(node, N.FnDecl):
            func = LytFunction(node.name, node.params, node.body, env)
            env.define(node.name, func, True, node.line)
            return None

        if isinstance(node, N.StructDecl):
            struct_type = StructType(node.name, node.fields, env)
            env.define(node.name, struct_type, True, node.line)
            return None

        if isinstance(node, N.IfStmt):
            for cond, body in node.branches:
                if is_truthy(self.eval_expr(cond, env)):
                    self.run_block(body, Env(env))
                    return None
            if node.else_body is not None:
                self.run_block(node.else_body, Env(env))
            return None

        if isinstance(node, N.WhileStmt):
            self.loop_depth += 1
            try:
                while is_truthy(self.eval_expr(node.cond, env)):
                    try:
                        self.run_block(node.body, Env(env))
                    except _ContinueSignal:
                        continue
                    except _BreakSignal:
                        break
            finally:
                self.loop_depth -= 1
            return None

        if isinstance(node, N.ForStmt):
            iterable = self.eval_expr(node.iterable, env)
            if isinstance(iterable, LytArray):
                sequence = list(iterable.items)
            elif type(iterable) is str:
                sequence = list(iterable)
            else:
                raise LytError(f"for 只能遍历数组或字符串，实际为 {type_name(iterable)}", node.line)
            self.loop_depth += 1
            try:
                for item in sequence:
                    loop_env = Env(env)
                    loop_env.define(node.var_name, item, False, node.line)
                    try:
                        self.run_block(node.body, loop_env)
                    except _ContinueSignal:
                        continue
                    except _BreakSignal:
                        break
            finally:
                self.loop_depth -= 1
            return None

        if isinstance(node, N.BreakStmt):
            if self.loop_depth == 0:
                raise LytError("break 只能出现在循环内部", node.line)
            raise _BreakSignal()

        if isinstance(node, N.ContinueStmt):
            if self.loop_depth == 0:
                raise LytError("continue 只能出现在循环内部", node.line)
            raise _ContinueSignal()

        if isinstance(node, N.ReturnStmt):
            if self.func_depth == 0:
                raise LytError("return 只能出现在函数内部", node.line)
            value = self.eval_expr(node.value, env) if node.value is not None else None
            raise _ReturnSignal(value)

        if isinstance(node, N.ExprStmt):
            self.eval_expr(node.expr, env)
            return None

        raise LytError("内部错误：未知语句类型", getattr(node, "line", None))

    # ---------- 表达式 ----------
    def eval_expr(self, node, env):
        if isinstance(node, N.Literal):
            return node.value

        if isinstance(node, N.Name):
            return env.get(node.name, node.line)

        if isinstance(node, N.ArrayLit):
            return LytArray([self.eval_expr(item, env) for item in node.items])

        if isinstance(node, N.UnaryOp):
            value = self.eval_expr(node.operand, env)
            if node.op == "-":
                if not is_int(value):
                    raise LytError(f"一元 '-' 只能用于整数，实际为 {type_name(value)}", node.line)
                return -value
            if node.op == "not":
                return not is_truthy(value)
            raise LytError(f"未知一元运算符 {node.op}", node.line)

        if isinstance(node, N.BinaryOp):
            left = self.eval_expr(node.left, env)
            right = self.eval_expr(node.right, env)
            return self.eval_binary(node.op, left, right, node.line)

        if isinstance(node, N.LogicalOp):
            left = self.eval_expr(node.left, env)
            if node.op == "and":
                if not is_truthy(left):
                    return False
                return is_truthy(self.eval_expr(node.right, env))
            if is_truthy(left):
                return True
            return is_truthy(self.eval_expr(node.right, env))

        if isinstance(node, N.Pipeline):
            value = self.eval_expr(node.left, env)
            callee = self.eval_expr(node.right, env)
            return self.call_value(callee, [value], node.line)

        if isinstance(node, N.Call):
            callee = self.eval_expr(node.func, env)
            args = [self.eval_expr(a, env) for a in node.args]
            return self.call_value(callee, args, node.line)

        if isinstance(node, N.Index):
            obj = self.eval_expr(node.obj, env)
            index = self.eval_expr(node.index, env)
            return self.get_index(obj, index, node.line)

        if isinstance(node, N.Field):
            obj = self.eval_expr(node.obj, env)
            if not isinstance(obj, StructInstance):
                raise LytError(f"只有结构体实例可以访问字段，实际为 {type_name(obj)}", node.line)
            if node.name not in obj.values:
                raise LytError(f"结构体 {obj.type_def.name} 没有字段 '{node.name}'", node.line)
            return obj.values[node.name]

        if isinstance(node, N.Lambda):
            return LytFunction("<匿名函数>", node.params, node.body, env)

        raise LytError("内部错误：未知表达式类型", getattr(node, "line", None))

    # ---------- 运算符 ----------
    def eval_binary(self, op, left, right, line):
        if op == "==":
            return lyt_equal(left, right)
        if op == "!=":
            return not lyt_equal(left, right)

        if op == "+":
            if is_int(left) and is_int(right):
                return left + right
            if type(left) is str and type(right) is str:
                return left + right
            if isinstance(left, LytArray) and isinstance(right, LytArray):
                return LytArray(left.items + right.items)
            raise LytError(f"'+' 不支持 {type_name(left)} 和 {type_name(right)}", line)

        if op == "-":
            self.require_ints(op, left, right, line)
            return left - right

        if op == "*":
            if is_int(left) and is_int(right):
                return left * right
            if type(left) is str and is_int(right):
                if right < 0:
                    raise LytError("字符串重复次数不能为负数", line)
                return left * right
            if is_int(left) and type(right) is str:
                if left < 0:
                    raise LytError("字符串重复次数不能为负数", line)
                return left * right
            raise LytError(f"'*' 不支持 {type_name(left)} 和 {type_name(right)}", line)

        if op == "/":
            self.require_ints(op, left, right, line)
            if right == 0:
                raise LytError("除数不能为 0", line)
            quotient = abs(left) // abs(right)
            return quotient if (left >= 0) == (right >= 0) else -quotient

        if op == "%":
            self.require_ints(op, left, right, line)
            if right == 0:
                raise LytError("除数不能为 0", line)
            quotient = abs(left) // abs(right)
            if (left >= 0) != (right >= 0):
                quotient = -quotient
            return left - quotient * right

        if op in ("<", "<=", ">", ">="):
            if is_int(left) and is_int(right):
                pass
            elif type(left) is str and type(right) is str:
                pass
            else:
                raise LytError(f"'{op}' 不支持 {type_name(left)} 和 {type_name(right)}", line)
            if op == "<":
                return left < right
            if op == "<=":
                return left <= right
            if op == ">":
                return left > right
            return left >= right

        raise LytError(f"未知二元运算符 {op}", line)

    def require_ints(self, op, left, right, line):
        if not is_int(left) or not is_int(right):
            raise LytError(
                f"'{op}' 只能用于整数，实际为 {type_name(left)} 和 {type_name(right)}",
                line,
            )

    # ---------- 下标与字段 ----------
    def get_index(self, obj, index, line):
        if isinstance(obj, LytArray):
            if not is_int(index):
                raise LytError(f"数组下标必须是整数，实际为 {type_name(index)}", line)
            length = len(obj.items)
            real = index + length if index < 0 else index
            if real < 0 or real >= length:
                raise LytError(f"数组下标越界：{index}（数组长度 {length}）", line)
            return obj.items[real]
        if type(obj) is str:
            if not is_int(index):
                raise LytError(f"字符串下标必须是整数，实际为 {type_name(index)}", line)
            length = len(obj)
            real = index + length if index < 0 else index
            if real < 0 or real >= length:
                raise LytError(f"字符串下标越界：{index}（字符串长度 {length}）", line)
            return obj[real]
        raise LytError(f"只有数组和字符串支持下标访问，实际为 {type_name(obj)}", line)

    def set_index(self, obj, index, value, line):
        if type(obj) is str:
            raise LytError("字符串不可变，不能通过下标赋值", line)
        if not isinstance(obj, LytArray):
            raise LytError(f"只有数组支持下标赋值，实际为 {type_name(obj)}", line)
        if not is_int(index):
            raise LytError(f"数组下标必须是整数，实际为 {type_name(index)}", line)
        length = len(obj.items)
        real = index + length if index < 0 else index
        if real < 0 or real >= length:
            raise LytError(f"数组下标越界：{index}（数组长度 {length}）", line)
        obj.items[real] = value

    def set_field(self, obj, name, value, line):
        if not isinstance(obj, StructInstance):
            raise LytError(f"只有结构体实例可以给字段赋值，实际为 {type_name(obj)}", line)
        if name not in obj.values:
            raise LytError(f"结构体 {obj.type_def.name} 没有字段 '{name}'", line)
        obj.values[name] = value

    # ---------- 函数调用 ----------
    def call_value(self, callee, args, line):
        if isinstance(callee, BuiltinFunction):
            return callee.func(self, args, line)

        if isinstance(callee, LytFunction):
            if len(args) != len(callee.params):
                raise LytError(
                    f"函数 {callee.name} 需要 {len(callee.params)} 个参数，实际传入 {len(args)} 个",
                    line,
                )
            call_env = Env(callee.closure)
            for name, value in zip(callee.params, args):
                call_env.define(name, value, False, line)
            old_loop_depth = self.loop_depth
            self.loop_depth = 0
            self.func_depth += 1
            try:
                self.run_block(callee.body, call_env)
                return None
            except _ReturnSignal as ret:
                return ret.value
            finally:
                self.func_depth -= 1
                self.loop_depth = old_loop_depth

        if isinstance(callee, StructType):
            fields = callee.fields
            if len(args) > len(fields):
                raise LytError(
                    f"结构体 {callee.name} 最多接受 {len(fields)} 个构造参数，实际传入 {len(args)} 个",
                    line,
                )
            values = {}
            for idx, (field_name, default_expr, _) in enumerate(fields):
                if idx < len(args):
                    values[field_name] = args[idx]
                else:
                    values[field_name] = self.eval_expr(default_expr, callee.closure_env)
            return StructInstance(callee, values)

        raise LytError(f"值 {format_value(callee)} 不可调用（类型 {type_name(callee)}）", line)

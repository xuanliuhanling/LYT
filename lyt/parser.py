# LYT 语法分析器：把 Token 流解析为抽象语法树
from .errors import LytError
from . import nodes as N


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ---------- 基础工具 ----------
    def peek(self, offset=0):
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def check(self, kind, value=None):
        tok = self.peek()
        if tok.kind != kind:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def check_op(self, value):
        return self.check("OP", value)

    def check_kw(self, value):
        return self.check("KW", value)

    def match(self, kind, value=None):
        if self.check(kind, value):
            return self.advance()
        return None

    def expect(self, kind, value, message):
        if self.check(kind, value):
            return self.advance()
        tok = self.peek()
        got = "文件结尾" if tok.kind == "EOF" else repr(tok.value)
        raise LytError(f"{message}（实际遇到 {got}）", tok.line, "语法错误")

    def skip_newlines(self):
        while self.check("NEWLINE"):
            self.advance()

    # ---------- 程序与语句 ----------
    def parse_program(self):
        stmts = []
        self.skip_newlines()
        while not self.check("EOF"):
            stmts.append(self.parse_stmt())
            self.skip_newlines()
        return stmts

    def parse_block(self):
        self.expect("OP", "{", "代码块需要以 '{' 开始")
        self.skip_newlines()
        stmts = []
        while not self.check_op("}"):
            if self.check("EOF"):
                raise LytError("代码块缺少 '}'", self.peek().line, "语法错误")
            stmts.append(self.parse_stmt())
            self.skip_newlines()
        self.advance()  # 消费 '}'
        return stmts

    def parse_stmt(self):
        tok = self.peek()

        if tok.kind == "KW":
            kw = tok.value
            if kw in ("let", "var"):
                return self.parse_let(kw)
            if kw == "fn" and self.peek(1).kind == "IDENT":
                return self.parse_fn_decl()
            if kw == "struct":
                return self.parse_struct_decl()
            if kw == "if":
                return self.parse_if()
            if kw == "while":
                return self.parse_while()
            if kw == "for":
                return self.parse_for()
            if kw == "break":
                self.advance()
                return N.BreakStmt(tok.line)
            if kw == "continue":
                self.advance()
                return N.ContinueStmt(tok.line)
            if kw == "return":
                return self.parse_return()

        expr = self.parse_expression()
        if self.check_op("="):
            if not isinstance(expr, (N.Name, N.Field, N.Index)):
                raise LytError("无效的赋值目标", tok.line, "语法错误")
            eq = self.advance()
            value = self.parse_expression()
            return N.AssignStmt(expr, value, eq.line)
        return N.ExprStmt(expr, tok.line)

    def parse_let(self, kw):
        tok = self.advance()
        name_tok = self.expect("IDENT", None, "变量声明缺少变量名")
        self.expect("OP", "=", f"变量 '{name_tok.value}' 声明缺少 '='")
        value = self.parse_expression()
        return N.LetStmt(name_tok.value, value, kw == "let", tok.line)

    def parse_params(self):
        self.expect("OP", "(", "参数列表需要以 '(' 开始")
        params = []
        if not self.check_op(")"):
            while True:
                p = self.expect("IDENT", None, "参数名不合法")
                if p.value in params:
                    raise LytError(f"参数名重复：{p.value}", p.line, "语法错误")
                params.append(p.value)
                if self.match("OP", ","):
                    continue
                break
        self.expect("OP", ")", "参数列表缺少 ')'")
        return params

    def parse_fn_decl(self):
        tok = self.advance()  # fn
        name_tok = self.expect("IDENT", None, "函数声明缺少函数名")
        params = self.parse_params()
        self.skip_newlines()
        body = self.parse_block()
        return N.FnDecl(name_tok.value, params, body, tok.line)

    def parse_struct_decl(self):
        tok = self.advance()  # struct
        name_tok = self.expect("IDENT", None, "结构体声明缺少名称")
        self.expect("OP", "{", "结构体定义需要以 '{' 开始")
        self.skip_newlines()
        fields = []
        names = set()
        while not self.check_op("}"):
            if self.check("EOF"):
                raise LytError("结构体定义缺少 '}'", self.peek().line, "语法错误")
            field_tok = self.expect("IDENT", None, "结构体字段名不合法")
            if field_tok.value in names:
                raise LytError(f"结构体字段重复：{field_tok.value}", field_tok.line, "语法错误")
            names.add(field_tok.value)
            self.expect("OP", ":", f"结构体字段 '{field_tok.value}' 缺少默认值（应写作 字段: 默认值）")
            default = self.parse_expression()
            fields.append((field_tok.value, default, field_tok.line))
            self.match("OP", ",")
            self.skip_newlines()
        self.advance()  # 消费 '}'
        return N.StructDecl(name_tok.value, fields, tok.line)

    def parse_if(self):
        tok = self.advance()  # if
        cond = self.parse_expression()
        self.skip_newlines()
        body = self.parse_block()
        branches = [(cond, body)]
        else_body = None

        while True:
            self.skip_newlines()
            if self.check_kw("elif"):
                self.advance()
                c = self.parse_expression()
                self.skip_newlines()
                b = self.parse_block()
                branches.append((c, b))
            elif self.check_kw("else"):
                self.advance()
                self.skip_newlines()
                else_body = self.parse_block()
                break
            else:
                break
        return N.IfStmt(branches, else_body, tok.line)

    def parse_while(self):
        tok = self.advance()
        cond = self.parse_expression()
        self.skip_newlines()
        body = self.parse_block()
        return N.WhileStmt(cond, body, tok.line)

    def parse_for(self):
        tok = self.advance()
        var_tok = self.expect("IDENT", None, "for 语句缺少循环变量")
        self.expect("KW", "in", "for 语句缺少 'in'")
        iterable = self.parse_expression()
        self.skip_newlines()
        body = self.parse_block()
        return N.ForStmt(var_tok.value, iterable, body, tok.line)

    def parse_return(self):
        tok = self.advance()
        if self.check("NEWLINE") or self.check("EOF") or self.check_op("}"):
            return N.ReturnStmt(None, tok.line)
        value = self.parse_expression()
        return N.ReturnStmt(value, tok.line)

    # ---------- 表达式 ----------
    def parse_expression(self):
        return self.parse_pipeline()

    def parse_pipeline(self):
        left = self.parse_or()
        while self.check_op("|>"):
            tok = self.advance()
            right = self.parse_or()
            left = N.Pipeline(left, right, tok.line)
        return left

    def parse_or(self):
        left = self.parse_and()
        while self.check_kw("or"):
            tok = self.advance()
            right = self.parse_and()
            left = N.LogicalOp("or", left, right, tok.line)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.check_kw("and"):
            tok = self.advance()
            right = self.parse_not()
            left = N.LogicalOp("and", left, right, tok.line)
        return left

    def parse_not(self):
        if self.check_kw("not"):
            tok = self.advance()
            operand = self.parse_not()
            return N.UnaryOp("not", operand, tok.line)
        return self.parse_equality()

    def parse_equality(self):
        left = self.parse_comparison()
        while self.check_op("==") or self.check_op("!="):
            tok = self.advance()
            right = self.parse_comparison()
            left = N.BinaryOp(tok.value, left, right, tok.line)
        return left

    def parse_comparison(self):
        left = self.parse_additive()
        while self.peek().kind == "OP" and self.peek().value in ("<", "<=", ">", ">="):
            tok = self.advance()
            right = self.parse_additive()
            left = N.BinaryOp(tok.value, left, right, tok.line)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.peek().kind == "OP" and self.peek().value in ("+", "-"):
            tok = self.advance()
            right = self.parse_multiplicative()
            left = N.BinaryOp(tok.value, left, right, tok.line)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.peek().kind == "OP" and self.peek().value in ("*", "/", "%"):
            tok = self.advance()
            right = self.parse_unary()
            left = N.BinaryOp(tok.value, left, right, tok.line)
        return left

    def parse_unary(self):
        if self.check_op("-"):
            tok = self.advance()
            operand = self.parse_unary()
            return N.UnaryOp("-", operand, tok.line)
        return self.parse_postfix()

    def parse_postfix(self):
        node = self.parse_primary()
        while True:
            if self.check_op("("):
                tok = self.advance()
                args = []
                if not self.check_op(")"):
                    while True:
                        args.append(self.parse_expression())
                        if self.match("OP", ","):
                            if self.check_op(")"):
                                break
                            continue
                        break
                self.expect("OP", ")", "函数调用缺少 ')'")
                node = N.Call(node, args, tok.line)
            elif self.check_op("["):
                tok = self.advance()
                index = self.parse_expression()
                self.expect("OP", "]", "下标访问缺少 ']'")
                node = N.Index(node, index, tok.line)
            elif self.check_op("."):
                tok = self.advance()
                name_tok = self.expect("IDENT", None, "字段访问缺少字段名")
                node = N.Field(node, name_tok.value, tok.line)
            else:
                break
        return node

    def parse_primary(self):
        tok = self.peek()

        if tok.kind == "INT":
            self.advance()
            return N.Literal(tok.value, tok.line)
        if tok.kind == "STRING":
            self.advance()
            return N.Literal(tok.value, tok.line)
        if tok.kind == "KW":
            if tok.value == "true":
                self.advance()
                return N.Literal(True, tok.line)
            if tok.value == "false":
                self.advance()
                return N.Literal(False, tok.line)
            if tok.value == "nil":
                self.advance()
                return N.Literal(None, tok.line)
            if tok.value == "fn":
                self.advance()
                params = self.parse_params()
                self.skip_newlines()
                body = self.parse_block()
                return N.Lambda(params, body, tok.line)
        if tok.kind == "IDENT":
            self.advance()
            return N.Name(tok.value, tok.line)
        if self.check_op("("):
            self.advance()
            expr = self.parse_expression()
            self.expect("OP", ")", "括号表达式缺少 ')'")
            return expr
        if self.check_op("["):
            self.advance()
            items = []
            if not self.check_op("]"):
                while True:
                    items.append(self.parse_expression())
                    if self.match("OP", ","):
                        if self.check_op("]"):
                            break
                        continue
                    break
            self.expect("OP", "]", "数组字面量缺少 ']'")
            return N.ArrayLit(items, tok.line)

        got = "文件结尾" if tok.kind == "EOF" else repr(tok.value)
        raise LytError(f"表达式中出现意外的 {got}", tok.line, "语法错误")

# LYT 开发指南（面向人类开发者）

本指南说明如何安装、运行、测试、扩展 LYT 解释器，以及如何基于 LYT 语言开发程序。
语言语法细节见 [LYT语法规则.md](LYT语法规则.md)；测试用例逐项说明见
[测试用例说明.md](测试用例说明.md)；验收演示与答辩准备见 [验收答辩指南.md](验收答辩指南.md)；
给编程 Agent 使用的 Skill 文档见 [.trae/skills/lyt/SKILL.md](../.trae/skills/lyt/SKILL.md)。

## 1. 快速开始

环境要求：Python 3.8+（开发与测试使用 Python 3.10.11），无第三方依赖。

```bash
# 运行一个 LYT 脚本
python -m lyt examples/hello.lyt

# 运行全部黑盒测试（29 个用例）
python tests/run_tests.py

# 只跑文件名包含关键字的用例
python tests/run_tests.py 09

# 运行性能对比并生成报告
python benchmarks/run_benchmark.py

# 运行用 LYT 编写的示例应用（带脚本输入演示）
python -m lyt app/dungeon.lyt < app/demo_input.txt
# Windows PowerShell 5 不支持 "<" 重定向，可改用管道：
# Get-Content app/demo_input.txt | python -m lyt app/dungeon.lyt
```

在 Windows PowerShell 下同样适用；解释器内部会把标准输入输出编码设置为 UTF-8。

## 2. 项目结构

```
.
├── lyt/                    # 解释器源码（纯 Python，无依赖）
│   ├── __init__.py         # 对外 API：run_source(source)
│   ├── __main__.py         # 命令行入口：python -m lyt <文件>
│   ├── errors.py           # 统一错误类型 LytError（带错误类型与行号）
│   ├── lexer.py            # 词法分析：源码 -> Token 流
│   ├── nodes.py            # 抽象语法树（AST）节点定义
│   ├── parser.py           # 递归下降语法分析：Token -> AST
│   └── interpreter.py      # 运行时值与 AST 求值器、环境、内置函数
├── tests/
│   ├── run_tests.py        # 一键黑盒测试运行器
│   └── cases/              # 29 个 LYT 测试用例（.lyt/.in/.out/.expect_error）
├── benchmarks/
│   ├── benchmark.lyt       # LYT 性能测试脚本
│   ├── benchmark.py        # 等价 Python 脚本
│   ├── run_benchmark.py    # 对比运行器，生成报告
│   └── 性能测试报告.md
├── docs/
│   ├── LYT语法规则.md      # 语言规范（EBNF、语义、内置函数）
│   └── LYT开发指南.md      # 本文档
├── .trae/skills/lyt/SKILL.md  # 给编程 Agent 使用的 Skill 文档
├── app/                    # 用 LYT 开发的应用程序与 Agent 开发记录
├── ppt/                    # 系统介绍 PPT
├── examples/               # 小型示例脚本
├── README.md
└── 要求.txt                # 课程作业原始要求
```

## 3. 解释器架构

LYT 采用经典的“词法分析 → 递归下降解析 → AST 树遍历求值”三段式：

```
源代码 ──tokenize()──▶ Token 流 ──Parser.parse_program()──▶ AST ──Interpreter.run()──▶ 执行结果
```

### 3.1 词法分析器（lexer.py）

- 输出 `Token(kind, value, line)`，`kind` 为 `INT / STRING / IDENT / KW / OP / NEWLINE / EOF`。
- 记录行号用于报错。
- 维护 `bracket_depth`：在 `()` 与 `[]` 内部不产生 `NEWLINE`，从而支持多行数组/参数与尾随逗号；`{}` 内换行保留，作为语句分隔。
- 处理 `#` 注释与字符串转义。

### 3.2 语法分析器（parser.py）

- 手写递归下降，每条语法规则对应一个 `parse_*` 方法，结构清晰易扩展。
- 表达式优先级按“从低到高”的函数调用层次自然实现：
  `pipeline → or → and → not → equality → comparison → additive → multiplicative → unary → postfix → primary`。
- 语句级区分 `let/var` 声明、赋值（解析表达式后发现 `=` 且目标是名字/字段/下标）和其他语句。
- 语法错误统一抛出 `LytError(..., kind="语法错误")`，携带出错 Token 的行号。

### 3.3 求值器（interpreter.py）

- **值表示**：整数/字符串/布尔/`nil` 直接用 Python 的 `int/str/bool/None`；数组、结构体、结构体类型、函数分别用 `LytArray`、`StructInstance`、`StructType`、`LytFunction`、`BuiltinFunction` 包装。注意 Python 中 `bool` 是 `int` 子类，所有整数判断都使用 `type(v) is int`。
- **环境**：`Env` 链式作用域，每个绑定为 `Binding(value, is_const)`。`let` 绑定 `is_const=True`。
- **控制流**：`return` / `break` / `continue` 用异常信号实现，并由函数调用 / 循环捕获；解释器维护 `loop_depth` 与 `func_depth` 来拒绝非法的 `break`/`return`。
- **闭包**：`LytFunction` 保存定义时的 `Env` 引用，实现词法作用域；每次调用创建新 `Env(parent=closure)`。
- **错误**：`LytError(message, line, kind)`，统一格式 `[LYT 错误类型] 第 N 行：消息`。

## 4. 测试体系

### 4.1 黑盒测试约定

测试全部用 LYT 语言编写，放在 `tests/cases/`，由 `tests/run_tests.py` 以**外部进程**方式调用解释器执行：

| 文件 | 作用 |
| --- | --- |
| `NN_xxx.lyt` | 必选，测试脚本；脚本内用 `assert` / `assert_eq` 自检，失败则非零退出 |
| `NN_xxx.in` | 可选，作为标准输入喂给脚本（UTF-8） |
| `NN_xxx.out` | 可选，期望的标准输出（忽略 CRLF 差异，精确匹配） |
| `NN_xxx.expect_error` | 可选，期望脚本以非零退出码结束，且文件内容（去空白）出现在 stderr 中 |

运行器会打印每个用例的 `[PASS]/[FAIL]`、失败详情以及通过/失败统计，任何失败都会让命令返回非零退出码，适合接入 CI。

### 4.2 覆盖范围

- 正常功能（01–14）：整数算术与优先级、字符串/转义/下标、布尔与真值规则/短路、数组、结构体、`if/elif/else`、`while`/`break`/`continue`、`for-in`/`range`、函数/递归/匿名函数/闭包/管道、作用域与遮蔽、输入输出（`.in` + `.out`）、打印格式（`.out`）、注释与跨行语法、`input()` EOF 行为。
- 错误路径（15–29）：`let` 重新赋值、未定义标识符、除零、下标越界、类型不匹配、语法错误、参数个数错误、循环外 `break`、断言失败、结构体缺字段、字符串下标赋值、`for` 非可迭代对象、词法错误、函数外 `return`、空数组 `pop`。

新增用例：在 `tests/cases/` 添加 `NN_name.lyt`（以及可选 `.in` / `.out` / `.expect_error`），运行 `python tests/run_tests.py` 即可。每个用例的覆盖点与预期结果见 [测试用例说明.md](测试用例说明.md)。

## 5. 扩展语言

以“新增一个内置函数 `abs(x)`”为例，只需两步：

1. 在 `lyt/interpreter.py` 中实现函数并注册：

```python
def builtin_abs(interp, args, line):
    _check_arity("abs", args, 1, 1, line)
    if not is_int(args[0]):
        raise LytError("abs 需要整数参数", line)
    return abs(args[0])

BUILTINS = {
    # ...已有内置函数...
    "abs": builtin_abs,
}
```

2. 在 `tests/cases/` 增加测试用例并在 `docs/LYT语法规则.md` 的内置函数表中补充说明。

新增语句或表达式时需要同时修改四层：`lexer.py`（如新关键字）、`nodes.py`（节点类）、`parser.py`（解析规则）、`interpreter.py`（求值/执行）。建议同时补充语法规则文档与测试用例。

## 6. 编码约定

- 解释器源码只使用 Python 标准库，保持 `python -m lyt` 零依赖可运行。
- 所有面向用户的错误消息使用中文，格式统一、包含行号。
- 代码注释简洁，只解释非显而易见的逻辑。
- 功能修改后必须运行 `python tests/run_tests.py` 确认全部通过。
- Git 提交使用 `feat/test/docs/chore` 前缀，一个提交只做一件完整的事。

## 7. 已知限制与后续方向

- 仅整数算术，无浮点数/字符类型/字典。
- 不支持 `import`/模块系统、异常捕获（`try/catch`）。
- 字符串不支持切片和插值，仅支持下标、长度、拼接、重复、比较。
- 变量未声明即赋值会报“未定义的标识符”，不支持隐式全局变量。
- 性能：tree-walk 解释器约为 CPython 的 1/50（见 `benchmarks/性能测试报告.md`），可通过字节码编译、槽位变量、内联缓存等优化。

## 8. 给编程 Agent 的接入方式

- Trae 等支持 Skill 的 Agent 会自动读取 `.trae/skills/lyt/SKILL.md`；在提示中说明“使用 LYT 语言”即可。
- 其他 Agent（如需要手动注入提示词）可直接把 `.trae/skills/lyt/SKILL.md` 作为系统提示或先阅读它，再参考 `docs/LYT语法规则.md` 与 `tests/cases/`。
- 应用开发示例与真实开发记录见 `app/` 目录。

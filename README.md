# LYT 脚本语言解释器

程序设计作业：设计并实现了解释型通用脚本语言 **LYT**（作业要求中的 ZS 均指 LYT），并完成解释器、黑盒测试、性能对比、开发指南与 AI Skill，以及由编程 Agent 使用 LYT 开发的应用。

## 快速开始

环境要求：Python 3.8+（无第三方依赖）。

```bash
# 运行 LYT 脚本
python -m lyt examples/hello.lyt

# 一键运行全部黑盒测试（29 个用例）
python tests/run_tests.py

# 运行与 Python 的性能对比并生成报告
python benchmarks/run_benchmark.py

# 运行用 LYT 编写的示例应用（bash / cmd）
python -m lyt app/dungeon.lyt < app/demo_input.txt
# Windows PowerShell 不支持 < 重定向，可改用管道：
# Get-Content app/demo_input.txt | python -m lyt app/dungeon.lyt

# 重新生成系统介绍 PPT（需 python-pptx）
python ppt/build_ppt.py
```

## 语言特色

```lyt
struct Hero {
    name: "冒险者",
    hp: 100
}

fn make_heal(h) {
    return fn(amount) {
        h.hp = h.hp + amount
        return h.hp
    }
}

let hero = Hero()
let heal = make_heal(hero)
print(hero.name, 10 |> heal)   # 冒险者 110
```

- `let` / `var` 区分常量与可变变量，块级作用域，支持变量遮蔽
- 整数（任意精度）、字符串、布尔、`nil`、数组、结构体、函数
- `struct` 字段带默认值，按位置构造
- `fn` 函数定义、匿名函数、递归、一等函数与词法闭包
- 管道运算符 `x |> f` 等价于 `f(x)`
- `if / elif / else`、`while`、`for-in`、`break`、`continue`、`return`
- 11 个内置函数：`print`、`input`、`len`、`typeof`、`str`、`int`、`push`、`pop`、`range`、`assert`、`assert_eq`
- 词法 / 语法 / 运行时错误均带中文提示与行号

完整语法见 [docs/LYT语法规则.md](docs/LYT语法规则.md)。

## 项目结构与交付物

| 作业交付物 | 位置 |
| --- | --- |
| 语法规则文档 | [docs/LYT语法规则.md](docs/LYT语法规则.md) |
| 解释器源程序 | [lyt/](lyt/)（`lexer.py`、`parser.py`、`nodes.py`、`interpreter.py`、`__main__.py`、`errors.py`） |
| 黑盒测试集与一键测试 | [tests/run_tests.py](tests/run_tests.py)、[tests/cases/](tests/cases/)、[docs/测试用例说明.md](docs/测试用例说明.md) |
| 性能测试脚本与报告 | [benchmarks/benchmark.lyt](benchmarks/benchmark.lyt)、[benchmarks/benchmark.py](benchmarks/benchmark.py)、[benchmarks/性能测试报告.md](benchmarks/性能测试报告.md) |
| 开发指南与 AI Skill | [docs/LYT开发指南.md](docs/LYT开发指南.md)、[.trae/skills/lyt/SKILL.md](.trae/skills/lyt/SKILL.md)、[AGENTS.md](AGENTS.md) |
| 验收报告 | [docs/验收报告.md](docs/验收报告.md)（对照 8 项提交物的逐项验收证据、演示步骤、5 分钟讲解稿） |
| 验收演示命令 | [docs/验收演示命令.md](docs/验收演示命令.md)（验收演示命令清单） |
| 验收与答辩资料 | [docs/验收答辩指南.md](docs/验收答辩指南.md)（演示流程、讲解提纲、源码导览、18 个问答） |
| 示例程序 | [examples/](examples/)：`hello.lyt`、`fizzbuzz.lyt`、`primes.lyt`、`closure_counter.lyt` |
| Agent 开发的 LYT 应用及记录 | [app/dungeon.lyt](app/dungeon.lyt)、[app/开发记录.md](app/开发记录.md)、[app/demo_input.txt](app/demo_input.txt) |
| 系统介绍 PPT | [ppt/LYT系统介绍.pptx](ppt/LYT系统介绍.pptx)（生成脚本 `ppt/build_ppt.py`） |
| Git 历史记录 | `git log` |

## 示例程序

每个示例运行时会先输出本段演示的语言特性与预期说明，可直接用于现场演示：

```bash
python -m lyt examples/hello.lyt            # 结构体、函数、管道入门
python -m lyt examples/fizzbuzz.lyt         # 条件分支与循环
python -m lyt examples/primes.lyt           # 函数、while、数组与 range
python -m lyt examples/closure_counter.lyt  # 闭包、结构体与管道组合
```

## 测试

黑盒测试脚本全部用 LYT 语言编写，`tests/run_tests.py` 以独立进程运行解释器并检查退出码、标准输出（`.out`）或错误信息（`.expect_error`），共 29 个用例，覆盖全部语法特性与错误分支，当前全部通过。

## 性能

`benchmarks/run_benchmark.py` 用相同算法对比 LYT 与 CPython（素数计数、递归斐波那契、冒泡排序），实测 LYT 耗时约为 Python 的 49.5 倍，输出完全一致。详见 [benchmarks/性能测试报告.md](benchmarks/性能测试报告.md)。

## 版本管理

所有工作均使用 Git 管理，按 `feat` / `test` / `benchmarks` / `docs` 等里程碑拆分提交。

# LYT 语言语法规则

> 作业要求中的 **ZS** 语言在本项目中统一命名为 **LYT**。本文档描述 LYT 语言的完整语法与语义。
> 解释器入口：`python -m lyt <脚本.lyt>`。

## 1. 设计概览

LYT 是一门动态类型、解释执行的通用脚本语言，吸取了 Python、Rust、Lua、Pascal 等语言的优点，并组合出自己的特色：

| 特色 | 说明 |
| --- | --- |
| `let` / `var` 显式区分常量和可变变量 | `let` 绑定不可重新赋值，`var` 绑定可重新赋值；对象内部（数组元素、结构体字段）仍可修改 |
| `struct` 带默认值 | 结构体字段声明时写默认值，构造时可省略尾部参数 |
| 管道运算符 `|>` | `x |> f` 等价于 `f(x)`，让多步数据处理从上到下阅读 |
| 仅整数算术 | 无浮点数，`/` 为向零截断的整数除法，大整数自动精确计算 |
| 简洁的真值规则 | 只有 `false` 和 `nil` 为假，其余值（包括 `0`、`""`、`[]`）均为真 |
| 花括号 + 换行分句 | 不使用分号，语句以换行或 `}` 结束，`()` / `[]` 内自动忽略换行 |
| 一等函数与闭包 | 函数可作为参数、返回值、数组元素，支持词法闭包和匿名函数 `fn(x) { ... }` |
| 错误定位到行 | 词法、语法、运行时错误都带有中文提示和行号 |

Hello World：

```lyt
# 第一个 LYT 程序
let name = "LYT"
print("你好，" + name)
```

## 2. 词法规则

### 2.1 空白与注释

- 空格、制表符、回车用于分隔 Token。
- `#` 开始行注释，直到行尾。
- 空行被忽略。
- 在 `(` `)` 和 `[` `]` 内部，换行符被忽略，因此数组、参数列表可以跨行书写，并允许尾随逗号。

### 2.2 标识符与关键字

- 标识符：以字母或下划线开头，后接字母、数字或下划线（支持 Unicode 字母）。
- 关键字（不能用作变量名或函数名）：

```
let   var   fn    struct  if    elif  else
while for   in    break   continue    return
true  false nil   and     or    not
```

### 2.3 字面量

| 类型 | 写法 | 示例 |
| --- | --- | --- |
| 整数 | 十进制数字，可用下划线分隔 | `0`、`42`、`1_000_000` |
| 字符串 | 双引号包裹，支持转义 | `"hello"`、`"a\nb"` |
| 布尔值 | `true` / `false` | `true` |
| 空值 | `nil` | `nil` |
| 数组 | `[表达式, ...]` | `[1, 2, 3]`、`[[1], [2]]` |
| 匿名函数 | `fn(参数) { 语句... }` | `fn(x) { return x * 2 }` |

字符串支持的转义序列：`\n`（换行）、`\t`（制表符）、`\r`（回车）、`\\`（反斜杠）、`\"`（双引号）、`\'`（单引号）。字符串中也可以直接包含换行。未知转义会报词法错误。

### 2.4 运算符与分隔符

```
+  -  *  /  %  =  ==  !=  <  <=  >  >=
(  )  [  ]  {  }  ,  :  .  |>
```

`|>` 为管道运算符，`:` 仅用于结构体字段默认值，`.` 用于字段访问。

## 3. 数据类型与值语义

| 类型 | `typeof` 结果 | 说明 |
| --- | --- | --- |
| 整数 | `"int"` | 任意精度，支持大整数 |
| 字符串 | `"string"` | 不可变，Unicode 字符序列 |
| 布尔 | `"bool"` | `true` / `false` |
| 空值 | `"nil"` | 表示“无值” |
| 数组 | `"array"` | 可变、有序，可嵌套 |
| 结构体 | `"struct"` | 具名字段的记录类型，字段可变 |
| 结构体类型 | `"struct_type"` | `struct` 声明得到的类型值 |
| 函数 | `"function"` | 用户函数、匿名函数、闭包、内置函数 |

### 3.1 真值规则

只有 `false` 和 `nil` 为假，**其余所有值都为真**，包括 `0`、`""`、空数组 `[]`。

```lyt
if 0 { print("0 也是真") }
if "" { print("空字符串也是真") }
```

### 3.2 相等比较

`==` / `!=` 是**严格且深度**的比较：

- 不同类型不相等：`1 == true` 为 `false`，`0 == false` 为 `false`。
- 数组逐元素递归比较。
- 结构体要求结构体类型名相同且所有字段深度相等。
- 函数、结构体类型按身份比较（不同函数值不相等）。

### 3.3 整数运算

- 只支持整数算术，没有浮点数。
- 整数支持任意精度，不会溢出。
- `/` 为整数除法，**向零截断**：`7 / 2 == 3`，`-7 / 2 == -3`。
- `%` 的符号与被除数相同：`-7 % 3 == -1`，`7 % -3 == 1`。
- 除数为 0 时抛出运行时错误。

### 3.4 运算符重载

| 运算符 | 支持类型 | 结果 |
| --- | --- | --- |
| `+` | `int + int` | 整数和 |
| `+` | `string + string` | 字符串拼接 |
| `+` | `array + array` | 返回拼接后的新数组（不修改原数组） |
| `*` | `int * int` | 整数积 |
| `*` | `string * int` / `int * string` | 字符串重复（次数必须 ≥ 0） |
| `-` `*` `/` `%` | `int` 与 `int` | 整数运算 |
| `<` `<=` `>` `>=` | `int` 与 `int`，或 `string` 与 `string` | 布尔值（字符串按字典序） |
| `==` `!=` | 任意类型 | 布尔值（严格深度比较） |
| `and` `or` | 任意类型 | 短路求值，结果总是 `bool` |
| `not` | 任意类型 | 逻辑非，结果为 `bool` |

逻辑 `and` / `or` 总是返回布尔值：

```lyt
1 and "x"    # => true
nil or 0     # => true（0 为真）
false and f() # f() 不会被调用（短路）
```

## 4. 运算符优先级

从低到高排列：

| 优先级 | 运算符 | 结合性 | 说明 |
| --- | --- | --- | --- |
| 1（最低） | `|>` | 左结合 | 管道：`x |> f` 等价于 `f(x)` |
| 2 | `or` | 左结合 | 短路逻辑或 |
| 3 | `and` | 左结合 | 短路逻辑与 |
| 4 | `not` | 右结合（前缀） | `not a == b` 等价于 `not (a == b)` |
| 5 | `==` `!=` | 左结合 | 相等比较 |
| 6 | `<` `<=` `>` `>=` | 左结合 | 大小比较 |
| 7 | `+` `-` | 左结合 | 加减 / 拼接 |
| 8 | `*` `/` `%` | 左结合 | 乘除取余 |
| 9 | `-`（一元） | 右结合（前缀） | 取负 |
| 10 | `f(...)`、`a[i]`、`a.b` | 左结合 | 调用、下标、字段访问 |
| 11（最高） | 字面量、标识符、`(表达式)`、`[...]`、`fn(...) {...}` | — | 基本表达式 |

赋值 `=` 是语句，不是表达式，不能链式赋值。

## 5. 变量与作用域

```lyt
let PI = 3               # 常量绑定：不能重新赋值
var count = 0            # 可变绑定：可以重新赋值
count = count + 1
```

- `let` 声明的绑定不能被 `=` 重新赋值，否则报运行时错误；但绑定到的数组/结构体内容仍然可以修改。
- `var` 声明的绑定可以重新赋值，也可以修改其引用的数组/结构体。
- 赋值目标可以是变量名、结构体字段（`p.x = 1`）或数组元素（`a[0] = 1`）。
- 每个 `{}` 代码块、函数调用、循环迭代都会创建子作用域；子作用域可以遮蔽（shadow）外层同名变量。
- 赋值会沿作用域链寻找最近的同名可变绑定；若最近的是 `let` 常量则报错。
- 函数、结构体类型的名字也是常量绑定。
- 函数参数是可变绑定，仅在本次函数调用内可见。
- `for` 的循环变量在每次迭代内部重新绑定，不影响外层同名变量。

## 6. 语句

### 6.1 变量声明

```lyt
let name = 表达式
var name = 表达式
```

### 6.2 赋值

```lyt
name = 表达式
struct_var.field = 表达式
array_var[index] = 表达式
array_var[index].field = 表达式
```

字符串不可变，不能 `s[0] = "x"`。

### 6.3 分支语句

```lyt
if 条件 {
    ...
} elif 条件 {
    ...
} else {
    ...
}
```

- 可以有零个或多个 `elif`，以及至多一个 `else`。
- `{` 可以与条件写在同一行，`elif` / `else` 可以另起一行。
- 单个简单语句可以写成一行：`if true { x = 1 }`。

### 6.4 循环语句

```lyt
while 条件 {
    ...
}

for 变量名 in 可迭代对象 {
    ...
}
```

- `for` 的可迭代对象是数组（遍历元素）或字符串（遍历单个字符）；其他类型报运行时错误。
- 循环内可用 `break` 退出当前循环、`continue` 跳过本次迭代剩余部分。
- 内层循环的 `break` 只退出内层循环。
- 在函数内部不能 `break` 到函数外层的循环。

### 6.5 函数定义

```lyt
fn 函数名(参数1, 参数2) {
    ...
    return 表达式
}
```

- 函数可以不写 `return`，此时返回 `nil`。
- 参数个数必须与调用时一致，否则报运行时错误。
- 支持递归与相互引用的函数值；函数名在定义它的作用域中绑定。
- 函数是一等公民，可作为参数、返回值、数组元素。

匿名函数：

```lyt
let double = fn(x) { return x * 2 }
let make_adder = fn(base) {
    return fn(x) { return x + base }
}
```

### 6.6 结构体定义

```lyt
struct Point {
    x: 0,
    y: 0
}
```

- 每个字段写成 `字段名: 默认值表达式`，字段之间用换行或逗号分隔。
- 构造实例时按字段声明顺序传入位置参数，尾部参数可省略而使用默认值：

```lyt
let p1 = Point()        # x = 0, y = 0
let p2 = Point(3)       # x = 3, y = 0
let p3 = Point(3, 4)    # x = 3, y = 4
```

- 默认值表达式在**每次构造实例时**重新求值，因此默认值是数组时会得到互不影响的新数组。
- 传入参数多于字段个数会报运行时错误；不存在“按名字传参”。
- 字段通过 `实例.字段` 读写；访问或赋值不存在的字段会报错。
- 结构体相等：类型名相同且所有字段深度相等。

### 6.7 返回、跳出

```lyt
return 表达式
return
break
continue
```

- `return` 只能在函数内部使用；裸 `return` 返回 `nil`。
- `break` / `continue` 只能在循环内部使用。

## 7. 表达式

### 7.1 数组

```lyt
let a = [1, 2, 3]
let b = [
    "多行",
    "数组",
]
```

- 下标从 0 开始，支持负下标（`-1` 为最后一个元素）。
- 下标必须是整数；越界报运行时错误。
- 用 `push(arr, value)` 追加元素（原地修改并返回该数组），用 `pop(arr)` 弹出末尾元素（空数组报错）。
- `len(arr)` 返回长度。

### 7.2 字符串

```lyt
let s = "hello"
print(s[0])       # h
print(s[-1])      # o
print(len(s))     # 5
print(s + "!")    # hello!
print("ab" * 2)   # abab
```

- 下标访问返回长度为 1 的字符串，支持负下标，越界报错。
- 字符串不可变。

### 7.3 管道运算

```lyt
"LYT" |> len              # 3
5 |> double               # double(5)
[1, 2, 3] |> len          # 3
7 |> (fn(x) { return x * x })   # 49
```

规则：`左表达式 |> 右表达式` 先求值左右两侧，再把右侧得到的可调用值以左侧值作为唯一参数调用。管道优先级最低，因此 `1 + 2 |> double` 相当于 `double(1 + 2)`。

### 7.4 匿名函数表达式

`fn(参数列表) { 语句... }` 可以作为表达式使用，例如：

```lyt
let square = fn(x) { return x * x }
print([1, 2, 3][1] |> square)   # 4
```

## 8. 内置函数

| 函数 | 参数 | 返回值 | 说明 |
| --- | --- | --- | --- |
| `print(...)` | 任意个 | `nil` | 将各参数转成字符串，以单个空格分隔后换行输出。无参数时输出空行 |
| `input(prompt?)` | 0~1 个 | `string` 或 `nil` | 若给出 `prompt` 则先输出提示（不换行）；从标准输入读一行并去掉行尾换行；遇到输入结束（EOF）返回 `nil` |
| `len(x)` | 1 个 | `int` | 数组长度或字符串长度（按 Unicode 字符计数） |
| `typeof(x)` | 1 个 | `string` | 返回类型名字符串，见第 3 节 |
| `str(x)` | 1 个 | `string` | 转为可读字符串（规则同 `print` 的单个参数） |
| `int(x)` | 1 个 | `int` | 整数原样返回；字符串按十进制解析（允许首尾空白和正负号），失败报错 |
| `push(arr, value)` | 2 个 | `arr` | 向数组末尾追加元素，原地修改并返回该数组 |
| `pop(arr)` | 1 个 | 任意值 | 弹出并返回数组末尾元素；空数组报错 |
| `range(...)` | 1~3 个整数 | `array` | `range(n)` 得 `0..n-1`；`range(a, b)` 得 `a..b-1`；`range(a, b, step)` 按步长生成。步长为 0 或参数非整数报错 |
| `assert(cond, msg?)` | 1~2 个 | `nil` | `cond` 为假时抛出运行时错误，消息为 `msg`（默认“断言失败”） |
| `assert_eq(actual, expected, msg?)` | 2~3 个 | `nil` | 用深度相等比较，不等时抛出运行时错误并显示期望值与实际值 |

### 输出格式细节

- `print` 顶层参数：字符串原样输出（不加引号），`nil` 输出 `nil`，布尔输出 `true`/`false`，整数输出十进制。
- 嵌套在数组或结构体里的字符串会加双引号并转义，例如 `["a"]`、`Point(x = 1, y = "a")`。
- 结构体输出格式：`类型名(字段 = 值, 字段 = 值)`。
- 函数值输出：`<fn 名称>`、`<builtin 名称>`；匿名函数名称为 `<匿名函数>`。
- 结构体类型值输出：`<struct 名称>`。

## 9. 错误处理

解释器把错误分为三类，均输出到标准错误，并以退出码 `1` 结束：

| 错误类型 | 前缀 | 示例 |
| --- | --- | --- |
| 词法错误 | `[LYT 词法错误] 第 N 行：...` | 未闭合字符串、非法字符、未知转义 |
| 语法错误 | `[LYT 语法错误] 第 N 行：...` | 缺少 `{`、表达式不完整 |
| 运行时错误 | `[LYT 运行时错误] 第 N 行：...` | 除以 0、类型不匹配、未定义变量、下标越界、断言失败等 |

脚本文件无法读取或命令行参数缺失时退出码为 `2`。

## 10. 形式化语法（EBNF）

```ebnf
program      = { newline } { stmt newline } ;

stmt         = let_stmt | var_stmt | assign_stmt | fn_decl | struct_decl
             | if_stmt | while_stmt | for_stmt
             | "break" | "continue" | return_stmt | expr_stmt ;

let_stmt     = "let" IDENT "=" expr ;
var_stmt     = "var" IDENT "=" expr ;
assign_stmt  = lvalue "=" expr ;
lvalue       = IDENT | postfix "." IDENT | postfix "[" expr "]" ;

fn_decl      = "fn" IDENT "(" [ params ] ")" block ;
params       = IDENT { "," IDENT } [ "," ] ;

struct_decl  = "struct" IDENT "{" { field } "}" ;
field        = IDENT ":" expr [ "," ] ;

if_stmt      = "if" expr block { "elif" expr block } [ "else" block ] ;
while_stmt   = "while" expr block ;
for_stmt     = "for" IDENT "in" expr block ;

return_stmt  = "return" [ expr ] ;
expr_stmt    = expr ;

block        = "{" { newline } { stmt newline } "}" ;

expr         = pipeline ;
pipeline     = or_expr { "|>" or_expr } ;
or_expr      = and_expr { "or" and_expr } ;
and_expr     = not_expr { "and" not_expr } ;
not_expr     = "not" not_expr | equality ;
equality     = comparison { ( "==" | "!=" ) comparison } ;
comparison   = additive { ( "<" | "<=" | ">" | ">=" ) additive } ;
additive     = multiplicative { ( "+" | "-" ) multiplicative } ;
multiplicative = unary { ( "*" | "/" | "%" ) unary } ;
unary        = "-" unary | postfix ;
postfix      = primary { call | index | field } ;
call         = "(" [ expr { "," expr } [ "," ] ] ")" ;
index        = "[" expr "]" ;
field        = "." IDENT ;

primary      = INT | STRING | "true" | "false" | "nil" | IDENT
             | "(" expr ")"
             | "[" [ expr { "," expr } [ "," ] ] "]"
             | "fn" "(" [ params ] ")" block ;
```

> 简化说明：上面的 EBNF 省略了“`()` 与 `[]` 内可任意换行”的词法细节；实际实现中括号内换行不会产生语句分隔符。

## 11. 完整示例

### 11.1 斐波那契与数组

```lyt
fn fib(n) {
    if n < 2 {
        return n
    }
    return fib(n - 1) + fib(n - 2)
}

var seq = []
for i in range(10) {
    push(seq, fib(i))
}
print("前 10 个斐波那契数:", seq)
```

输出：

```
前 10 个斐波那契数: [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
```

### 11.2 结构体与闭包

```lyt
struct Counter {
    name: "counter",
    value: 0
}

fn make_inc(c) {
    return fn() {
        c.value = c.value + 1
        return c.value
    }
}

let c = Counter("demo", 10)
let inc = make_inc(c)
print(c.name, inc(), inc(), c.value)   # demo 11 12 12
```

### 11.3 管道与高阶函数

```lyt
fn double(x) { return x * 2 }
fn add_one(x) { return x + 1 }

print(3 |> double |> add_one)   # 7
let results = []
for x in [1, 2, 3] {
    push(results, x |> double |> add_one)
}
print(results)                  # [3, 5, 7]
```

更多可运行的示例见 `examples/` 目录，完整测试见 `tests/cases/` 目录。

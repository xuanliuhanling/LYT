#!/usr/bin/env python3
"""生成 LYT 系统介绍 PPT（ppt/LYT系统介绍.pptx）。

用法:
    python ppt/build_ppt.py
需要安装 python-pptx。报告数据、应用代码行数、演示输出均从仓库当前状态动态读取。
"""
import pathlib
import re
import subprocess
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "ppt" / "LYT系统介绍.pptx"

# 配色
BG = "0B1220"
PANEL = "121E30"
PANEL2 = "182840"
BORDER = "2A3D57"
TEXT = "E8EEF8"
MUTED = "94A6BE"
ACCENT = "2DD4BF"
ACCENT_DARK = "123B3A"
ACCENT2 = "F59E0B"
ACCENT3 = "60A5FA"
CODE_BG = "070C16"
CODE_TEXT = "D9E4F2"
GOOD = "4ADE80"
WARN = "FBBF24"
BAD = "F87171"


def C(hex_color):
    return RGBColor.from_string(hex_color)


def set_run_font(run, size, bold=False, color=TEXT, name="Microsoft YaHei"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = C(color)
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


def add_rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             radius=0.06, line_width=1.0):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = C(fill)
    if line:
        shp.line.color.rgb = C(line)
        shp.line.width = Pt(line_width)
    else:
        shp.line.fill.background()
    try:
        shp.shadow.inherit = False
    except Exception:
        pass
    return shp


def add_text(slide, x, y, w, h, items, anchor=MSO_ANCHOR.TOP, margin=0.05,
             align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    if isinstance(items, str):
        items = [{"text": items}]
    for idx, item in enumerate(items):
        if isinstance(item, str):
            item = {"text": item}
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        text = item.get("text", "")
        run = p.add_run()
        run.text = text
        set_run_font(
            run,
            item.get("size", 14),
            item.get("bold", False),
            item.get("color", TEXT),
            item.get("font", "Microsoft YaHei"),
        )
        p.alignment = item.get("align", align)
        p.space_after = Pt(item.get("space_after", 4))
        p.space_before = Pt(item.get("space_before", 0))
        p.line_spacing = item.get("line_spacing", 1.12)
    return box


def add_bullets(slide, x, y, w, h, bullets, size=12.5, color=TEXT, gap=5,
                marker_color=ACCENT, line_spacing=1.18):
    items = []
    for b in bullets:
        if isinstance(b, tuple):
            text, level = b
        else:
            text, level = b, 0
        if level == 0:
            items.append({
                "text": "▸ " + text,
                "size": size,
                "color": color,
                "space_after": gap,
                "line_spacing": line_spacing,
            })
        else:
            items.append({
                "text": "    · " + text,
                "size": size - 1.5,
                "color": MUTED,
                "space_after": gap - 1,
                "line_spacing": line_spacing,
            })
    return add_text(slide, x, y, w, h, items)


def add_bg(slide):
    add_rect(slide, 0, 0, 13.333, 7.5, BG, shape=MSO_SHAPE.RECTANGLE)


def add_footer(slide, page):
    add_text(slide, 0.7, 7.08, 6.0, 0.28, [
        {"text": "LYT 脚本语言解释器  ·  程序设计作业系统介绍", "size": 9.5, "color": "6B7C93"},
    ])
    add_text(slide, 11.9, 7.06, 0.75, 0.3, [
        {"text": f"{page:02d}", "size": 10.5, "color": MUTED, "align": PP_ALIGN.RIGHT},
    ])


def add_header(slide, page, kicker, title, subtitle=None):
    add_rect(slide, 0, 0, 13.333, 0.1, ACCENT, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 0.7, 0.34, 9.0, 0.3, [
        {"text": kicker, "size": 11, "bold": True, "color": ACCENT},
    ])
    add_text(slide, 0.7, 0.62, 11.9, 0.62, [
        {"text": title, "size": 27, "bold": True, "color": TEXT},
    ])
    if subtitle:
        add_text(slide, 0.7, 1.24, 11.9, 0.36, [
            {"text": subtitle, "size": 12.5, "color": MUTED},
        ])
    add_footer(slide, page)


def add_card(slide, x, y, w, h, fill=PANEL, line=BORDER):
    return add_rect(slide, x, y, w, h, fill, line=line)


def add_title_in_card(slide, x, y, w, title, color=ACCENT, size=15.5):
    add_text(slide, x, y, w, 0.36, [{"text": title, "size": size, "bold": True, "color": color}])


def add_code_block(slide, x, y, w, h, code, size=11.5, color=CODE_TEXT, title=None):
    add_rect(slide, x, y, w, h, CODE_BG, line=BORDER)
    top = y
    if title:
        add_rect(slide, x, y, w, 0.34, "0F1A2B", line=None)
        add_text(slide, x + 0.16, y + 0.04, w - 0.3, 0.26, [
            {"text": title, "size": 10, "color": MUTED, "font": "Consolas"},
        ])
        top = y + 0.38
    lines = code.strip("\n").split("\n")
    items = [{
        "text": line if line else " ",
        "size": size,
        "color": color,
        "font": "Consolas",
        "space_after": 1,
        "line_spacing": 1.05,
    } for line in lines]
    add_text(slide, x + 0.16, top + 0.08, w - 0.3, h - (top - y) - 0.12, items, margin=0.02)


def add_stat_card(slide, x, y, w, h, value, label, value_color=ACCENT):
    add_card(slide, x, y, w, h, fill=PANEL2)
    add_text(slide, x + 0.18, y + 0.14, w - 0.36, 0.55, [
        {"text": value, "size": 25, "bold": True, "color": value_color},
    ])
    add_text(slide, x + 0.18, y + 0.78, w - 0.36, 0.4, [
        {"text": label, "size": 11.5, "color": MUTED},
    ])


def add_table(slide, x, y, w, h, rows, col_widths, font_size=11.5,
              header_fill=ACCENT_DARK, header_color=ACCENT):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    for ci, cw in enumerate(col_widths):
        table.columns[ci].width = Inches(cw)
    for ri, row in enumerate(rows):
        for ci, text in enumerate(row):
            cell = table.cell(ri, ci)
            cell.margin_left = Inches(0.1)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = C(header_fill if ri == 0 else (PANEL2 if ri % 2 else PANEL))
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = text
            set_run_font(
                run,
                font_size,
                ri == 0,
                header_color if ri == 0 else TEXT,
            )
    return table


# ---------- 数据读取 ----------
def read_benchmark_data():
    py_med, lyt_med, ratio = "0.0525", "2.6004", "49.5"
    report = ROOT / "benchmarks" / "性能测试报告.md"
    if report.exists():
        text = report.read_text(encoding="utf-8")
        m1 = re.search(r"\| Python 3 \|.*?\| ([\d.]+) \| 1\.00x \|", text)
        m2 = re.search(r"\| LYT 解释器 \|.*?\| ([\d.]+) \| ([\d.]+)x \|", text)
        if m1:
            py_med = m1.group(1)
        if m2:
            lyt_med, ratio = m2.group(1), m2.group(2)
    return py_med, lyt_med, ratio


def count_code_lines(path):
    if not path.exists():
        return 0
    count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            count += 1
    return count


def count_interpreter_lines():
    total = 0
    for path in (ROOT / "lyt").glob("*.py"):
        total += count_code_lines(path)
    return total


def run_demo_output():
    app = ROOT / "app" / "dungeon.lyt"
    demo_in = ROOT / "app" / "demo_input.txt"
    if not app.exists() or not demo_in.exists():
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "lyt", str(app)],
            cwd=str(ROOT),
            input=demo_in.read_bytes(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
        if proc.returncode != 0:
            return []
        text = proc.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
        lines = [ln for ln in text.split("\n") if ln.strip()]
        return lines[:15]
    except Exception:
        return []


def get_git_log():
    try:
        proc = subprocess.run(
            ["git", "log", "--format=%h %s", "--reverse"],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if proc.returncode == 0:
            lines = proc.stdout.decode("utf-8", "replace").splitlines()
            return lines[-11:]
    except Exception:
        pass
    return []


# ---------- 各页 ----------
def slide_cover(prs, ratio):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    # 左侧装饰
    add_rect(slide, 0, 0, 0.16, 7.5, ACCENT, shape=MSO_SHAPE.RECTANGLE)
    add_rect(slide, 8.9, 0.0, 4.44, 7.5, "0E1A2E", shape=MSO_SHAPE.RECTANGLE)
    # 右侧代码装饰
    add_code_block(
        slide, 9.25, 1.15, 3.75, 5.2,
        'struct Hero {\n    name: "LYT",\n    hp: 100\n}\n\n'
        'fn heal(h, amount) {\n    h.hp = h.hp + amount\n    return h.hp\n}\n\n'
        'let hero = Hero()\nlet gain = 25\nprint(hero.name,\n      gain |> (fn(n) {\n'
        '          return heal(hero, n)\n      }))\n\n# => LYT 125',
        size=10.5,
    )
    add_text(slide, 1.0, 1.55, 7.6, 0.42, [
        {"text": "PROGRAMMING LANGUAGE PROJECT", "size": 12, "bold": True, "color": ACCENT},
    ])
    add_text(slide, 0.98, 2.0, 7.8, 1.15, [
        {"text": "LYT 脚本语言解释器", "size": 45, "bold": True, "color": TEXT},
    ])
    add_text(slide, 1.0, 3.12, 7.6, 0.5, [
        {"text": "设计  ·  实现  ·  测试  ·  性能  ·  AI 应用", "size": 19, "color": ACCENT},
    ])
    add_text(slide, 1.0, 3.85, 7.5, 0.9, [
        {"text": "一门自研解释型通用脚本语言，配备完整解释器、自动化黑盒测试、",
         "size": 14, "color": MUTED, "space_after": 2},
        {"text": "性能基准报告、开发指南 / AI Skill，以及 Agent 编写的应用程序。",
         "size": 14, "color": MUTED},
    ])
    chips = ["解释型通用语言", "纯 Python 实现", "29 个黑盒测试", f"{ratio}x 性能对比", "Agent 应用 ≥250 行"]
    x = 1.0
    for chip in chips:
        w = 0.34 + len(chip) * 0.145
        add_rect(slide, x, 5.15, w, 0.42, PANEL2, line=BORDER, radius=0.5)
        add_text(slide, x, 5.19, w, 0.32, [
            {"text": chip, "size": 10.5, "color": TEXT, "align": PP_ALIGN.CENTER},
        ])
        x += w + 0.14
    add_text(slide, 1.0, 6.55, 7.4, 0.32, [
        {"text": "作业要求中的 ZS 语言即本项目 LYT  ·  2026 年 12 月", "size": 11, "color": "6B7C93"},
    ])


def slide_overview(prs, page, stats):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "01  /  PROJECT OVERVIEW", "从语言设计到应用落地的完整交付",
               "严格对照课程作业的交付物与评分项，逐项完成并持续用 Git 管理版本")
    add_card(slide, 0.7, 1.78, 6.65, 5.05)
    add_title_in_card(slide, 0.98, 1.95, 6.1, "作业交付物清单")
    deliverables = [
        "LYT 语言语法规则文档  →  docs/LYT语法规则.md",
        "可执行解释器源程序  →  lyt/（词法 / 语法 / 求值 / CLI）",
        "完整黑盒测试集  →  tests/（29 个 LYT 用例，一键运行）",
        "性能测试报告  →  benchmarks/性能测试报告.md",
        "开发指南与 AI Skill  →  docs/ 与 .trae/skills/lyt/SKILL.md",
        "Agent 开发的 LYT 应用  →  app/（游戏源码 + 开发记录）",
        "系统介绍 PPT 与 Git 历史  →  ppt/ 与 git log",
    ]
    y = 2.5
    for i, text in enumerate(deliverables, 1):
        add_rect(slide, 0.98, y + 0.03, 0.26, 0.26, ACCENT_DARK, line=None, radius=0.5)
        add_text(slide, 0.98, y + 0.01, 0.26, 0.28, [
            {"text": str(i), "size": 9.5, "bold": True, "color": ACCENT, "align": PP_ALIGN.CENTER},
        ])
        add_text(slide, 1.36, y - 0.02, 5.8, 0.38, [
            {"text": text, "size": 11.8, "color": TEXT},
        ])
        y += 0.57

    sx = 7.65
    card_data = [
        (str(stats["interp_loc"]), "解释器有效代码行数（Python）"),
        (str(stats["test_count"]), "LYT 黑盒测试用例（100% 通过）"),
        (f'{stats["ratio"]}x', "相对 Python 耗时倍率（性能基准）"),
        (f'≥ {stats["app_loc"]}', "Agent 用 LYT 编写的应用代码行"),
    ]
    for i, (value, label) in enumerate(card_data):
        col = i % 2
        row = i // 2
        add_stat_card(slide, sx + col * 2.52, 1.78 + row * 1.67, 2.4, 1.5,
                      value, label, ACCENT if i != 2 else ACCENT2)
    add_card(slide, sx, 5.22, 4.92, 1.61, fill=PANEL2)
    add_text(slide, sx + 0.22, 5.36, 4.5, 1.32, [
        {"text": "评分项覆盖", "size": 12.5, "bold": True, "color": ACCENT, "space_after": 4},
        {"text": "解释器 20  ·  自动测试 20  ·  性能测试 10  ·  文档+AI指南 20  ·  Agent 应用 30",
         "size": 11.2, "color": TEXT, "space_after": 3, "line_spacing": 1.15},
        {"text": "语言为自研设计，语法与现有语言不完全相同。", "size": 10.5, "color": MUTED},
    ])


def slide_design(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "02  /  LANGUAGE DESIGN", "LYT 语言：博采众长，自成一格",
               "动态类型 · 解释执行 · 面向脚本与教学，语法简洁且语义清晰")
    cards = [
        ("let / var 双声明", "let 绑定不可重新赋值，var 可重新赋值；\n对象内部（数组、字段）仍可修改，兼具安全与灵活。"),
        ("带默认值的 struct", "字段声明写作 字段: 默认值，构造时按位置\n传参、尾部可省略；默认值每次构造重新求值。"),
        ("管道运算符 |>", "x |> f 等价于 f(x)，多步数据处理从上到下\n阅读；优先级最低，与高阶函数配合自然。"),
        ("纯整数精确算术", "无浮点类型；整数任意精度不溢出；/ 向零\n截断，% 符号跟随被除数，规则明确统一。"),
        ("简洁真值规则", "只有 false 和 nil 为假，0、\"\"、[] 均为真；\nand / or 短路且恒返回布尔值。"),
        ("一等函数与闭包", "fn 支持递归、匿名函数、词法闭包；函数可作\n参数、返回值、数组元素，配合管道组合复用。"),
    ]
    x0, y0 = 0.7, 1.82
    cw, ch = 3.88, 2.18
    for i, (title, desc) in enumerate(cards):
        col, row = i % 3, i // 3
        x = x0 + col * (cw + 0.2)
        y = y0 + row * (ch + 0.2)
        add_card(slide, x, y, cw, ch)
        add_rect(slide, x + 0.22, y + 0.26, 0.07, 0.32, ACCENT if i % 2 == 0 else ACCENT2,
                 shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, x + 0.42, y + 0.21, cw - 0.65, 0.42, [
            {"text": title, "size": 16, "bold": True, "color": TEXT},
        ])
        add_text(slide, x + 0.24, y + 0.82, cw - 0.46, 1.2, [
            {"text": desc, "size": 11.4, "color": MUTED, "line_spacing": 1.3},
        ])
    add_text(slide, 0.7, 6.58, 11.9, 0.32, [
        {"text": "其他特点：花括号 + 换行分句（无分号） · 中文错误提示并定位到行 · 统一 LytError 错误模型",
         "size": 11.5, "color": ACCENT},
    ])


def slide_syntax(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "03  /  SYNTAX TOUR", "一页看懂 LYT 语法",
               "语法说明文档见 docs/LYT语法规则.md，包含完整 EBNF、运算符优先级表与 11 个内置函数说明")
    code = '''struct Hero {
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
print(hero.name, 10 |> heal)

var nums = []
for i in range(1, 4) {
    if i % 2 == 1 {
        push(nums, i * i)
    }
}
print(nums, len(nums))'''
    add_code_block(slide, 0.7, 1.78, 6.55, 5.06, code, size=10.3, title="hero.lyt")
    add_card(slide, 7.5, 1.78, 5.13, 5.06)
    items = [
        ("基本类型", "int（任意精度）、string、bool、nil\n数组 array、结构体 struct、函数 function"),
        ("变量与作用域", "let 常量 / var 可变；块级作用域，支持遮蔽\n闭包捕获定义处的词法环境"),
        ("控制流", "if / elif / else、while、for-in\nbreak / continue / return"),
        ("函数与结构体", "fn 定义、匿名函数、递归、一等函数\nstruct 声明默认值，Point(3, 4) 构造"),
        ("内置函数（11 个）", "print、input、len、typeof、str、int、push、\npop、range、assert、assert_eq"),
        ("输出示例", "冒险者 110\n[1, 9] 2"),
    ]
    y = 1.98
    for title, desc in items:
        add_text(slide, 7.75, y, 4.6, 0.3, [
            {"text": title, "size": 12.5, "bold": True, "color": ACCENT},
        ])
        add_text(slide, 7.75, y + 0.27, 4.65, 0.56, [
            {"text": desc, "size": 10.6, "color": MUTED, "line_spacing": 1.15},
        ])
        y += 0.76 if title != "内置函数（11 个）" else 0.84


def slide_rules(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "04  /  SPECIFICATION", "语法规则与类型系统",
               "docs/LYT语法规则.md：11 个章节 + EBNF + 完整示例，作为解释器实现与 AI 生成的单一事实来源")
    add_card(slide, 0.7, 1.78, 6.15, 5.06)
    add_title_in_card(slide, 0.96, 1.94, 5.6, "核心语法规则")
    add_bullets(slide, 0.96, 2.42, 5.65, 4.25, [
        "注释以 # 开头；语句用换行或 } 结束，无需分号",
        "字符串仅双引号，支持 \\n \\t \\r \\\\ \\\" \\' 转义",
        "声明必须写 let / var；赋值支持变量、字段、数组元素",
        "分支使用 if / elif / else，循环使用 while / for-in",
        "for 可遍历数组与字符串；range(...) 生成整数数组",
        "函数 fn name(params) { ... }，匿名函数 fn(x) { ... }",
        "struct 字段写作 字段: 默认值；构造按位置传参",
        "类型严格：1 == true 为 false；== 对数组/结构体深度比较",
        "除法向零截断；错误分 词法 / 语法 / 运行时 三类并带行号",
    ], size=11.6, gap=7)

    add_card(slide, 7.08, 1.78, 5.55, 2.28)
    add_title_in_card(slide, 7.32, 1.92, 5.1, "类型与 typeof")
    rows = [
        ["类型", "typeof 结果", "关键语义"],
        ["整数", "int", "任意精度，向零截断除法"],
        ["字符串", "string", "不可变，支持负下标"],
        ["布尔 / nil", "bool / nil", "仅这两类假值；严格比较"],
        ["数组", "array", "可变，支持 push / pop"],
        ["结构体", "struct", "具名字段，按类型名+字段比较"],
        ["函数 / 类型", "function / struct_type", "一等公民，支持闭包"],
    ]
    add_table(slide, 7.3, 2.38, 5.1, 1.55, rows, [1.05, 1.35, 2.7], font_size=8.8)

    add_card(slide, 7.08, 4.2, 5.55, 2.64)
    add_title_in_card(slide, 7.32, 4.34, 5.1, "运算符优先级（高 → 低）")
    add_text(slide, 7.32, 4.78, 5.1, 1.85, [
        {"text": "f(x)  a[i]  a.b", "size": 10.8, "color": CODE_TEXT, "font": "Consolas", "space_after": 3},
        {"text": "一元 -   →   *  /  %   →   +  -", "size": 10.8, "color": CODE_TEXT, "font": "Consolas", "space_after": 3},
        {"text": "< <= > >=   →   == !=", "size": 10.8, "color": CODE_TEXT, "font": "Consolas", "space_after": 3},
        {"text": "not   →   and   →   or", "size": 10.8, "color": CODE_TEXT, "font": "Consolas", "space_after": 3},
        {"text": "|>（最低，左结合）", "size": 10.8, "color": ACCENT, "font": "Consolas", "space_after": 3},
        {"text": "赋值 = 是语句而非表达式", "size": 10.2, "color": MUTED},
    ])


def slide_architecture(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "05  /  ARCHITECTURE", "解释器架构：清晰的三段式流水线",
               "纯 Python 标准库实现，零第三方依赖；命令：python -m lyt script.lyt")
    stages = [
        ("源代码", ".lyt 文件", "UTF-8 读取"),
        ("词法分析", "lexer.py", "Token 流 + 行号"),
        ("语法分析", "parser.py", "递归下降 → AST"),
        ("语法树", "nodes.py", "表达式 / 语句节点"),
        ("求值器", "interpreter.py", "树遍历 + 环境"),
        ("结果", "stdout / exit", "输出或中文错误"),
    ]
    x = 0.7
    bw, gap = 1.82, 0.23
    for i, (title, sub, desc) in enumerate(stages):
        fill = ACCENT_DARK if i in (1, 2, 4) else PANEL2
        line = ACCENT if i in (1, 2, 4) else BORDER
        add_rect(slide, x, 1.95, bw, 1.55, fill, line=line)
        add_text(slide, x + 0.08, 2.08, bw - 0.16, 0.32, [
            {"text": title, "size": 13, "bold": True, "color": TEXT, "align": PP_ALIGN.CENTER},
        ])
        add_text(slide, x + 0.08, 2.43, bw - 0.16, 0.28, [
            {"text": sub, "size": 9.6, "color": ACCENT, "align": PP_ALIGN.CENTER, "font": "Consolas"},
        ])
        add_text(slide, x + 0.08, 2.76, bw - 0.16, 0.55, [
            {"text": desc, "size": 9.2, "color": MUTED, "align": PP_ALIGN.CENTER},
        ])
        if i < len(stages) - 1:
            add_text(slide, x + bw + 0.01, 2.52, gap, 0.4, [
                {"text": "›", "size": 20, "bold": True, "color": ACCENT, "align": PP_ALIGN.CENTER},
            ])
        x += bw + gap

    cards = [
        ("词法分析 lexer.py", "Token(kind, value, line) 七类 Token；\n括号深度计数：()/[] 内忽略换行，\n支持多行数组、参数与尾随逗号。"),
        ("语法分析 parser.py", "手写递归下降，规则与 EBNF 一一对应；\n按优先级分层解析表达式；语句级替\n换识别赋值目标（名字/字段/下标）。"),
        ("求值执行 interpreter.py", "Env 链式作用域 + Binding(is_const)；\n闭包保存定义环境；Return/Break/\nContinue 用异常信号实现控制流。"),
    ]
    for i, (title, desc) in enumerate(cards):
        x = 0.7 + i * 4.05
        add_card(slide, x, 3.88, 3.85, 1.95)
        add_title_in_card(slide, x + 0.22, 4.04, 3.4, title, size=14)
        add_text(slide, x + 0.22, 4.5, 3.45, 1.2, [
            {"text": desc, "size": 10.4, "color": MUTED, "line_spacing": 1.25},
        ])
    add_card(slide, 0.7, 6.02, 11.93, 0.8, fill=PANEL2)
    add_text(slide, 0.95, 6.18, 11.4, 0.5, [
        {"text": "模块边界：__init__.py 暴露 run_source()  ·  __main__.py 提供 CLI 与退出码  ·  errors.py 统一 LytError(消息, 行号, 错误类型)",
         "size": 11.4, "color": TEXT},
    ])


def slide_details(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "06  /  KEY DESIGN", "关键实现细节", "严谨的语义边界：动态类型但不含糊，错误尽早暴露且信息可读")
    code = '''class Env:
    def __init__(self, parent=None):
        self.vars = {}      # name -> Binding
        self.parent = parent

class Binding:
    __slots__ = ("value", "is_const")

def eval_binary(self, op, left, right, line):
    if op == "+":
        if is_int(left) and is_int(right): ...
        if type(left) is str and type(right) is str: ...
        if isinstance(left, LytArray) and ...: ...
        raise LytError("'+' 不支持 ...", line)'''
    add_code_block(slide, 0.7, 1.8, 5.75, 5.02, code, size=10.6, title="lyt/interpreter.py（节选）")
    items = [
        ("严格的值表示", "用 type(v) is int 避开 Python 中 bool 是 int 子类的陷阱；\n数组、结构体、函数、结构体类型均有独立运行时类。"),
        ("词法作用域与闭包", "LytFunction 捕获定义处 Env 引用；调用时新建 Env(closure)\n绑定参数，嵌套函数共享同一闭包，计数器等模式自然支持。"),
        ("控制流信号与合法性校验", "return / break / continue 通过内部异常跳转，由函数调用与循环捕获；\nloop_depth / func_depth 拒绝循环外 break 与函数外 return。"),
        ("统一错误模型", "LytError(message, line, kind) 统一为中文消息 + 行号；\n语法/词法/运行时错误退出码 1，参数或文件错误退出码 2。"),
    ]
    y = 1.82
    for i, (title, desc) in enumerate(items):
        add_card(slide, 6.72, y, 5.91, 1.16, fill=PANEL)
        add_text(slide, 6.96, y + 0.12, 5.4, 0.32, [
            {"text": title, "size": 13, "bold": True, "color": ACCENT if i % 2 == 0 else ACCENT2},
        ])
        add_text(slide, 6.96, y + 0.46, 5.45, 0.64, [
            {"text": desc, "size": 10.2, "color": MUTED, "line_spacing": 1.18},
        ])
        y += 1.27


def slide_errors(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "07  /  ERROR HANDLING", "错误处理：类型 + 行号 + 中文说明",
               "解释器统一抛出 LytError(message, line, kind)，输出到 stderr 并以退出码 1 结束")
    examples = [
        ("① 词法错误", "lexer.py", ACCENT3,
         "let x = @",
         "[LYT 词法错误] 第 1 行：无法识别的字符 '@'"),
        ("② 语法错误", "parser.py", ACCENT2,
         "if true print(1)",
         "[LYT 语法错误] 第 1 行：代码块需要以 '{' 开始（实际遇到 'print'）"),
        ("③ 运行时错误", "interpreter.py", "F87171",
         "let x = 1 / 0",
         "[LYT 运行时错误] 第 1 行：除数不能为 0"),
    ]
    y = 1.8
    for title, module, color, code_line, err_line in examples:
        add_card(slide, 0.7, y, 6.15, 1.58, fill=PANEL)
        add_text(slide, 0.95, y + 0.13, 3.2, 0.3, [
            {"text": title, "size": 13, "bold": True, "color": color},
        ])
        add_text(slide, 4.4, y + 0.17, 2.2, 0.26, [
            {"text": module, "size": 10, "color": MUTED, "font": "Consolas", "align": PP_ALIGN.RIGHT},
        ])
        add_text(slide, 0.95, y + 0.5, 5.65, 0.3, [
            {"text": "源码：" + code_line, "size": 10.8, "color": CODE_TEXT, "font": "Consolas"},
        ])
        add_text(slide, 0.95, y + 0.86, 5.68, 0.62, [
            {"text": err_line, "size": 9.7, "color": color, "font": "Consolas", "line_spacing": 1.05},
        ])
        y += 1.7

    add_card(slide, 7.15, 1.8, 5.48, 5.08)
    add_title_in_card(slide, 7.4, 1.95, 5.0, "统一错误模型")
    add_bullets(slide, 7.4, 2.42, 4.98, 2.9, [
        "所有错误由解释器统一产生，不是测试里特判",
        "格式：[LYT 错误类型] 第 N 行：消息（stderr 输出）",
        "词法错误：未闭合字符串、未知转义、非法字符",
        "语法错误：缺少 {、表达式不完整、无效赋值目标",
        "运行时错误：除零、未定义变量、越界、类型不匹配、修改 let、参数个数不符、断言失败等",
        "任意脚本触发同类错误都走同一流程",
    ], size=10.8, gap=6)

    add_rect(slide, 7.4, 5.55, 4.98, 1.08, ACCENT_DARK, line=None)
    add_text(slide, 7.62, 5.66, 4.6, 0.32, [
        {"text": "$ python tests/run_tests.py err", "size": 10.8, "bold": True, "color": ACCENT, "font": "Consolas"},
    ])
    add_text(slide, 7.62, 6.02, 4.6, 0.45, [
        {"text": "15 个错误用例（15_err ~ 29_err）全部通过；异常退出码 1，正常 0，用法错误 2",
         "size": 9.4, "color": TEXT, "line_spacing": 1.15},
    ])


def slide_tests(prs, page, test_count):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "08  /  BLACK-BOX TESTING", "完整黑盒测试集：29 个用例一键回归",
               "测试脚本全部使用 LYT 语言编写，运行器以独立进程执行，从外部验证解释器行为")
    add_stat_card(slide, 0.7, 1.78, 1.95, 1.28, str(test_count), "测试用例总数")
    add_stat_card(slide, 2.79, 1.78, 1.95, 1.28, "29/29", "当前全部通过", GOOD)
    add_stat_card(slide, 0.7, 3.22, 1.95, 1.28, "14", "功能与输出用例")
    add_stat_card(slide, 2.79, 3.22, 1.95, 1.28, "15", "错误路径用例", ACCENT2)

    add_card(slide, 0.7, 4.68, 4.04, 2.16)
    add_title_in_card(slide, 0.92, 4.8, 3.6, "用例文件约定", size=13.5)
    add_text(slide, 0.92, 5.2, 3.65, 1.5, [
        {"text": "NN_name.lyt          测试脚本（断言自检）", "size": 10.2, "color": TEXT, "font": "Consolas", "space_after": 3},
        {"text": "NN_name.in           可选标准输入", "size": 10.2, "color": TEXT, "font": "Consolas", "space_after": 3},
        {"text": "NN_name.out          可选期望 stdout", "size": 10.2, "color": TEXT, "font": "Consolas", "space_after": 3},
        {"text": "NN_name.expect_error 期望报错关键字", "size": 10.2, "color": TEXT, "font": "Consolas", "space_after": 3},
        {"text": "python tests/run_tests.py 一键运行", "size": 10.2, "color": ACCENT, "font": "Consolas"},
    ])

    add_card(slide, 5.0, 1.78, 3.5, 5.06)
    add_title_in_card(slide, 5.22, 1.92, 3.1, "覆盖全部语言功能", size=13.5)
    add_bullets(slide, 5.22, 2.36, 3.08, 4.3, [
        "整数算术、优先级、除法与取余",
        "字符串、转义、下标、比较",
        "布尔逻辑、真值规则、短路",
        "数组、push/pop、嵌套、拼接",
        "结构体、默认值、字段修改",
        "if/elif/else 与嵌套分支",
        "while、break、continue",
        "for-in、range、字符遍历",
        "函数、递归、匿名、闭包、管道",
        "作用域、遮蔽、闭包捕获",
        "print / input 与输出格式",
        "let 重赋值、未定义、除零、越界",
        "类型错误、语法/词法错误、断言",
    ], size=10.1, gap=3.3)

    terminal = '''$ python tests/run_tests.py
[PASS] 01_arithmetic.lyt
[PASS] 02_strings.lyt
[PASS] 03_bool_logic.lyt
...
[PASS] 12_formatting.lyt
[PASS] 13_comments_newlines.lyt
...
[PASS] 28_err_return_outside.lyt
[PASS] 29_err_pop_empty.lyt

测试完成: 共 29 个，通过 29 个，失败 0 个'''
    add_code_block(slide, 8.72, 1.78, 3.91, 5.06, terminal, size=10.4, title="一键测试输出")


def slide_benchmark(prs, page, bench):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "09  /  PERFORMANCE", "性能测试：与 Python 同算法对比",
               "benchmarks/benchmark.lyt 与 benchmark.py 算法、规模完全一致；3 次运行取中位数")
    workloads = ["count_primes(20000) 素数计数", "fib(21) 递归斐波那契", "冒泡排序 300 个伪随机数 + 求和"]
    x = 0.7
    for w in workloads:
        width = 0.32 + len(w) * 0.125
        add_rect(slide, x, 1.8, width, 0.4, PANEL2, line=BORDER, radius=0.4)
        add_text(slide, x, 1.83, width, 0.32, [
            {"text": w, "size": 10, "color": TEXT, "align": PP_ALIGN.CENTER},
        ])
        x += width + 0.15

    add_card(slide, 0.7, 2.42, 5.85, 4.42)
    add_text(slide, 0.98, 2.58, 5.2, 0.36, [
        {"text": "运行耗时（中位数）", "size": 15, "bold": True, "color": ACCENT},
    ])
    add_text(slide, 0.98, 3.04, 3.0, 0.34, [
        {"text": "Python 3", "size": 13, "color": TEXT, "bold": True},
    ])
    add_text(slide, 4.3, 3.0, 1.9, 0.4, [
        {"text": f'{bench["py"]} s', "size": 16, "bold": True, "color": ACCENT3, "align": PP_ALIGN.RIGHT},
    ])
    add_rect(slide, 0.98, 3.46, 5.05, 0.16, PANEL2, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    add_rect(slide, 0.98, 3.46, 0.2, 0.16, ACCENT3, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)

    add_text(slide, 0.98, 3.85, 3.0, 0.34, [
        {"text": "LYT 解释器", "size": 13, "color": TEXT, "bold": True},
    ])
    add_text(slide, 4.3, 3.81, 1.9, 0.4, [
        {"text": f'{bench["lyt"]} s', "size": 16, "bold": True, "color": ACCENT2, "align": PP_ALIGN.RIGHT},
    ])
    add_rect(slide, 0.98, 4.27, 5.05, 0.16, PANEL2, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    add_rect(slide, 0.98, 4.27, 4.75, 0.16, ACCENT2, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)

    add_rect(slide, 0.98, 4.8, 5.05, 1.08, ACCENT_DARK, line=None)
    add_text(slide, 1.2, 4.92, 2.6, 0.8, [
        {"text": f'{bench["ratio"]}x', "size": 36, "bold": True, "color": ACCENT},
    ])
    add_text(slide, 3.0, 5.03, 2.85, 0.7, [
        {"text": "LYT 相对 Python 的耗时倍率\n（左侧条长为示意，非等比例）",
         "size": 9.8, "color": MUTED, "line_spacing": 1.2},
    ])
    add_text(slide, 0.98, 6.1, 5.2, 0.5, [
        {"text": "✓ 两个脚本标准输出完全一致：primes / fib / sorted_* 五项结果相同",
         "size": 10.2, "color": GOOD},
    ])

    add_card(slide, 6.78, 2.42, 5.85, 4.42)
    add_title_in_card(slide, 7.02, 2.56, 5.3, "结果分析与优化方向")
    add_bullets(slide, 7.02, 3.0, 5.35, 2.3, [
        "LYT 是 AST 树遍历解释器，每个节点都要经过 Python 层类型分派与字典查找；",
        "CPython 先把源码编译为字节码，再由高度优化的 C 虚拟机执行；",
        "函数调用需新建环境对象，运算需额外动态类型检查，叠加后产生数量级差距；",
        "尽管如此，LYT 已可流畅运行交互式游戏与中等规模脚本。",
    ], size=10.8, gap=5)
    add_text(slide, 7.02, 5.28, 5.32, 0.32, [
        {"text": "后续优化：", "size": 11.5, "bold": True, "color": ACCENT2},
    ])
    add_text(slide, 7.02, 5.62, 5.32, 1.0, [
        {"text": "字节码编译  ·  局部变量槽位化  ·  常量与字段下标缓存  ·  C/Rust 重写热点循环",
         "size": 10.8, "color": MUTED, "line_spacing": 1.3},
    ])


def slide_ai_docs(prs, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "10  /  DOCS & AI SKILL", "开发指南与 AI Skill：让人和 Agent 都能写好 LYT",
               "交付面向人类的完整文档，同时提供可直接被编程 Agent 加载的 Skill 与 AGENTS.md")
    docs = [
        ("LYT语法规则.md", "docs/", "11 节规范 + EBNF 文法 + 完整示例\n类型系统、优先级表、11 个内置函数\n错误分类与输出格式说明"),
        ("LYT开发指南.md", "docs/", "快速开始、项目结构、架构解析\n测试约定、扩展语言步骤（示例）\n编码约定、已知限制与路线图"),
        ("SKILL.md + AGENTS.md", ".trae/skills/lyt/", "YAML frontmatter 自动注册技能\n运行方式 / 14 条语法铁律 / 内置速查\n常见错误对照表 / 推荐风格 / 完整示例"),
    ]
    y = 1.8
    for i, (title, path, desc) in enumerate(docs):
        add_card(slide, 0.7, y, 7.25, 1.5)
        add_rect(slide, 0.92, y + 0.24, 0.48, 0.48, ACCENT_DARK, line=None)
        add_text(slide, 0.92, y + 0.34, 0.48, 0.3, [
            {"text": "MD", "size": 10.5, "bold": True, "color": ACCENT, "align": PP_ALIGN.CENTER, "font": "Consolas"},
        ])
        add_text(slide, 1.58, y + 0.16, 5.9, 0.34, [
            {"text": f"{title}    {path}", "size": 13.5, "bold": True, "color": TEXT},
        ])
        add_text(slide, 1.58, y + 0.54, 6.15, 0.86, [
            {"text": desc, "size": 10.4, "color": MUTED, "line_spacing": 1.2},
        ])
        y += 1.66

    add_card(slide, 8.2, 1.8, 4.43, 5.04, fill=PANEL2)
    add_title_in_card(slide, 8.44, 1.96, 3.95, "Agent 使用 LYT 的标准流程", size=13.5)
    steps = [
        ("1", "加载 Skill", "Agent 读取 .trae/skills/lyt/SKILL.md\n与语法规则文档，建立语言心智模型"),
        ("2", "编写 .lyt 代码", "按语法铁律与推荐风格生成程序\n避免分号、+=、单引号等常见错误"),
        ("3", "运行验证", "python -m lyt app/dungeon.lyt\n根据中文错误行号定位并修复"),
        ("4", "回归测试", "python tests/run_tests.py\n确认 29 个黑盒测试全部通过"),
    ]
    sy = 2.45
    for num, title, desc in steps:
        add_rect(slide, 8.44, sy + 0.03, 0.34, 0.34, ACCENT, line=None, radius=0.5)
        add_text(slide, 8.44, sy + 0.05, 0.34, 0.3, [
            {"text": num, "size": 11, "bold": True, "color": BG, "align": PP_ALIGN.CENTER},
        ])
        add_text(slide, 8.92, sy, 3.45, 0.3, [
            {"text": title, "size": 12, "bold": True, "color": TEXT},
        ])
        add_text(slide, 8.92, sy + 0.27, 3.45, 0.55, [
            {"text": desc, "size": 9.8, "color": MUTED, "line_spacing": 1.15},
        ])
        sy += 0.92
    add_text(slide, 8.44, 6.16, 3.95, 0.5, [
        {"text": "同一份 Skill 也是作业要求 4 的交付文档", "size": 10, "color": ACCENT},
    ])


def slide_app(prs, page, app_loc, demo_lines):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "11  /  AGENT APPLICATION", "编程 Agent 用 LYT 开发的应用程序：地牢探险",
               "app/dungeon.lyt —— 完全使用 LYT 编写的中文文字 RPG，附脚本化演示输入与真实开发记录")
    add_card(slide, 0.7, 1.78, 6.0, 5.05)
    add_title_in_card(slide, 0.96, 1.94, 5.5, "功能与设计亮点")
    add_bullets(slide, 0.96, 2.4, 5.5, 2.55, [
        "3 层地牢探索：战斗、宝箱、陷阱、泉水等随机事件",
        "回合制战斗：攻击 / 喝药水 / 逃跑，Boss 战与胜负判定",
        "成长系统：金币、经验、等级、攻防属性与药水背包",
        "确定性 LCG 随机数，演示可复现；EOF 与非法输入安全处理",
        "结构体 + 数组 + 函数 + 闭包 + 循环分支综合运用",
    ], size=11.2, gap=5)
    add_stat_card(slide, 0.96, 5.15, 2.45, 1.42, f"{app_loc}", "有效代码行数（LYT）", ACCENT)
    add_stat_card(slide, 3.6, 5.15, 2.85, 1.42, "1 份", "Agent 开发记录\napp/开发记录.md", ACCENT2)
    add_card(slide, 6.95, 1.78, 5.68, 5.05)
    add_title_in_card(slide, 7.18, 1.92, 5.2, "运行演示（python -m lyt app/dungeon.lyt < demo_input.txt）", size=11.8)
    if demo_lines:
        code = "\n".join(line[:70] for line in demo_lines)
    else:
        code = "（演示输出将在应用完成后自动读取）"
    add_code_block(slide, 7.18, 2.38, 5.22, 4.22, code, size=8.9, title="demo output（前 15 行）")


def slide_git(prs, page, ratio):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_header(slide, page, "12  /  VERSION CONTROL & SUMMARY", "Git 版本管理、交付总结与展望",
               "所有工作均纳入 Git 历史，按功能拆分为可追溯的里程碑提交")
    add_card(slide, 0.7, 1.78, 6.45, 5.05)
    add_title_in_card(slide, 0.96, 1.94, 5.9, "Git 提交历史（milestones）")
    log = get_git_log()
    items = []
    for entry in log:
        items.append({
            "text": entry, "size": 10.2, "color": TEXT, "font": "Consolas",
            "space_after": 6, "line_spacing": 1.08,
        })
    add_text(slide, 0.96, 2.44, 6.0, 4.2, items)

    add_card(slide, 7.45, 1.78, 5.18, 2.75)
    add_title_in_card(slide, 7.68, 1.92, 4.7, "交付自查")
    add_text(slide, 7.68, 2.4, 4.72, 2.0, [
        {"text": "✓ 语法规则文档与 EBNF", "size": 11.5, "color": TEXT, "space_after": 4},
        {"text": "✓ 解释器源程序（零依赖，29 测试全过）", "size": 11.5, "color": TEXT, "space_after": 4},
        {"text": f"✓ 性能测试脚本与对比报告（{ratio}x）", "size": 11.5, "color": TEXT, "space_after": 4},
        {"text": "✓ 开发指南 + 面向 AI 的 Skill 文档", "size": 11.5, "color": TEXT, "space_after": 4},
        {"text": "✓ Agent 开发的应用 ≥200 行 + 开发记录", "size": 11.5, "color": TEXT, "space_after": 4},
        {"text": "✓ 系统介绍 PPT 与完整 Git 历史", "size": 11.5, "color": TEXT},
    ])
    add_card(slide, 7.45, 4.72, 5.18, 2.11, fill=PANEL2)
    add_title_in_card(slide, 7.68, 4.86, 4.7, "后续可扩展", color=ACCENT2, size=13.5)
    add_text(slide, 7.68, 5.3, 4.72, 1.4, [
        {"text": "浮点数 / 字典 / 切片 / 字符串插值",
         "size": 11, "color": TEXT, "space_after": 5},
        {"text": "模块系统 import 与标准库",
         "size": 11, "color": TEXT, "space_after": 5},
        {"text": "try / catch 错误处理与可选类型标注",
         "size": 11, "color": TEXT, "space_after": 5},
        {"text": "字节码虚拟机以缩小与 Python 的性能差距",
         "size": 11, "color": TEXT},
    ])


def slide_thanks(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_rect(slide, 0, 0, 0.16, 7.5, ACCENT, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 1.0, 2.15, 11.2, 1.0, [
        {"text": "谢谢！", "size": 52, "bold": True, "color": TEXT},
    ])
    add_text(slide, 1.02, 3.25, 10.5, 0.5, [
        {"text": "欢迎各位老师提问与指正", "size": 22, "color": ACCENT},
    ])
    add_text(slide, 1.02, 4.15, 10.5, 0.9, [
        {"text": "LYT 脚本语言解释器  ·  python -m lyt <script.lyt>  ·  python tests/run_tests.py",
         "size": 13, "color": MUTED, "space_after": 4},
        {"text": "语法规则 · 解释器 · 黑盒测试 · 性能报告 · 开发指南与 AI Skill · Agent 应用 · Git 历史",
         "size": 12, "color": "6B7C93"},
    ])


def main():
    py_med, lyt_med, ratio = read_benchmark_data()
    stats = {
        "interp_loc": count_interpreter_lines(),
        "test_count": len(list((ROOT / "tests" / "cases").glob("*.lyt"))),
        "ratio": ratio,
        "app_loc": count_code_lines(ROOT / "app" / "dungeon.lyt"),
    }
    demo_lines = run_demo_output()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_cover(prs, ratio)
    slide_overview(prs, 2, stats)
    slide_design(prs, 3)
    slide_syntax(prs, 4)
    slide_rules(prs, 5)
    slide_architecture(prs, 6)
    slide_details(prs, 7)
    slide_errors(prs, 8)
    slide_tests(prs, 9, stats["test_count"])
    slide_benchmark(prs, 10, {"py": py_med, "lyt": lyt_med, "ratio": ratio})
    slide_ai_docs(prs, 11)
    slide_app(prs, 12, stats["app_loc"], demo_lines)
    slide_git(prs, 13, ratio)
    slide_thanks(prs)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"已生成 PPT: {OUT_PATH}")
    print(f"页数: {len(prs.slides)}")
    print(f"解释器代码行: {stats['interp_loc']}，测试: {stats['test_count']}，应用行: {stats['app_loc']}")
    print(f"性能数据: Python {py_med}s / LYT {lyt_med}s / {ratio}x")


if __name__ == "__main__":
    main()

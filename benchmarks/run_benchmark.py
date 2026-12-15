#!/usr/bin/env python3
"""运行 LYT 与 Python 性能对比测试，并生成 Markdown 报告。

用法:
    python benchmarks/run_benchmark.py
"""
import os
import pathlib
import platform
import statistics
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmarks"
LYT_SCRIPT = BENCH_DIR / "benchmark.lyt"
PY_SCRIPT = BENCH_DIR / "benchmark.py"
REPORT_PATH = BENCH_DIR / "性能测试报告.md"
REPEATS = 3


def measure(command):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    start = time.perf_counter()
    proc = subprocess.run(
        command,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    elapsed = time.perf_counter() - start
    stdout = proc.stdout.decode("utf-8", "replace").replace("\r\n", "\n").strip()
    stderr = proc.stderr.decode("utf-8", "replace").strip()
    if proc.returncode != 0:
        raise RuntimeError(f"命令失败: {command}\nstderr: {stderr}")
    return elapsed, stdout


def format_seconds(value):
    return f"{value:.4f}"


def main():
    lyt_cmd = [sys.executable, "-m", "lyt", str(LYT_SCRIPT)]
    py_cmd = [sys.executable, str(PY_SCRIPT)]

    # 预热一次，避免首次加载/磁盘缓存影响
    measure(lyt_cmd)
    measure(py_cmd)

    lyt_times = []
    py_times = []
    lyt_output = ""
    py_output = ""

    for _ in range(REPEATS):
        elapsed, lyt_output = measure(lyt_cmd)
        lyt_times.append(elapsed)
        elapsed, py_output = measure(py_cmd)
        py_times.append(elapsed)

    same_output = lyt_output == py_output
    lyt_median = statistics.median(lyt_times)
    py_median = statistics.median(py_times)
    ratio = lyt_median / py_median if py_median > 0 else float("inf")

    lines = []
    lines.append("# LYT 与 Python 性能测试报告")
    lines.append("")
    lines.append("## 测试环境")
    lines.append("")
    lines.append(f"- 操作系统：{platform.platform()}")
    lines.append(f"- 处理器：{platform.processor() or '未知'}")
    lines.append(f"- Python 版本：{sys.version.split()[0]}")
    lines.append(f"- LYT 解释器：本仓库 `lyt/`（纯 Python tree-walk 实现）")
    lines.append(f"- 重复次数：{REPEATS} 次（另有 1 次预热），取中位数")
    lines.append("")
    lines.append("## 测试内容")
    lines.append("")
    lines.append("两个脚本（`benchmarks/benchmark.lyt` 与 `benchmarks/benchmark.py`）实现完全相同的三个任务：")
    lines.append("")
    lines.append("1. `count_primes(20000)`：用试除法统计 20000 以内的素数个数")
    lines.append("2. `fib(21)`：递归计算第 21 个斐波那契数")
    lines.append("3. 生成长度为 300 的伪随机数组并用冒泡排序排序，最后求和")
    lines.append("")
    lines.append("## 测试结果")
    lines.append("")
    lines.append("| 实现 | 第 1 次 (s) | 第 2 次 (s) | 第 3 次 (s) | 中位数 (s) | 相对 Python 倍率 |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    lines.append(
        "| Python 3 | "
        + " | ".join(format_seconds(t) for t in py_times)
        + f" | {format_seconds(py_median)} | 1.00x |"
    )
    lines.append(
        "| LYT 解释器 | "
        + " | ".join(format_seconds(t) for t in lyt_times)
        + f" | {format_seconds(lyt_median)} | {ratio:.1f}x |"
    )
    lines.append("")
    lines.append("## 输出一致性")
    lines.append("")
    lines.append("两个脚本的标准输出：" + ("完全一致 ✅" if same_output else "不一致 ❌"))
    lines.append("")
    lines.append("```")
    lines.append(lyt_output)
    lines.append("```")
    lines.append("")
    lines.append("## 结果分析")
    lines.append("")
    lines.append(
        f"在相同算法与输入规模下，LYT 解释器耗时约为 CPython 的 **{ratio:.1f} 倍**。"
        "主要原因："
    )
    lines.append("")
    lines.append("1. LYT 采用 AST 树遍历（tree-walk）求值，每个表达式/语句都要经过 Python 层的类型分派与字典查找；")
    lines.append("2. CPython 将源码编译为字节码并由高度优化的 C 虚拟机执行，而 LYT 的节点仍由 Python 对象承载；")
    lines.append("3. LYT 每次变量访问、运算符求值都需要额外的动态类型检查，函数调用还需创建新的环境对象。")
    lines.append("")
    lines.append("虽然绝对速度慢于 Python，但 LYT 已能流畅运行中等规模的脚本与交互程序（如 `app/` 中的文字冒险游戏），")
    lines.append("满足课程作业对功能与性能测试的要求。")
    lines.append("")
    lines.append("## 可优化方向")
    lines.append("")
    lines.append("- 将 AST 编译为紧凑字节码，减少树遍历开销；")
    lines.append("- 对局部变量使用数组槽位代替字典查找；")
    lines.append("- 缓存常量与结构体字段下标；")
    lines.append("- 使用 C 扩展或 Rust 重写热点循环。")
    lines.append("")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(f"Python 中位数: {py_median:.4f}s")
    print(f"LYT 中位数:    {lyt_median:.4f}s")
    print(f"倍率:          {ratio:.1f}x")
    print(f"输出一致:      {same_output}")
    print(f"报告已生成:    {REPORT_PATH}")

    if not same_output:
        print("错误：两个脚本输出不一致！", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

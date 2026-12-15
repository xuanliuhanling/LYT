#!/usr/bin/env python3
"""LYT 黑盒测试一键运行器。

用法:
    python tests/run_tests.py            # 运行全部用例
    python tests/run_tests.py 01         # 只运行文件名包含 "01" 的用例

用例约定（tests/cases/ 目录下）:
    xxx.lyt            LYT 测试脚本（必须）
    xxx.in             可选，作为标准输入喂给脚本（UTF-8）
    xxx.out            可选，期望的标准输出（精确匹配，忽略 CRLF 差异）
    xxx.expect_error   可选，期望脚本以非零退出码结束，且该文件内容出现在 stderr 中
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "tests" / "cases"


def normalize_newlines(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def run_case(case_path):
    stem = case_path.with_suffix("")
    in_file = stem.with_suffix(".in")
    out_file = stem.with_suffix(".out")
    err_file = stem.with_suffix(".expect_error")

    stdin_text = in_file.read_text(encoding="utf-8") if in_file.exists() else ""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    proc = subprocess.run(
        [sys.executable, "-m", "lyt", str(case_path)],
        cwd=str(ROOT),
        input=stdin_text.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    stdout = proc.stdout.decode("utf-8", "replace")
    stderr = proc.stderr.decode("utf-8", "replace")

    if err_file.exists():
        expected_err = err_file.read_text(encoding="utf-8").strip()
        if proc.returncode == 0:
            return False, "期望脚本报错，但实际退出码为 0"
        if expected_err and expected_err not in stderr:
            return False, f"stderr 未包含期望内容 {expected_err!r}，实际 stderr:\n{stderr.strip()}"
        return True, ""

    if proc.returncode != 0:
        detail = stderr.strip() or stdout.strip()
        return False, f"退出码 {proc.returncode}，输出:\n{detail}"

    if out_file.exists():
        expected_out = normalize_newlines(out_file.read_text(encoding="utf-8"))
        actual_out = normalize_newlines(stdout)
        if actual_out != expected_out:
            return False, (
                "标准输出不匹配\n--- 期望 ---\n"
                + expected_out
                + "--- 实际 ---\n"
                + actual_out
            )

    return True, ""


def main():
    keyword = sys.argv[1] if len(sys.argv) > 1 else ""
    if not CASES_DIR.is_dir():
        print(f"找不到测试目录: {CASES_DIR}", file=sys.stderr)
        return 2

    cases = sorted(CASES_DIR.glob("*.lyt"))
    if keyword:
        cases = [c for c in cases if keyword in c.name]

    if not cases:
        print("没有匹配的测试用例", file=sys.stderr)
        return 2

    passed = 0
    failed = []
    for case in cases:
        ok, reason = run_case(case)
        name = case.name
        if ok:
            passed += 1
            print(f"[PASS] {name}")
        else:
            failed.append((name, reason))
            print(f"[FAIL] {name}")

    for name, reason in failed:
        print(f"\n=== 失败详情: {name} ===")
        print(reason)

    print(f"\n测试完成: 共 {len(cases)} 个，通过 {passed} 个，失败 {len(failed)} 个")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

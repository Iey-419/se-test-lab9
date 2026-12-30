"""实验 6 CSV 复算：成功/失败数、错误类型、错误率、延迟均值/中位/P90。

用法（在 lab_kit\\lab6 目录下）：
    ..\\..\\venv\\Scripts\\python.exe runlog.py verify_raw.py raw\\light_c5.csv raw\\light_c20.csv raw\\heavy_c20.csv raw\\heavy_c20_nohit.csv

口径与 load.py 对齐：
  - kind=ok 的行才进入延迟样本；
  - 错误率 = 100 * err / (ok + err)；
  - P90 = 成功延迟升序后的 sorted[int(n*0.9)-1]（n<=1 时取唯一值）。
CSV 不含 wall time，所以这里不复算 TPS；TPS 以 load.py 打印值为准。
"""
import csv
import statistics
import sys
from collections import Counter


def p90(values):
    s = sorted(values)
    if not s:
        return 0.0
    if len(s) == 1:
        return s[0]
    return s[int(len(s) * 0.9) - 1]


def main():
    paths = sys.argv[1:]
    if not paths:
        print(r"usage: verify_raw.py raw\light_c5.csv [more.csv ...]")
        return 2

    for path in paths:
        ok, errs = [], []
        try:
            with open(path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("kind") == "ok":
                        ok.append(float(row["latency_ms"]))
                    else:
                        errs.append(row.get("status_or_exc") or "(empty)")
        except FileNotFoundError:
            print("=" * 64)
            print("file: %s" % path)
            print("  FileNotFoundError：文件不存在。先确认 load.py 的 --out 路径和当前目录。")
            continue

        total = len(ok) + len(errs)
        print("=" * 64)
        print("file: %s" % path)
        print("rows=%d ok=%d err=%d" % (total, len(ok), len(errs)))
        print("err_types=%s" % dict(Counter(errs)))
        print("error_rate=%.2f%%" % (100.0 * len(errs) / total if total else 0.0))
        if ok:
            print(
                "latency_ms: mean=%.2f median=%.2f p90=%.2f min=%.2f max=%.2f"
                % (statistics.mean(ok), statistics.median(ok), p90(ok), min(ok), max(ok))
            )
        else:
            print("latency_ms: (no successful requests)")
        print("note: TPS 用 load.py 打印值；CSV 只有明细，不含 wall time。")

    return 0


if __name__ == "__main__":
    sys.exit(main())

"""runlog.py —— 把命令的原始输出以 UTF-8 写入 run.log（默认追加，--reset 则重开）

为什么不用 PowerShell 的 `>`：Windows PowerShell 5.x 的重定向默认写 UTF-16LE，
得到的 run.log 用编辑器打开是"二进制/乱码"，老师无法核对，也不符合"原始输出"要求。

用法（在 lab_kit\\lab6 目录下执行，脚本会自动切到自己的目录）：

  # 追加一段
  ..\\..\\venv\\Scripts\\python.exe runlog.py -V
  ..\\..\\venv\\Scripts\\python.exe runlog.py preflight.py
  ..\\..\\venv\\Scripts\\python.exe runlog.py load.py --concurrency 5 --duration 60 --out raw\\light_c5.csv

  # 重新开始：清空旧日志，再做一次完整记录
  ..\\..\\venv\\Scripts\\python.exe runlog.py --reset preflight.py

每次写入都会加一行时间戳与命令行，结尾写 [EXIT n]，方便对照"哪一段是哪一步"。
"""
import datetime
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "run.log")


def main():
    # 控制台可能是 cp936，遇到中文/全角字符时 print 可能抛 UnicodeEncodeError；
    # 日志已经先写盘，这里只影响屏幕回显，用 replace 兜住。
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    args = sys.argv[1:]
    reset = bool(args) and args[0] == "--reset"
    if reset:
        args = args[1:]
    if not args:
        print("usage: runlog.py [--reset] <command...>")
        print(r"  e.g. runlog.py preflight.py")
        print(r"       runlog.py load.py --concurrency 5 --duration 60 --out raw\light_c5.csv")
        return 2

    cmd = [sys.executable] + args
    os.chdir(HERE)

    # 让子进程（load.py / preflight.py / check_env.py）用 UTF-8 输出，
    # 否则 Windows 上子进程按 cp936 往管道里写中文，父进程却按 UTF-8 解码，会变成乱码。
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    out = ""
    code = 0
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        out = p.stdout or ""
        code = p.returncode
    except FileNotFoundError as e:
        out = "FileNotFoundError: %s" % e
        code = 127

    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header = "=" * 72 + "\n[%s] %s\n" % (stamp, " ".join(cmd)) + "-" * 72 + "\n"
    with open(LOG, "w" if reset else "a", encoding="utf-8", newline="\n") as f:
        f.write(header + out.rstrip("\n") + "\n[EXIT %d]\n" % code)

    print(out)
    print("[EXIT %d] -> %s" % (code, LOG))
    return code


if __name__ == "__main__":
    sys.exit(main())

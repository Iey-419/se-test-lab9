"""实验 6 预检：对照词命中数 + 单请求延迟基线。

用法（在 lab_kit\\lab6 目录下，服务 app/server.py 已启动）：
    ..\\..\\venv\\Scripts\\python.exe runlog.py preflight.py

做两件事：
  1. 用 item-0001 / item / zzzz 三个词请求 /api/search，打印命中总数、返回条数、
     响应体字节数——选对照词前先确认"自变量"真的变了。
  2. 对三个接口做顺序单请求延迟测量（先预热 3 次，再测 20 次），打印平均/中位/P90/
     最小/最大，以及 1000/中位 的单连接理论 QPS，用来写 test_plan.md 的并发量依据。

注意：urllib 默认每次新建 TCP 连接，测到的是含握手的保守单请求延迟；
load.py 复用 keep-alive 连接，实际延迟会更低。这个数只用于拍量级，不当作 load.py 的精确延迟。
"""
import json
import statistics
import time
import urllib.request

BASE = "http://127.0.0.1:5001"
KEYWORDS = ["item-0001", "item", "zzzz"]
PATHS = [
    "/api/products",
    "/api/search?kw=item-0001",
    "/api/search?kw=zzzz",
]
N = 20
WARMUP = 3


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        body = r.read()
        return r.status, body


def main():
    print("== 对照词命中数（同一服务进程；以这里的结果为准） ==")
    for kw in KEYWORDS:
        status, body = get("/api/search?kw=" + kw)
        obj = json.loads(body.decode("utf-8"))
        print(
            "kw=%-9s status=%s total=%-4s items=%-2d body_bytes=%d"
            % (kw, status, obj.get("total"), len(obj.get("items", [])), len(body))
        )

    print()
    print("== 单请求延迟基线（顺序请求，无并发；预热 %d 次后测 %d 次） ==" % (WARMUP, N))
    for path in PATHS:
        for _ in range(WARMUP):
            get(path)
        lat = []
        for _ in range(N):
            t0 = time.perf_counter()
            get(path)
            lat.append((time.perf_counter() - t0) * 1000)
        s = sorted(lat)
        p90 = s[int(len(s) * 0.9) - 1] if len(s) > 1 else s[0]
        med = statistics.median(lat)
        print(
            "%-32s N=%d 平均=%.2fms 中位=%.2fms P90=%.2fms 最小=%.2fms 最大=%.2fms"
            % (path, N, statistics.mean(lat), med, p90, min(lat), max(lat))
        )
        print("  单连接理论吞吐 ≈ %.1f QPS（1000 / 中位延迟）" % ((1000.0 / med) if med > 0 else 0.0))


if __name__ == "__main__":
    main()

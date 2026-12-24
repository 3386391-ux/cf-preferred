#!/usr/bin/env python3
"""每小时检测可用 ProxyIP（访问 Cloudflare 托管站点的中转），生成 proxyip.json。"""
import json, socket, ssl, statistics, sys, time
from datetime import datetime, timezone

CANDIDATES = [
    "proxyip.cmliussss.net",
    "proxyip.hk.cmliussss.net",
    "proxyip.sg.cmliussss.net",
    "proxyip.jp.cmliussss.net",
    "proxyip.kr.cmliussss.net",
    "proxyip.tw.cmliussss.net",
    "proxyip.us.cmliussss.net",
    "proxyip.gb.cmliussss.net",
    "proxyip.de.cmliussss.net",
    "proxyip.nl.cmliussss.net",
    "proxyip.fxxk.dedyn.io",
    "kr.william.us.ci",
    "tw.william.us.ci",
    "proxyip.au.cmliussss.net",
    "proxyip.fr.cmliussss.net",
    "proxyip.ca.cmliussss.net",
    "proxyip.in.cmliussss.net",
    "hk.william.us.ci",
    "sg.william.us.ci",
    "jp.william.us.ci",
    "proxyip.us.fxxk.dedyn.io",
    "proxyip.sg.fxxk.dedyn.io",
    "proxyip.jp.fxxk.dedyn.io",
    "proxyip.hk.fxxk.dedyn.io",
    "proxy.mia.xx.kg",
    "bpb.yousef.isegaro.com",
    "ts.hpc.tw",
    "bestproxy.onecf.eu.org",
    "edgetunnel.anycast.eu.org",
    "proxyip.ru.cmliussss.net",
    "proxyip.ch.cmliussss.net",
    "proxyip.lv.cmliussss.net",
]

def check(host):
    """TCP 连通 + 以 cloudflare.com 为 SNI 做 TLS 握手，验证能中转 CF 站点。"""
    start = time.time()
    try:
        raw = socket.create_connection((host, 443), timeout=6)
    except OSError:
        return None
    tcp_ms = int((time.time() - start) * 1000)
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with ctx.wrap_socket(raw, server_hostname="cloudflare.com") as tls:
            tls.sendall(b"GET / HTTP/1.1\r\nHost: cloudflare.com\r\nConnection: close\r\n\r\n")
            data = tls.recv(200)
            if not data.startswith(b"HTTP/"):
                return None
    except OSError:
        return None
    return {"host": host, "port": 443, "tcp_ms": tcp_ms,
            "total_ms": int((time.time() - start) * 1000)}

def main():
    # 每个候选测 3 轮，取中位数，避免单次抖动误判；延迟最低排最前
    results = []
    for host in CANDIDATES:
        runs = [r for r in (check(host) for _ in range(3)) if r]
        if not runs:
            continue
        best = min(runs, key=lambda x: x["total_ms"])
        best["total_ms"] = int(statistics.median(r["total_ms"] for r in runs))
        best["tcp_ms"] = int(statistics.median(r["tcp_ms"] for r in runs))
        best["rounds_ok"] = len(runs)
        results.append(best)
    results.sort(key=lambda x: (x["total_ms"], x["tcp_ms"]))
    if not results:
        print("no proxyip available, keeping old file", file=sys.stderr)
        sys.exit(1)
    data = {"updated_at": datetime.now(timezone.utc).isoformat(),
            "proxyips": results[:5]}
    with open("proxyip.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print([(r["host"], r["total_ms"]) for r in results[:5]])

if __name__ == "__main__":
    main()

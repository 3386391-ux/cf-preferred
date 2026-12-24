#!/usr/bin/env python3
"""每小时抓取三网优选 IP，生成 ips.json（电信/联通/移动/全网各取最快 5 个）。"""
import json, re, socket, ssl, sys, urllib.request
from datetime import datetime, timezone

# 中国三网（电信/联通/移动）实测优选源，每小时合并抓取
URLS = [
    "https://cleanip.io/api/cf-best-ip?format=txt&count=500",
    "https://bestcf.tools12345.com/uouin/all.txt",
]
CARRIERS = ["电信", "联通", "移动", "全网"]

def fetch():
    texts = []
    for url in URLS:
        try:
            req = urllib.request.Request(url, headers={"user-agent": "cf-preferred-updater"})
            with urllib.request.urlopen(req, timeout=30) as r:
                texts.append(r.read().decode("utf-8", "ignore"))
        except Exception as e:
            print(f"source failed {url}: {e}", file=sys.stderr)
    return "\n".join(texts)

def parse(text):
    buckets = {c: [] for c in CARRIERS}
    for line in text.splitlines():
        m = re.match(r"(\d+\.\d+\.\d+\.\d+):(\d+)#.*\|\s*(电信|联通|移动|全网)\s*\|(?:[^|]*\|)?\s*([\d.]+)ms(?:\s*\|\s*([\d.]+)mb/s)?", line.strip())
        if not m:
            continue
        ip, port, carrier, ms = m.group(1), int(m.group(2)), m.group(3).strip(), int(float(m.group(4)))
        if port != 443 or carrier not in buckets:
            continue
        # 有测速数据的，下载速度太低的不要（延迟低但跑不动）
        if m.group(5) and float(m.group(5)) < 2:
            continue
        old = next((x for x in buckets[carrier] if x["ip"] == ip), None)
        if old:
            old["ms"] = min(old["ms"], ms)
            continue
        buckets[carrier].append({"ip": ip, "port": port, "ms": ms})
    for c in buckets:
        buckets[c] = sorted(buckets[c], key=lambda x: x["ms"])[:15]
    return buckets

def alive(ip):
    """验证 IP 的 443 能完成 TLS 握手（SNI 用节点域名），过滤死 IP。"""
    try:
        raw = socket.create_connection((ip, 443), timeout=5)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with ctx.wrap_socket(raw, server_hostname="proxy.skra.qzz.io"):
            return True
    except OSError:
        return False

def verify(buckets):
    # 每网按测速延迟从低到高逐个验证，取前 5 个活的，保证订阅里都是可用且最快的
    for c in buckets:
        ok = []
        for item in buckets[c]:
            if alive(item["ip"]):
                ok.append(item)
            if len(ok) >= 5:
                break
        if ok:
            buckets[c] = ok
        else:
            buckets[c] = buckets[c][:5]
    return buckets

def main():
    buckets = verify(parse(fetch()))
    if not any(buckets.values()):
        print("no IPs parsed, keeping old file", file=sys.stderr)
        sys.exit(1)
    data = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "source": "中国三网实测优选池（cleanip + bestcf/uouin）",
        "carriers": buckets,
    }
    with open("ips.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print({k: len(v) for k, v in buckets.items()})

if __name__ == "__main__":
    main()

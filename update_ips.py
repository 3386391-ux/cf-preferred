#!/usr/bin/env python3
"""每小时抓取三网优选 IP，生成 ips.json（电信/联通/移动/全网各取最快 5 个）。"""
import json, re, sys, urllib.request
from datetime import datetime, timezone

URL = "https://cleanip.io/api/cf-best-ip?format=txt&count=200"
CARRIERS = ["电信", "联通", "移动", "全网"]

def fetch():
    req = urllib.request.Request(URL, headers={"user-agent": "cf-preferred-updater"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "ignore")

def parse(text):
    buckets = {c: [] for c in CARRIERS}
    for line in text.splitlines():
        m = re.match(r"(\d+\.\d+\.\d+\.\d+):(\d+)#.*\|\s*([^|]+?)\s*\|\s*(\d+)ms", line.strip())
        if not m:
            continue
        ip, port, carrier, ms = m.group(1), int(m.group(2)), m.group(3).strip(), int(m.group(4))
        if port != 443 or carrier not in buckets:
            continue
        if any(x["ip"] == ip for x in buckets[carrier]):
            continue
        buckets[carrier].append({"ip": ip, "port": port, "ms": ms})
    for c in buckets:
        buckets[c] = sorted(buckets[c], key=lambda x: x["ms"])[:5]
    return buckets

def main():
    buckets = parse(fetch())
    if not any(buckets.values()):
        print("no IPs parsed, keeping old file", file=sys.stderr)
        sys.exit(1)
    data = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "source": "cleanip.io 三网测速池",
        "carriers": buckets,
    }
    with open("ips.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print({k: len(v) for k, v in buckets.items()})

if __name__ == "__main__":
    main()

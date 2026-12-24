#!/usr/bin/env python3
"""每小时把优选域名 best.skra.qzz.io 的 A 记录更新为全网最快的 3 个 IP。"""
import json, os, sys, urllib.request

TOKEN = os.environ.get("CF_API_TOKEN", "")
ZONE = os.environ.get("CF_ZONE_ID", "")
NAME = "best.skra.qzz.io"

def api(method, path, body=None):
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4{path}",
        method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "content-type": "application/json"},
        data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    if not TOKEN or not ZONE:
        print("missing CF_API_TOKEN/CF_ZONE_ID, skip", file=sys.stderr)
        return
    with open("ips.json", encoding="utf-8") as f:
        carriers = json.load(f)["carriers"]
    ips = [x["ip"] for x in carriers.get("全网", [])[:3]]
    if not ips:
        print("no ips, skip", file=sys.stderr)
        return
    existing = api("GET", f"/zones/{ZONE}/dns_records?name={NAME}&per_page=100")["result"]
    # 删除非 A 记录（如 CNAME）和多余的 A 记录
    a_records = [r for r in existing if r["type"] == "A"]
    for r in existing:
        if r["type"] != "A":
            api("DELETE", f"/zones/{ZONE}/dns_records/{r['id']}")
    for i, ip in enumerate(ips):
        body = {"type": "A", "name": NAME, "content": ip, "ttl": 60, "proxied": False}
        if i < len(a_records):
            if a_records[i]["content"] != ip:
                api("PUT", f"/zones/{ZONE}/dns_records/{a_records[i]['id']}", body)
        else:
            api("POST", f"/zones/{ZONE}/dns_records", body)
    for r in a_records[len(ips):]:
        api("DELETE", f"/zones/{ZONE}/dns_records/{r['id']}")
    print(f"{NAME} -> {ips}")

if __name__ == "__main__":
    main()

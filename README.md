# cf-preferred

每小时自动更新 Cloudflare 三网（电信 / 联通 / 移动）优选 IP。

- `ips.json`：各运营商延迟最低的 5 个优选 IP，由 GitHub Actions 每小时抓取三网测速池生成。
- 代理节点（Cloudflare Worker）读取这个文件生成订阅，订阅里的节点每小时自动换成最新优选 IP。

数据来源为第三方三网测速样本，实际速度以本地网络为准。

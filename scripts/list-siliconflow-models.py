#!/usr/bin/env python3
import json
import os
import sys
import urllib.request

key = os.environ.get("SILICONFLOW_API_KEY", "").strip()
if not key:
    print("Missing SILICONFLOW_API_KEY", file=sys.stderr)
    sys.exit(1)

req = urllib.request.Request(
    "https://api.siliconflow.cn/v1/models",
    headers={"Authorization": f"Bearer {key}"},
)
with urllib.request.urlopen(req, timeout=30) as resp:
    data = json.loads(resp.read().decode())

ids = sorted(x.get("id", "") for x in data.get("data", []))
print(f"total={len(ids)}")
keys = ("qwen", "deepseek", "bge", "embed", "rerank", "glm", "yi", "intern")
for mid in ids:
    low = mid.lower()
    if any(k in low for k in keys):
        print(mid)

# -*- coding: utf-8 -*-
"""CI 诊断工具（长期复用）
用法:
  python tools/ci_diag.py            # 最近 3 次 run + 最新 run 的 job steps + 错误行
  python tools/ci_diag.py <run_id>   # 指定 run（可选）
功能: 查 CI 运行状态 / job 步骤成败 / 拉 job 日志 / 提取错误行。
凭证从 ~/.hiwork/config/mcp-servers.json 的 github server 读，不需要额外配置。
"""
import json, subprocess, os, sys

REPO = "MrDongqiHE/amr-management"
LOG = os.path.join(os.path.dirname(__file__), "ci_diag.log")

def _token():
    for s in json.load(open(r"C:\Users\dongqi.he\.hiwork\config\mcp-servers.json")):
        if s.get("name") == "github":
            return s["env"]["GITHUB_PERSONAL_ACCESS_TOKEN"]
    raise SystemExit("未找到 github MCP token")

TOKEN = _token()
BASE = "https://api.github.com"
H = ["-s", "-L", "-H", "Authorization: token " + TOKEN,
     "-H", "Accept: application/vnd.github+json", "-H", "User-Agent: ci-diag"]

def curl_json(url):
    if url.startswith("/"):
        url = BASE + url
    r = subprocess.run(["curl"] + H + [url], capture_output=True, text=True, timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}

def curl_file(url, out):
    if url.startswith("/"):
        url = BASE + url
    subprocess.run(["curl"] + H + [url, "-o", out], capture_output=True, timeout=120)
    return os.path.getsize(out) if os.path.exists(out) else 0

def main():
    per = 3
    runs = curl_json(f"/repos/{REPO}/actions/runs?per_page={per}").get("workflow_runs", [])
    if not runs:
        print("（无 CI 运行记录）"); return
    print("=== 最近 {} 次 CI 运行 ===".format(len(runs)))
    for run in runs:
        print(f"  {run['head_sha'][:7]} | {run['name']} | {run['status']}/{run['conclusion']} | {run['created_at']}")

    target = runs[0]
    if len(sys.argv) > 1:
        for run in runs:
            if str(run["id"]) == sys.argv[1]:
                target = run; break
    jobs = curl_json(f"/repos/{REPO}/actions/runs/{target['id']}/jobs").get("jobs", [])
    for job in jobs:
        print(f"\n=== job: {job['name']} | {job['conclusion']} | {job['started_at'][:19]} → {job['completed_at'][:19]} ===")
        for st in job["steps"]:
            mark = "  ok " if st["conclusion"] == "success" else "  !! "
            print(f"{mark}{st['name']} -> {st['conclusion']}")
        size = curl_file(f"/repos/{REPO}/actions/jobs/{job['id']}/logs", LOG)
        print(f"  [log] {LOG} ({size} B)")
        if size > 500:  # 真日志（<300B 是 Azure BlobNotFound 的 XML）
            lines = open(LOG, encoding="utf-8", errors="replace").read().splitlines()
            print("  --- 错误/关键行 ---")
            for l in lines:
                ll = l.lower()
                if any(k in ll for k in ["##[error]", "npm error", "exit code", "no access",
                                          "invalid", "unauthorized", "not found", "failed",
                                          "error:", "cannot", "no such"]):
                    print("   ", l[:180])

if __name__ == "__main__":
    main()

"""验证工厂表 + 插入雷诺 Spain 工厂种子（service_role, REST 非 DDL）"""
import json, urllib.request, urllib.error
from pathlib import Path

CFG = json.loads(Path(r'C:\Users\dongqi.he\.hiwork\skills\three-way-sync\config.json').read_text(encoding='utf-8'))
SUPA = CFG['supabase']
SERVICE = SUPA['service_role_key'].strip()
BASE = SUPA['url'].rstrip('/')

def svc(method, path, body=None, q=''):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path + q, data=data, method=method,
        headers={'apikey': SERVICE, 'Authorization': 'Bearer ' + SERVICE, 'Content-Type': 'application/json',
                 'Prefer': 'return=representation,resolution=merge-duplicates'})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        t = r.read().decode() or ''
        try: return r.status, json.loads(t)
        except Exception: return r.status, t[:400]
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: return e.code, json.loads(t)
        except Exception: return e.code, t[:400]

# 1) 验证 project_factories 表存在
st, d = svc('GET', '/rest/v1/project_factories?select=*&limit=5')
print('factories table:', st, json.dumps(d, ensure_ascii=False)[:200] if st == 200 else d)
if st != 200:
    raise SystemExit('工厂表不存在，DDL 没跑成功: ' + str(d)[:200])

# 2) 找雷诺 Spain 的 project id
st, rows = svc('GET', '/rest/v1/notion_projects?select=notion_page_id,title&order=title')
print('projects:', st, len(rows) if isinstance(rows, list) else rows)
sp = None
if isinstance(rows, list):
    for r in rows:
        t = r.get('title') or ''
        print('  ', r['notion_page_id'], t)
        if 'Spain' in t or 'Esp' in t:
            sp = r['notion_page_id']
print('Spain id:', sp)
if not sp:
    raise SystemExit('没找到 Spain 项目，把上面的项目名发我')

# 3) 插工厂种子（幂等）
for i, name in enumerate(['Carrocias', 'Valadollid', 'Palencia']):
    st, d = svc('POST', '/rest/v1/project_factories',
                {'notion_project_id': sp, 'name': name, 'sort_order': i})
    print('seed', name, '->', st, json.dumps(d, ensure_ascii=False)[:120] if st == 200 else str(d)[:200])

# 4) 验证 deliverables 表 factory 列
st, d = svc('GET', "/rest/v1/project_deliverables?select=code,factory&limit=2")
print('deliverables factory col:', st, json.dumps(d, ensure_ascii=False)[:150] if st == 200 else str(d)[:200])

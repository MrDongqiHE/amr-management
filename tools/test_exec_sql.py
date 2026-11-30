# 测试: 数据库里有没有 exec_sql RPC 函数 (有的话 service_role 可直接执行 DDL)
import json, urllib.request

CFG = json.load(open(r'C:\Users\dongqi.he\.hiwork\skills\three-way-sync\config.json', encoding='utf-8'))
key = CFG['supabase']['service_role_key']
base = CFG['supabase']['url'].rstrip('/')

def rpc(fn, payload=None):
    req = urllib.request.Request(
        f'{base}/rest/v1/rpc/{fn}',
        data=json.dumps(payload or {}).encode(),
        headers={
            'apikey': key, 'Authorization': f'Bearer {key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation',
        }, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode()[:600]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:600]

# 1. 试 exec_sql (three-way-sync 用的名字)
s, b = rpc('exec_sql', {'sql': 'select 1 as ok'})
print('exec_sql:', s, b[:400])

# 2. 试其他常见命名
for fn in ('execute_sql', 'run_sql', 'admin_exec', 'sql_exec'):
    s2, b2 = rpc(fn, {'sql': 'select 1'})
    print(f'{fn}:', s2, b2[:200])

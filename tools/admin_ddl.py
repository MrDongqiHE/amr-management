"""Supabase Management API: 执行工厂表 DDL + 查项目 id + 插工厂种子"""
import urllib.request, urllib.error, json, os

REF = 'zmpfjtnhldeckinukbcs'
API = 'https://api.supabase.com/v1'
# 完整 Supabase PAT 不入库：运行时从环境变量 SUPA_ADMIN_TOKEN 注入
TOKEN = os.environ.get('SUPA_ADMIN_TOKEN', '')
if not TOKEN:
    raise SystemExit('未设置 SUPA_ADMIN_TOKEN 环境变量，无法调 Management API')

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
        headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        t = r.read().decode() or ''
        try: return r.status, json.loads(t)
        except Exception: return r.status, t
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: return e.code, json.loads(t)
        except Exception: return e.code, t[:500]
    except Exception as e:
        return 'ERR', str(e)

st, d = call('GET', f'/projects/{REF}')
print('project:', st, (d.get('name') if isinstance(d, dict) else str(d)[:120]))
if st != 200:
    raise SystemExit('token 无效: ' + str(d)[:200])

DDL = """
alter table public.project_deliverables add column if not exists factory text;
alter table public.deliverable_entries add column if not exists factory text;
create table if not exists public.project_factories (
  id bigint generated always as identity primary key,
  notion_project_id text not null,
  name text not null,
  sort_order int not null default 0,
  note text,
  created_at timestamptz not null default now(),
  unique (notion_project_id, name)
);
alter table public.project_factories enable row level security;
drop policy if exists "authenticated manage factories" on public.project_factories;
create policy "authenticated manage factories" on public.project_factories
  for all to authenticated using(true) with check(true);
"""
st, d = call('POST', f'/projects/{REF}/database/query', {'query': DDL})
print('DDL:', st, str(d)[:300])
if st != 200:
    raise SystemExit('DDL 失败')

# 验证列
st, d = call('POST', f'/projects/{REF}/database/query', {
  'query': "select column_name from information_schema.columns where table_name='project_deliverables' and column_name='factory'"})
print('factory col:', st, d)

# 查全部项目 id
st, d = call('POST', f'/projects/{REF}/database/query', {
  'query': "select notion_page_id, title, stage from public.notion_projects order by title"})
print('projects:', st)
sp_id = None
if st == 200:
    for r in d:
        print('  ', r['notion_page_id'], r['title'])
        if 'Spain' in (r.get('title') or ''):
            sp_id = r['notion_page_id']
print('Spain id:', sp_id)

"""用 three-way-sync config.json 的 service_role + exec_sql RPC 执行工厂表 DDL + 种子"""
import json, urllib.request, urllib.error
from pathlib import Path

CFG = json.loads(Path(r'C:\Users\dongqi.he\.hiwork\skills\three-way-sync\config.json').read_text(encoding='utf-8'))
SUPA = CFG['supabase']
SERVICE = SUPA['service_role_key'].strip()
BASE = SUPA['url'].rstrip('/')

def rpc(sql, tag=''):
    headers = {'apikey': SERVICE, 'Authorization': f'Bearer {SERVICE}', 'Content-Type': 'application/json'}
    req = urllib.request.Request(BASE + '/rest/v1/rpc/exec_sql', method='POST',
        headers=headers, data=json.dumps({'query': sql}).encode())
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            print(f'[{tag}] {r.status}:', r.read().decode()[:300])
            return r.status, r.read
    except urllib.error.HTTPError as e:
        print(f'[{tag}] {e.code}:', e.read().decode()[:300])
        return e.code, None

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
rpc(DDL, 'DDL')

# 验证列
st, _ = rpc("select count(*) as n from information_schema.columns where table_name='project_deliverables' and column_name='factory'", 'check_factory')

# 列全部项目，找 Spain
st, _ = rpc("select notion_page_id, title from public.notion_projects order by title", 'projects')

# V1.4 DDL: 工作线 + 工作项 (走 MCP execute_sql, 幂等)
from mcp_supabase import sql
import re, sys

DDL = """
-- ========== V1.4 workstreams + workitems (idempotent) ==========
create table if not exists public.project_workstreams (
  id bigint generated always as identity primary key,
  notion_project_id text not null,
  name text not null,
  mode text not null default 'delivery',
  sort_order int not null default 0,
  note text,
  created_at timestamptz not null default now(),
  unique (notion_project_id, name)
);

create table if not exists public.project_workitems (
  id bigint generated always as identity primary key,
  notion_project_id text not null,
  workstream_id bigint references public.project_workstreams(id) on delete cascade,
  doc_code text,
  kind text not null default 'task',
  title text not null,
  assignee text,
  due date,
  status text not null default 'todo',
  note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_workitems_proj on public.project_workitems(notion_project_id);
create index if not exists idx_workitems_ws on public.project_workitems(workstream_id);
create index if not exists idx_workitems_doc on public.project_workitems(doc_code);

alter table public.project_workstreams enable row level security;
drop policy if exists "authenticated manage workstreams" on public.project_workstreams;
create policy "authenticated manage workstreams" on public.project_workstreams
  for all to authenticated using(true) with check(true);

alter table public.project_workitems enable row level security;
drop policy if exists "authenticated manage workitems" on public.project_workitems;
create policy "authenticated manage workitems" on public.project_workitems
  for all to authenticated using(true) with check(true);

alter table public.project_deliverables add column if not exists workstream_id bigint;
alter table public.deliverable_entries add column if not exists workstream_id bigint;

-- factory -> workstream (idempotent)
insert into public.project_workstreams (notion_project_id, name, mode, sort_order)
select notion_project_id, name, 'delivery', sort_order from public.project_factories
on conflict (notion_project_id, name) do nothing;

-- 斯洛文尼亚 POC 工作线 (idempotent)
insert into public.project_workstreams (notion_project_id, name, mode, sort_order, note)
values ('4276f757-e9c9-81b0-88ec-ec73ea168968', 'POC项目', 'delivery', 0, 'Renault Slovenia POC (2025-10 至今)')
on conflict (notion_project_id, name) do nothing;

-- 现有交付物/明细挂入 POC 工作线 (幂等: 只动 workstream_id is null)
update public.project_deliverables d
set workstream_id = w.id
from public.project_workstreams w
where d.notion_project_id = '4276f757-e9c9-81b0-88ec-ec73ea168968'
  and d.workstream_id is null
  and w.id = (select id from public.project_workstreams
              where notion_project_id = '4276f757-e9c9-81b0-88ec-ec73ea168968' and name = 'POC项目' limit 1);

update public.deliverable_entries e
set workstream_id = w.id
from public.project_workstreams w
where e.notion_project_id = '4276f757-e9c9-81b0-88ec-ec73ea168968'
  and e.workstream_id is null
  and w.id = (select id from public.project_workstreams
              where notion_project_id = '4276f757-e9c9-81b0-88ec-ec73ea168968' and name = 'POC项目' limit 1);
"""

r = sql(DDL)
ok = r.get('ok')
print('DDL ok:', ok)
t = r.get('text', str(r.get('error')))
# 只打印错误行, 成功则打印摘要
errs = [l for l in t.split('\n') if re.search(r'ERROR|error|fail', l, re.I)]
if errs:
    print('--- errors ---')
    print('\n'.join(errs[:10]))
else:
    print('no errors in result')

# ---- 验证 ----
print('--- verify ---')
v1 = sql("select notion_project_id, name, mode, sort_order, id from public.project_workstreams order by notion_project_id, sort_order")
print('workstreams:', v1.get('text', str(v1.get('error')))[:800])

v2 = sql("select workstream_id, count(*) as n from public.project_deliverables where notion_project_id='4276f757-e9c9-81b0-88ec-ec73ea168968' group by workstream_id")
print('deliverables by ws:', v2.get('text', str(v2.get('error')))[:400])

v3 = sql("select workstream_id, count(*) as n from public.deliverable_entries where notion_project_id='4276f757-e9c9-81b0-88ec-ec73ea168968' group by workstream_id")
print('entries by ws:', v3.get('text', str(v3.get('error')))[:400])

v4 = sql("select count(*) as n from public.project_workitems")
print('workitems count:', v4.get('text', str(v4.get('error')))[:200])

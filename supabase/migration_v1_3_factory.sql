-- v1.3: 三级结构支持（项目 → 工厂 → P001-008）
-- 1) project_deliverables 加 factory 列（可空，空=项目级交付物）
-- 2) deliverable_entries 加 factory 列（明细也按工厂分）
-- 3) 新建 project_factories 表（项目下的工厂清单）
alter table public.project_deliverables add column if not exists factory text default null;
alter table public.deliverable_entries add column if not exists factory text default null;

create table if not exists public.project_factories (
  id uuid primary key default gen_random_uuid(),
  notion_project_id text not null,
  name text not null,
  sort_order int default 0,
  created_at timestamptz default now(),
  unique(notion_project_id, name)
);

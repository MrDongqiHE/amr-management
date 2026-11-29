-- ============================================================
-- V1.2 · P001–P008 交付物与 GATE 门禁
-- 对应《HIKROBOT 项目交付与出差标准业务流程》V1.2
--
-- ⚠️ 关键设计约束：
--   前端项目列表的数据源是 notion_projects 表，其主键是 notion_page_id
--   （Notion 页面 id，形如 4226f757-e9c9-...），不是 projects 表的 uuid。
--   因此交付物用 notion_project_id 作为关联键，project_id(uuid) 仅作可选冗余。
--
-- 其他要点：
--   1. content 用 jsonb —— 八份文件字段各不相同，硬编码列会失控
--   2. notion_page_id 预留 —— 将来接 Notion 同步无需改表
--   3. GATE 状态不落库 —— 由前端按交付物状态实时计算，避免双写不一致
-- ============================================================

create table if not exists public.project_deliverables (
  id uuid primary key default uuid_generate_v4(),
  notion_project_id text not null,       -- 关联 notion_projects.notion_page_id
  project_id uuid references public.projects on delete cascade,  -- 可选冗余，本地项目用
  code text not null,                    -- P001 ~ P008
  status text not null default '未开始',  -- 未开始 / 草稿 / 待确认 / 已确认
  owner text,                            -- 责任人
  content jsonb not null default '{}',   -- 各文件专属字段
  evidence jsonb not null default '[]',  -- 证据链接：截图/日志/视频/文件路径
  confirmed_at timestamptz,
  notion_page_id text,                   -- 预留：将来同步 Notion
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  unique(notion_project_id, code)
);

create index if not exists idx_deliverables_npid on public.project_deliverables(notion_project_id);
create index if not exists idx_deliverables_code on public.project_deliverables(code);

-- P004 维护档案 / P007 现场配置 这类"多条累积"的明细
create table if not exists public.deliverable_entries (
  id uuid primary key default uuid_generate_v4(),
  notion_project_id text not null,
  code text not null,          -- P004 / P005 / P006 / P007
  category text not null,      -- 见下方 category 约定
  payload jsonb not null default '{}',
  sort_order int default 0,
  notion_page_id text,
  created_at timestamptz default now()
);

create index if not exists idx_entries_npid_code on public.deliverable_entries(notion_project_id, code);

alter table public.project_deliverables enable row level security;
alter table public.deliverable_entries enable row level security;

drop policy if exists "authenticated manage deliverables" on public.project_deliverables;
create policy "authenticated manage deliverables" on public.project_deliverables
  for all to authenticated using(true) with check(true);

drop policy if exists "authenticated manage deliverable_entries" on public.deliverable_entries;
create policy "authenticated manage deliverable_entries" on public.deliverable_entries
  for all to authenticated using(true) with check(true);

-- updated_at 自动维护
create or replace function public.touch_updated_at() returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end; $$;

drop trigger if exists trg_deliverables_touch on public.project_deliverables;
create trigger trg_deliverables_touch before update on public.project_deliverables
  for each row execute procedure public.touch_updated_at();

-- ============================================================
-- category 取值约定（前端据此渲染不同的表单）
-- ============================================================
-- P004 项目维护档案: equipment(设备台账) / version(版本升级) / network(网络与访问) / backup(备份与联系人)
-- P005 现场实施日报: daily(每日记录)
-- P006 问题与变更:   issue(问题) / change(变更)
-- P007 现场配置记录: location(储位与区域) / task_template(任务模板) / pda_rule(PDA扫码规则) / qr_rule(二维码规则)

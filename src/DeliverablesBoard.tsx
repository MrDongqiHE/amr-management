// ============================================================
// 交付总看板 —— 侧边栏一级页
// 跨项目总览 P001–P008 完成度：
//   · 每项目一行：进度条 + GATE 状态 + 每个 P00x「还差什么」
//   · 顶部筛选：只看未完成 / 只看有 Open 问题
//   · 点项目 → 直达该项目交付物工作台
// 数据来源：project_deliverables + deliverable_entries（与工作台同源，实时）
// ============================================================
import {useEffect, useMemo, useState} from 'react';
import {supabase} from './supabase';
import {
  DELIVERABLES, computeGates, missingRequired,
  type DeliverableCode, type DeliverableRow, type EntryRow,
} from './deliverables';

export type BoardProject = {
  id: string; title: string; customer: string|null;
  rows: DeliverableRow[];
  openIssues: number;      // 该项目 P006 未关闭问题数
  entryCount: number;     // 明细总条数
};

export default function DeliverablesBoard({goProject}:{goProject:(id:string, title:string)=>void}){
  const [projects,setProjects] = useState<{id:string;title:string;customer:string|null}[]>([]);
  const [rows,setRows] = useState<DeliverableRow[]>([]);
  const [entries,setEntries] = useState<EntryRow[]>([]);
  const [busy,setBusy] = useState(true);
  const [onlyIncomplete,setOnlyIncomplete] = useState(true);
  const [onlyOpen,setOnlyOpen] = useState(false);
  const [expanded,setExpanded] = useState<string|null>(null);

  useEffect(()=>{
    if(!supabase) return;
    (async()=>{
      const [p, d, e] = await Promise.all([
        supabase.from('notion_projects').select('notion_page_id,title,stage'),
        supabase.from('project_deliverables').select('*').limit(5000),
        supabase.from('deliverable_entries').select('*').limit(10000),
      ]);
      const pList = (p.data||[]).map(r=>({id:r.notion_page_id, title:r.title, customer:r.stage}))
        .filter(x=>x.title);
      // 只保留有交付物数据的项目
      const has = new Set((d.data||[]).map(r=>r.notion_project_id));
      setProjects(pList.filter(x=>has.has(x.id)));
      setRows((d.data||[]) as DeliverableRow[]);
      setEntries((e.data||[]) as EntryRow[]);
      setBusy(false);
    })();
  },[]);

  const board: BoardProject[] = useMemo(()=>projects.map(p=>{
    const pRows = rows.filter(r=>r.notion_project_id===p.id);
    const pEnts = entries.filter(e=>e.notion_project_id===p.id);
    const open = pEnts.filter(e=>e.code==='P006' && e.category==='issue'
      && String(e.payload?.status??'')!=='Close').length;
    return {id:p.id, title:p.title, customer:p.customer,
      rows:pRows, openIssues:open, entryCount:pEnts.length};
  }),[projects,rows,entries]);

  const confirmed = (p:BoardProject) => p.rows.filter(r=>r.status==='已确认').length;
  const hasOpen = (p:BoardProject) =>
    p.rows.some(r=>r.status!=='已确认') || p.openIssues>0;

  const visible = board
    .filter(p=>!onlyIncomplete || !p.rows.every(r=>r.status==='已确认'))
    .filter(p=>!onlyOpen || p.openIssues>0)
    .sort((a,b)=>confirmed(a)-confirmed(b));

  return <div className="db">
    <div className="title">
      <div>
        <h1>交付总看板</h1>
        <p>P001–P008 完成度 · 每份文档还差什么一目了然 · 共 {board.length} 个有交付物记录的项目</p>
      </div>
      <div className="dbfilters">
        <button className={onlyIncomplete?'on':''} onClick={()=>setOnlyIncomplete(v=>!v)}>只看未完成</button>
        <button className={onlyOpen?'on':''} onClick={()=>setOnlyOpen(v=>!v)}>只看有 Open 问题</button>
      </div>
    </div>

    {busy && <div className="loadingbar"/>}
    {!busy && visible.length===0 && <p className="dbempty">没有符合条件的项目</p>}

    {visible.map(p=>{
      const done = confirmed(p);
      const pct = Math.round(done/8*100);
      const gates = computeGates(p.rows);
      const open = expanded===p.id;
      return <div key={p.id} className="dbproj">
        <div className="dbprojhead" onClick={()=>setExpanded(open?null:p.id)}>
          <div className="dbpmeta">
            <b>{p.title}</b>
            {p.customer && <span className="dbpcust">{p.customer}</span>}
          </div>
          <div className="dbbarwrap" title={`已确认 ${done}/8`}>
            <div className="dbbar"><i style={{width:pct+'%'}}/></div>
            <span className="dbpct">{done}/8</span>
          </div>
          <div className="dbgates">
            {gates.map(g=><i key={g.gate} className={g.state} title={`GATE ${g.gate}: ${g.reason}`}/>)}
          </div>
          {p.openIssues>0 && <span className="dbopen">Open {p.openIssues}</span>}
          <span className="dbexpand">{open?'收起 ▾':'缺什么 ▸'}</span>
        </div>

        {open && <div className="dbcodes">
          {DELIVERABLES.map(meta=>{
            const r = p.rows.find(x=>x.code===meta.code);
            const st = r?.status ?? '未开始';
            const miss = missingRequired(meta, (r?.content||{}) as Record<string,unknown>);
            const all = entries.filter(e=>e.notion_project_id===p.id && e.code===meta.code);
            const openEnt = meta.code==='P006'
              ? all.filter(e=>e.category==='issue'&&String(e.payload?.status??'')!=='Close').length : 0;
            const gaps:string[] = [];
            if(st==='未开始') gaps.push('整份待创建');
            else if(st!=='已确认' && miss.length) gaps.push(...miss.map(m=>'缺'+m));
            else if(st!=='已确认') gaps.push('状态「'+st+'」待推进确认');
            if(openEnt>0) gaps.push(`${openEnt} 条 Open 问题未关闭`);
            return <div key={meta.code} className={'dbcodestat '+(st==='已确认'?'ok':(st==='未开始'?'todo':'warn'))}
              onClick={e=>{e.stopPropagation(); goProject(p.id, p.title);}}>
              <code>{meta.code}</code>
              <span className="dbcname">{meta.name}</span>
              <span className="dbcst">{st}</span>
              <span className={'dbcgaps'+(gaps.length?' has':'')}>
                {gaps.length? gaps.join(' · ') : '✓ 齐'}
              </span>
            </div>;
          })}
        </div>}
      </div>;
    })}
  </div>;
}

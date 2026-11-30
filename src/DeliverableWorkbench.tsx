// ============================================================
// 工作线工作台 —— 三级结构第三级
//   项目 → 工作线(Workstream) → 内容
//   交付型(delivery): P001–P008 交付物（八份文件卡片 + GATE + 明细）
//   任务型(task):     任务指派 + 现场问题看板（WorkitemsPanel）
//
// 兼容：无工作线的项目直接传 projectMode，界面与 V2 一致。
// ============================================================
import {useEffect, useMemo, useState} from 'react';
import {supabase} from './supabase';
import './deliverables.css';
import {
  DELIVERABLES, STAGES, computeGates, currentStage, missingRequired, nextAction,
  type DeliverableCode, type DeliverableMeta, type DeliverableRow, type EntryRow,
} from './deliverables';
import WorkitemsPanel from './WorkitemsPanel';

const STATUSES = ['未开始','草稿','待确认','已确认'];

function statusClass(s:string){
  if(s==='已确认') return 'dlv-ok';
  if(s==='待确认') return 'dlv-warn';
  if(s==='草稿') return 'dlv-draft';
  return 'dlv-todo';
}

// ---- 明细条目：P004 / P005 / P006 / P007 用（多条累积）----
const ENTRY_CATEGORIES: Record<string, {key:string; label:string; fields:{k:string;l:string}[]}[]> = {
  P004: [
    {key:'equipment', label:'设备台账', fields:[{k:'model','l':'型号'},{k:'serial','l':'SN/车号'},{k:'mac','l':'MAC'},{k:'version','l':'嵌入式版本'}]},
    {key:'version',   label:'版本与升级', fields:[{k:'date','l':'时间'},{k:'pkg','l':'升级包/版本'},{k:'reason','l':'升级原因（必填）'},{k:'who','l':'执行人'}]},
    {key:'network',   label:'网络与访问', fields:[{k:'server','l':'服务器 IP'},{k:'rcs','l':'RCS 地址'},{k:'ssid','l':'WiFi'},{k:'iprange','l':'空闲 IP 段'}]},
    {key:'backup',    label:'备份与联系人', fields:[{k:'item','l':'备份项'},{k:'path','l':'存放位置'},{k:'contact','l':'联系人'}]},
  ],
  P005: [
    {key:'daily', label:'每日记录', fields:[{k:'date','l':'日期'},{k:'done','l':'今日完成'},{k:'tomorrow','l':'明日计划'},{k:'blocker','l':'阻塞/需支持'}]},
  ],
  P006: [
    {key:'issue',  label:'问题', fields:[{k:'desc','l':'问题描述'},{k:'evidence','l':'证据/截图'},{k:'owner','l':'责任人'},{k:'due','l':'截止时间'},{k:'status','l':'状态'}]},
    {key:'change', label:'变更', fields:[{k:'desc','l':'变更内容'},{k:'impact','l':'工期/费用影响'},{k:'confirmed','l':'客户确认'},{k:'owner','l':'责任人'}]},
    {key:'version', label:'版本变更', fields:[{k:'date','l':'时间'},{k:'component','l':'组件（主控/RCS/CMS/RTAS/IWMS/UWB/相机/其他）'},{k:'change','l':'升级/变更内容'},{k:'result','l':'解决或引发什么问题'},{k:'serial','l':'车号/设备'},{k:'who','l':'执行人'}]},
  ],
  P007: [
    {key:'location',      label:'储位与区域', fields:[{k:'area','l':'区域'},{k:'code','l':'储位编号'},{k:'support','l':'support 值'},{k:'note','l':'说明'}]},
    {key:'task_template', label:'任务模板',   fields:[{k:'name','l':'模板名'},{k:'program','l':'对应程序(M1/M2/M3)'},{k:'usage','l':'使用场景'},{k:'params','l':'参数说明'}]},
    {key:'pda_rule',      label:'PDA 扫码规则', fields:[{k:'step','l':'操作步骤'},{k:'scan','l':'扫码内容'},{k:'rule','l':'解析规则'}]},
    {key:'qr_rule',       label:'二维码规则', fields:[{k:'position','l':'位置参数'},{k:'code','l':'编码值'},{k:'type','l':'类型码'},{k:'meaning','l':'含义'}]},
  ],
};

export default function Workbench({
  notionProjectId, projectTitle, onClose, notice, project,
  ws = null, onWsChange,
}:{
  notionProjectId: string;
  projectTitle: string;
  onClose: ()=>void;
  notice: (s:string)=>void;
  project?: {customer?:string|null; owner?:string|null; stage?:string|null; startDate?:string|null};
  ws?: {id:number; name:string; mode:string} | null;   // 当前工作线
  onWsChange?: (ws:{id:number;name:string;mode:string}|null)=>void; // 提供后顶部显示工作线切换条
}){
  const isTaskMode = ws && ws.mode === 'task';

  if(isTaskMode && ws) return <TaskWorkbench
    notionProjectId={notionProjectId} projectTitle={projectTitle} onClose={onClose}
    notice={notice} project={project} ws={ws} onWsChange={onWsChange} />;

  return <DeliveryWorkbench
    notionProjectId={notionProjectId} projectTitle={projectTitle} onClose={onClose}
    notice={notice} project={project} ws={ws} onWsChange={onWsChange} />;
}

// ============================================================
// 任务型工作线：任务指派 + 现场问题
// ============================================================
function TaskWorkbench({notionProjectId, projectTitle, onClose, notice, project, ws, onWsChange}:{
  notionProjectId:string; projectTitle:string; onClose:()=>void;
  notice:(s:string)=>void;
  project?: {customer?:string|null; owner?:string|null; stage?:string|null; startDate?:string|null};
  ws: {id:number;name:string;mode:string};
  onWsChange?: (ws:{id:number;name:string;mode:string}|null)=>void;
}){
  const [wsList,setWsList] = useState<{id:number;name:string;mode:string}[]>([]);
  const [counts,setCounts] = useState({task:0, issue:0});
  const [creating,setCreating] = useState(false);

  useEffect(()=>{
    (async()=>{
      const {data} = await supabase!.from('project_workstreams').select('id,name,mode')
        .eq('notion_project_id', notionProjectId).order('sort_order');
      if(data) setWsList(data.map(r=>({id:r.id as number, name:r.name as string, mode:r.mode as string})));
    })();
  },[notionProjectId]);

  async function createWs(name:string, mode:string){
    if(!name.trim()) return;
    const {data,error} = await supabase!.from('project_workstreams')
      .insert({notion_project_id:notionProjectId, name:name.trim(), mode})
      .select('id,name,mode').single();
    if(error){ notice('创建工作线失败：'+error.message); return; }
    setCreating(false);
    onWsChange?.(data as {id:number;name:string;mode:string});
    notice(`工作线「${name}」已创建`);
  }

  return <div className="dw">
    <button className="back" onClick={onClose}>← 返回项目</button>
    <div className="dwhead">
      <div>
        <span className="eyebrow">🛠 任务型工作线</span>
        <h1>{projectTitle} · {ws.name}</h1>
        <p className="dwsub">
          {project?.customer && <span>客户：{project.customer}</span>}
          {project?.owner && <span>负责人：{project.owner}</span>}
          <span>未完成任务 {counts.task}</span>
          <span>Open 问题 {counts.issue}</span>
        </p>
      </div>
    </div>

    {onWsChange && <div className="dwfactories">
      <span className="dwflabel">工作线</span>
      <button className={!ws?.id?'on':''} onClick={()=>onWsChange(null)}>项目总览</button>
      {wsList.map(w=><button key={w.id} className={ws.id===w.id?'on':''} onClick={()=>onWsChange(w)}>
        {w.mode==='delivery'?'📦 ':'🛠 '}{w.name}</button>)}
      {creating && <span className="wscreate">
        <input placeholder="新工作线名" onKeyDown={async e=>{
          if(e.key==='Enter'){
            const v=(e.target as HTMLInputElement).value;
            await createWs(v,'task');
          }}} />
        <button className="primary" onClick={async e=>{
          const inp=(e.currentTarget.previousSibling as HTMLInputElement);
          await createWs(inp.value,'task');
        }}>+ 任务型</button>
      </span>}
      {!creating && <button className="textlink" onClick={()=>setCreating(true)}>+ 添加工作线</button>}
    </div>}

    <p className="dwplainnote">
      这个工作线只做<b>任务指派</b>和<b>现场遗留问题追踪</b>，没有 P001–P008 交付物。
      适合纯设备销售 / 日常维护：卖出去的设备不对结果负责，只管把事派下去、把问题关掉。
    </p>

    <WorkitemsPanel notionProjectId={notionProjectId} wsId={ws.id} onCounts={setCounts}/>
  </div>;
}

// ============================================================
// 交付型工作线：P001–P008（原 V2 工作台 + 工作线切换 + doc 关联徽章）
// ============================================================
function DeliveryWorkbench({notionProjectId, projectTitle, onClose, notice, project, ws, onWsChange}:{
  notionProjectId:string; projectTitle:string; onClose:()=>void;
  notice:(s:string)=>void;
  project?: {customer?:string|null; owner?:string|null; stage?:string|null; startDate?:string|null};
  ws: {id:number;name:string;mode:string}|null;
  onWsChange?: (ws:{id:number;name:string;mode:string}|null)=>void;
}){
  const [rows,setRows] = useState<DeliverableRow[]>([]);
  const [entries,setEntries] = useState<EntryRow[]>([]);
  const [busy,setBusy] = useState(false);
  const [openCode,setOpenCode] = useState<DeliverableCode|null>(null);
  const [schemaMissing,setSchemaMissing] = useState(false);
  const [wsList,setWsList] = useState<{id:number;name:string;mode:string}[]>([]);
  const [creating,setCreating] = useState(false);
  const [renamingId,setRenamingId] = useState<number|null>(null);
  const [renaming,setRenaming] = useState('');
  const [moveTarget,setMoveTarget] = useState('project');
  const [wsBusy,setWsBusy] = useState(false);

  const wsId = ws && ws.mode==='delivery' ? ws.id : null;

  // 工作线清单（表不存在时静默降级为无工作线维度）
  async function loadWs(){
    if(!supabase || !onWsChange) return;
    const {data} = await supabase.from('project_workstreams').select('id,name,mode')
      .eq('notion_project_id', notionProjectId).order('sort_order');
    if(data) setWsList(data.map(r=>({id:r.id as number, name:r.name as string, mode:r.mode as string})));
  }
  useEffect(()=>{ loadWs(); },[notionProjectId, onWsChange]);

  // 工作线灵活管理：改名 / 删除(数据回项目级) / 批量改挂
  async function doRename(){
    const v = renaming.trim();
    if(renamingId===null || !v){ setRenaming(''); setRenamingId(null); return; }
    const {error} = await supabase!.from('project_workstreams').update({name:v}).eq('id',renamingId);
    setRenaming(''); setRenamingId(null);
    if(error){ notice('改名失败：'+error.message); return; }
    notice('工作线已改名'); await loadWs();
  }
  async function removeWs(w:{id:number;name:string;mode:string}){
    const msg = w.mode==='delivery'
      ? `删除工作线「${w.name}」？它名下的 P001–P008 交付物与明细将回到项目级（数据不丢失）。`
      : `删除工作线「${w.name}」？它名下的任务与工作项将一并删除，不可恢复。`;
    if(!window.confirm(msg)) return;
    const {error} = await supabase!.from('project_workstreams').delete().eq('id',w.id);
    if(error){ notice('删除失败：'+error.message); return; }
    if(ws?.id===w.id) onWsChange?.(null);
    notice(`工作线「${w.name}」已删除`); await loadWs(); load();
  }
  async function doMove(fromWs:number, toWs:number|null){
    setWsBusy(true);
    const r1 = await supabase!.from('project_deliverables').update({workstream_id:toWs})
      .eq('notion_project_id',notionProjectId).eq('workstream_id',fromWs);
    const r2 = await supabase!.from('deliverable_entries').update({workstream_id:toWs})
      .eq('notion_project_id',notionProjectId).eq('workstream_id',fromWs);
    setWsBusy(false);
    if(r1.error||r2.error){ notice('改挂失败：'+(r1.error?.message||r2.error?.message)); return; }
    notice(toWs===null?'条目已移到项目级':'条目已改挂'); load();
  }

  const hasWs = Boolean(onWsChange);

  async function load(){
    if(!supabase) return;
    setBusy(true);
    let q1 = supabase.from('project_deliverables').select('*').eq('notion_project_id', notionProjectId);
    let q2 = supabase.from('deliverable_entries').select('*').eq('notion_project_id', notionProjectId).order('sort_order');
    if(wsId) q1 = q1.eq('workstream_id', wsId);
    if(wsId) q2 = q2.eq('workstream_id', wsId);
    const {data,error} = await q1;
    const {data:eData} = await q2;
    setBusy(false);
    if(error){
      if(/schema cache|does not exist|Could not find the table/i.test(error.message)){
        setSchemaMissing(true);
      } else notice(error.message);
      return;
    }
    setSchemaMissing(false);
    if(!data || data.length === 0){
      const seed = DELIVERABLES.map(d=>({
        notion_project_id:notionProjectId, code:d.code, status:'未开始',
        workstream_id: wsId,
      }));
      const {error:e2} = await supabase.from('project_deliverables').insert(seed);
      if(e2){ notice('初始化交付物失败：'+e2.message); return; }
      const againQ = supabase.from('project_deliverables').select('*').eq('notion_project_id', notionProjectId);
      const {data:again} = await (wsId? againQ.eq('workstream_id', wsId) : againQ);
      setRows((again||[]) as DeliverableRow[]);
    } else {
      setRows(data as DeliverableRow[]);
    }
    setEntries((eData||[]) as EntryRow[]);
  }
  useEffect(()=>{ load(); },[notionProjectId, wsId]);

  // 关联工作项（doc_code → P00x 徽章）
  const [docCounts,setDocCounts] = useState<Record<string,{task:number;issue:number}>>({});
  useEffect(()=>{
    if(!supabase) return;
    (async()=>{
      const q: any = supabase.from('project_workitems').select('doc_code,kind,status')
        .eq('notion_project_id', notionProjectId).not('doc_code','is',null);
      if(wsId) q.eq('workstream_id', wsId);
      const {data} = await q;
      const acc: Record<string,{task:number;issue:number}> = {};
      for(const it of (data||[])){
        const d = it.doc_code as string;
        if(!acc[d]) acc[d] = {task:0, issue:0};
        const open = it.kind==='task' ? it.status!=='done' : it.status!=='Closed';
        if(open) acc[d][it.kind as 'task'|'issue']++;
      }
      setDocCounts(acc);
    })();
  },[notionProjectId, wsId]);

  const gates = useMemo(()=>computeGates(rows),[rows]);
  const stage = useMemo(()=>currentStage(rows),[rows]);
  const next = useMemo(()=>nextAction(rows),[rows]);
  const confirmed = rows.filter(r=>r.status==='已确认').length;

  async function setStatus(code:DeliverableCode, status:string){
    if(!supabase) return;
    if(status === '已确认'){
      const meta = DELIVERABLES.find(d=>d.code===code)!;
      const row = rows.find(r=>r.code===code);
      const miss = missingRequired(meta, (row?.content||{}) as Record<string,unknown>);
      if(miss.length){
        notice(`还差 ${miss.length} 项必填：${miss.join('、')}`);
        return;
      }
    }
    const patch:Record<string,unknown> = {status};
    if(status==='已确认') patch.confirmed_at = new Date().toISOString();
    const upQ = supabase.from('project_deliverables')
      .update(patch).eq('notion_project_id',notionProjectId).eq('code',code);
    const stQ = wsId ? upQ.eq('workstream_id', wsId) : upQ;
    const {error} = await stQ;
    if(error){ notice(error.message); return; }
    setRows(prev=>prev.map(r=>r.code===code?{...r,status}:r));
    notice(status==='已确认' ? `${code} 已确认` : `${code} 状态改为「${status}」`);
  }

  const nextMeta = next ? DELIVERABLES.find(d=>d.code===next.code)! : null;
  const wsName = ws && ws.mode==='delivery' ? ws.name : null;

  return <div className="dw">
    <button className="back" onClick={onClose}>← 返回项目</button>

    <div className="dwhead">
      <div>
        <span className="eyebrow">📦 P001–P008 · 交付型工作线{wsName? ' · '+wsName : ''}</span>
        <h1>{projectTitle}{wsName? ' · '+wsName : ''}</h1>
        <p className="dwsub">
          {project?.customer && <span>客户：{project.customer}</span>}
          {project?.owner && <span>负责人：{project.owner}</span>}
          {project?.stage && <span>阶段：{project.stage}</span>}
          <span>已确认 {confirmed}/{DELIVERABLES.length}</span>
        </p>
      </div>
    </div>

    {/* 工作线切换（灵活管理：随时新建 / 改名 / 改挂 / 删除） */}
    {hasWs && onWsChange && <div className="dwfactories">
      <span className="dwflabel">工作线（随时可切换 · 改名 / 改挂 / 删除）</span>
      <button className={!ws?.id?'on':''} onClick={()=>onWsChange(null)}>项目级</button>
      {wsList.map(w=>(
        <span key={w.id} className="wsgrp">
          <button className={ws?.id===w.id?'on':''} onClick={()=>onWsChange(w)}>
            {w.mode==='delivery'?'📦 ':'🛠 '}{w.name}</button>
          <button className="wsx" title="改名" onClick={()=>{setRenaming(w.name);setRenamingId(w.id)}}>✎</button>
          <button className="wsx" title="删除（交付物/明细回到项目级）" onClick={()=>removeWs(w)}>×</button>
        </span>
      ))}
      {creating && <span className="wscreate">
        <input placeholder="新工作线名（回车=交付型）" onKeyDown={async e=>{
          if(e.key==='Enter'){
            const v=(e.target as HTMLInputElement).value;
            if(!v.trim()) return;
            const {data,error} = await supabase!.from('project_workstreams')
              .insert({notion_project_id:notionProjectId, name:v.trim(), mode:'delivery'})
              .select('id,name,mode').single();
            if(error) notice('创建工作线失败：'+error.message);
            else { setCreating(false); onWsChange(data as any); notice(`工作线「${v}」已创建`); }
          }}} />
      </span>}
      {renamingId!==null && <span className="wscreate">
        <input autoFocus value={renaming} placeholder="新名字（回车保存 / Esc 取消）"
          onChange={e=>setRenaming(e.target.value)}
          onKeyDown={async e=>{
            if(e.key==='Enter') await doRename();
            if(e.key==='Escape'){ setRenaming(''); setRenamingId(null); }
          }} />
      </span>}
      {!creating && renamingId===null && <button className="textlink" onClick={()=>setCreating(true)}>+ 添加工作线</button>}
      {wsId && <span className="wsmove">
        <span className="wsmovelabel">当前工作线条目改挂到：</span>
        <select value={moveTarget} onChange={e=>setMoveTarget(e.target.value)}>
          <option value="project">项目级（不挂工作线）</option>
          {wsList.filter(w=>w.id!==wsId).map(w=><option key={w.id} value={w.id}>{w.mode==='delivery'?'📦 ':'🛠 '}{w.name}</option>)}
        </select>
        <button className="outline" disabled={wsBusy} onClick={()=>doMove(wsId, moveTarget==='project'?null:parseInt(moveTarget))}>
          {wsBusy?'改挂中…':'改挂'}
        </button>
      </span>}
    </div>}

    {/* 现在该做这个 */}
    {nextMeta && next && <div className="dwnext" onClick={()=>setOpenCode(next.code)}>
      <div className="dwnleft">
        <span className="dwnlabel">现在该做</span>
        <b>{next.code} · {next.name}</b>
        <span className="dwnwhen">{nextMeta.when}</span>
      </div>
      <div className="dwnright">
        <span className="dwnwhy">{next.why}</span>
        <span className="dwngo">去填写 →</span>
      </div>
    </div>}
    {!nextMeta && <div className="dwnext done">
      <div className="dwnleft"><span className="dwnlabel">全部完成</span><b>八份文件均已确认</b></div>
      <div className="dwnright"><span className="dwnwhy">项目可以进入关闭流程</span></div>
    </div>}

    {/* 阶段进度 */}
    <div className="dwstages">
      {STAGES.map(s=>(
        <div key={s.n} className={'dwstage'+(stage===s.n?' cur':'')+(stage>s.n?' done':'')}>
          <i>{String(s.n).padStart(2,'0')}</i>
          <b>{s.name}</b>
          <span>{s.codes.join(' · ')}</span>
        </div>
      ))}
    </div>

    {/* GATE 门禁 */}
    <div className="dwgates">
      {gates.map(g=>(
        <div key={g.gate} className={'dwgate '+g.state}>
          <div className="ghead">
            <span className={'dot '+g.state}/>
            <b>GATE {g.gate}</b>
            <span className="gstate">{g.state==='pass'?'已满足':g.state==='partial'?'需判断':'未满足'}</span>
          </div>
          <div className="glabel">{g.label}</div>
          <div className="greason">{g.reason}</div>
        </div>
      ))}
    </div>

    {schemaMissing && <div className="dwschema">
      <b>数据库表尚未创建</b>
      <p>页面已就绪，但交付物表还不存在，联系管理员执行迁移 SQL。</p>
    </div>}

    {/* 八份文件，按阶段分组 */}
    {STAGES.map(s=>(
      <section key={s.n} className="dwgroup">
        <div className="dwgrouphead">
          <h2>{String(s.n).padStart(2,'0')} · {s.name}</h2>
          <span>责任：{s.owner}</span>
        </div>
        <div className="dwcards">
          {s.codes.map(code=>{
            const meta = DELIVERABLES.find(d=>d.code===code)!;
            const row = rows.find(r=>r.code===code);
            const status = row?.status ?? '未开始';
            const ents = entries.filter(e=>e.code===code);
            const miss = missingRequired(meta, (row?.content||{}) as Record<string,unknown>);
            const reqTotal = meta.fields.filter(f=>f.required).length;
            const dc = docCounts[code];
            return <button key={code} className={'dwcard '+statusClass(status)} onClick={()=>setOpenCode(code)}>
              <div className="dctop">
                <code>{code}</code>
                <span className={'dlvstatus '+statusClass(status)}>{status}</span>
              </div>
              <b>{meta.name}</b>
              <p className="dcplain">{meta.plain}</p>
              {row?.content && typeof row.content === 'object' && Object.values(row.content).some(v => String(v ?? '').trim()) && (
                <p className="dcfilled">{firstFilled(row.content)}</p>
              )}
              <div className="dcmeta">
                <span>{meta.when}</span>
                {reqTotal>0 && <span className={miss.length?'dcreq miss':'dcreq'}>
                  {miss.length ? `缺 ${miss.length}/${reqTotal} 必填` : `必填 ${reqTotal} 项已齐`}
                </span>}
                {ENTRY_CATEGORIES[code] && <span>{ents.length} 条明细</span>}
                {dc && (dc.task>0 || dc.issue>0) && <span className="dcworkitems" title="关联的未完成任务/问题">
                  ↳ {dc.task} 任务 · {dc.issue} 问题
                </span>}
              </div>
            </button>;
          })}
        </div>
      </section>
    ))}

    {openCode && <DeliverableDrawer
      code={openCode}
      meta={DELIVERABLES.find(d=>d.code===openCode)!}
      row={rows.find(r=>r.code===openCode)}
      entries={entries.filter(e=>e.code===openCode)}
      notionProjectId={notionProjectId}
      wsId={wsId}
      docCounts={docCounts[openCode] || {task:0,issue:0}}
      onClose={()=>setOpenCode(null)}
      onStatus={s=>setStatus(openCode,s)}
      onReload={load}
      notice={notice}
    />}
    {busy && <div className="loadingbar"/>}
  </div>;
}

// ---- 取第一个有内容的字段做卡片摘要 ----
function firstFilled(content: Record<string, unknown>): string {
  for (const v of Object.values(content)) {
    const t = String(v ?? '').trim();
    if (t && v !== true) return t.length > 64 ? t.slice(0, 64) + '…' : t;
  }
  return '';
}

// ---- 抽屉：单份文件的详情编辑 ----
function DeliverableDrawer({
  code, meta, row, entries, notionProjectId, wsId = null, docCounts, onClose, onStatus, onReload, notice,
}:{
  code: DeliverableCode; meta: DeliverableMeta; row?: DeliverableRow;
  entries: EntryRow[]; notionProjectId: string; wsId: number|null;
  docCounts: {task:number; issue:number};
  onClose: ()=>void; onStatus:(s:string)=>void; onReload:()=>void;
  notice:(s:string)=>void;
}){
  const [content,setContent] = useState<Record<string,unknown>>(row?.content||{});
  const [saving,setSaving] = useState(false);
  const [showDetail,setShowDetail] = useState(false);
  const cats = ENTRY_CATEGORIES[code];
  const miss = missingRequired(meta, content);

  async function saveContent(){
    if(!supabase) return;
    setSaving(true);
    const upQ = supabase.from('project_deliverables')
      .update({content}).eq('notion_project_id',notionProjectId).eq('code',code);
    const upF = wsId !== null ? upQ.eq('workstream_id', wsId) : upQ;
    const {error} = await upF;
    setSaving(false);
    if(error) notice(error.message);
    else { notice(`${code} 已保存`); onReload(); }
  }

  return <div className="overlay" onClick={e=>{if(e.target===e.currentTarget)onClose()}}>
    <div className="drawer">
      <div className="modalhead">
        <div>
          <span className="eyebrow">{code} · {meta.timing}</span>
          <h2>{meta.name}</h2>
        </div>
        <button type="button" className="icon" onClick={onClose}>×</button>
      </div>

      <div className="dbody">
        <div className="dplain">{meta.plain}</div>
        <div className="dnote">
          <div><b>什么时候做</b><span>{meta.when}</span></div>
          <div><b>谁负责</b><span>{meta.owner}</span></div>
        </div>
        {meta.pitfall && <div className="dpit">⚠ <b>最容易出问题</b>：{meta.pitfall}</div>}

        {/* 状态 */}
        <div className="dsec">
          <h3>状态</h3>
          <div className="dstatuses">
            {STATUSES.map(s=><button key={s}
              className={'dstatbtn'+(row?.status===s?' on':'')}
              onClick={()=>onStatus(s)}>{s}</button>)}
          </div>
          {miss.length>0 && <p className="dmiss">还差 {miss.length} 项必填：{miss.join('、')}</p>}
          {row?.confirmed_at && <p className="dhint">确认时间：{String(row.confirmed_at).slice(0,19).replace('T',' ')}</p>}
        </div>

        {/* 核心字段 */}
        {meta.fields.length>0 && <div className="dsec">
          <h3>填写内容 <span className="dreqcount">
            {meta.fields.filter(f=>f.required).length} 项必填 / 共 {meta.fields.length} 项
          </span></h3>
          <div className="dfields">
            {meta.fields.map(f=>{
              const isMiss = f.required && (f.type==='check' ? content[f.key]!==true : !String(content[f.key]??'').trim());
              return <label key={f.key} className={(f.type==='textarea'?'wide ':'')+(isMiss?'dfield-miss':'')}>
                <span>{f.label}{f.required && <em className="dreq">*</em>}</span>
                {f.type==='check'
                  ? <input type="checkbox" checked={Boolean(content[f.key])}
                      onChange={e=>setContent({...content,[f.key]:e.target.checked})}/>
                  : f.type==='textarea'
                    ? <textarea value={String(content[f.key]??'')} rows={3}
                        onChange={e=>setContent({...content,[f.key]:e.target.value})}/>
                    : <input value={String(content[f.key]??'')}
                        onChange={e=>setContent({...content,[f.key]:e.target.value})}/>}
                {f.hint && <small className="dhintline">{f.hint}</small>}
              </label>;
            })}
          </div>
          <button className="primary" disabled={saving} onClick={saveContent}>{saving?'保存中…':'保存内容'}</button>
        </div>}

        {/* 明细：折叠 */}
        {cats && <div className="dsec">
          <button className="dtoggle" onClick={()=>setShowDetail(v=>!v)}>
            {showDetail?'▾':'▸'} 明细记录（{entries.length} 条）
          </button>
          {showDetail && <EntrySection
            code={code} cats={cats} entries={entries}
            notionProjectId={notionProjectId} wsId={wsId}
            onReload={onReload} notice={notice}/>}
        </div>}

        {/* 关联工作项（任务/问题 → P00x） */}
        <div className="dsec">
          <h3>关联任务与问题 <span className="dreqcount">
            {docCounts.task>0 || docCounts.issue>0
              ? `未关闭：${docCounts.task} 任务 · ${docCounts.issue} 问题`
              : '无未关闭项'}
          </span></h3>
          <p className="dhintline">在这里新建的任务/问题会自动挂到 {code} 上；
            在工作线任务面板新建时也可指定关联文档。点「管理」跳转工作线任务面板。</p>
        </div>
      </div>
    </div>
  </div>;
}

// ---- 明细区（P004 / P005 / P006 / P007）----
function EntrySection({code,cats,entries,notionProjectId,wsId,onReload,notice}:{
  code: string;
  cats: {key:string;label:string;fields:{k:string;l:string}[]}[];
  entries: EntryRow[]; notionProjectId: string; wsId: number|null;
  onReload:()=>void; notice:(s:string)=>void;
}){
  const [cat,setCat] = useState(cats[0].key);
  const [draft,setDraft] = useState<Record<string,string>>({});
  const [busy,setBusy] = useState(false);
  const [showAll,setShowAll] = useState(false);
  const [statusFilter,setStatusFilter] = useState('');
  const cur = cats.find(c=>c.key===cat)!;
  const filtered = entries.filter(e=>e.category===cat).filter(e=>{
    if(!statusFilter) return true;
    const st = String(e.payload?.status ?? '');
    return statusFilter==='Open' ? st!=='Close' : st==='Close';
  });

  async function add(){
    if(!supabase) return;
    setBusy(true);
    const ins = supabase.from('deliverable_entries').insert({
      notion_project_id:notionProjectId, code, category:cat,
      payload:draft, sort_order:entries.length, workstream_id: wsId,
    });
    const {error} = await ins;
    setBusy(false);
    if(error) notice(error.message);
    else { setDraft({}); notice('已添加'); onReload(); }
  }
  async function del(id:string){
    if(!supabase) return;
    const {error} = await supabase.from('deliverable_entries').delete().eq('id',id);
    if(error) notice(error.message); else { notice('已删除'); onReload(); }
  }

  return <div className="dentrywrap">
    <div className="dtabs">
      {cats.map(c=><button key={c.key} className={cat===c.key?'on':''} onClick={()=>{setCat(c.key);setDraft({})}}>{c.label}</button>)}
    </div>

    <div className="dfields">
      {cur.fields.map(f=>(
        <label key={f.k}>
          <span>{f.l}</span>
          <input value={draft[f.k]??''} onChange={e=>setDraft({...draft,[f.k]:e.target.value})}/>
        </label>
      ))}
    </div>
    <button className="primary" disabled={busy} onClick={add}>{busy?'添加中…':'+ 添加一条'}</button>

    <div className="dentrylist">
      {code==='P006' && entries.filter(e=>e.category==='issue').length>10 && (
        <div className="dentryfilter">
          <button className={statusFilter===''?'on':''} onClick={()=>setStatusFilter('')}>全部 {entries.filter(e=>e.category==='issue').length}</button>
          <button className={statusFilter==='Open'?'on':''} onClick={()=>setStatusFilter('Open')}>Open {entries.filter(e=>e.category==='issue'&&String(e.payload?.status??'')!=='Close').length}</button>
          <button className={statusFilter==='Close'?'on':''} onClick={()=>setStatusFilter('Close')}>Close {entries.filter(e=>e.category==='issue'&&String(e.payload?.status??'')==='Close').length}</button>
        </div>
      )}
      {(showAll?filtered:filtered.slice(0,50)).map(e=>(
        <div className="dentry" key={e.id}>
          <div className="dentrybody">
            {Object.entries(e.payload).filter(([,v])=>v).map(([k,v])=>{
              const lb = cur.fields.find(f=>f.k===k)?.l ?? k;
              return <span key={k}><i>{lb}</i>{String(v)}</span>;
            })}
          </div>
          <button className="textdanger" onClick={()=>del(e.id)}>删除</button>
        </div>
      ))}
      {filtered.length>50 && !showAll && (
        <button className="textlink" onClick={()=>setShowAll(true)}>显示全部 {filtered.length} 条（当前 50）</button>
      )}
      {filtered.length===0 && <p className="dhint">该分类暂无记录</p>}
    </div>
  </div>;
}

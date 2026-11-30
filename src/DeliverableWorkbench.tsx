// ============================================================
// P001–P008 项目交付物工作台 —— UI 层（简化版 V2）
//
// 简化点：
//   1. 顶部一条「现在该做这个」横幅（不再让用户自己判断）
//   2. 八份文件卡片只显示：编号 / 名称 / 一句话白话 / 状态
//   3. 打开抽屉第一屏只有 3–4 个核心输入框（必填带 * ）
//   4. 必填未填 → 不允许标记「已确认」，直接告诉缺哪几项
//   5. 明细（P004/P005/P006/P007）收在抽屉下方，不占首屏
//   6. 项目基本信息（项目名/客户/负责人）由项目带出，不重复填
// ============================================================
import {useEffect, useMemo, useState} from 'react';
import {supabase} from './supabase';
import './deliverables.css';
import {
  DELIVERABLES, STAGES, computeGates, currentStage, missingRequired, nextAction,
  type DeliverableCode, type DeliverableMeta, type DeliverableRow, type EntryRow,
} from './deliverables';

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
  ],
  P007: [
    {key:'location',      label:'储位与区域', fields:[{k:'area','l':'区域'},{k:'code','l':'储位编号'},{k:'support','l':'support 值'},{k:'note','l':'说明'}]},
    {key:'task_template', label:'任务模板',   fields:[{k:'name','l':'模板名'},{k:'program','l':'对应程序(M1/M2/M3)'},{k:'usage','l':'使用场景'},{k:'params','l':'参数说明'}]},
    {key:'pda_rule',      label:'PDA 扫码规则', fields:[{k:'step','l':'操作步骤'},{k:'scan','l':'扫码内容'},{k:'rule','l':'解析规则'}]},
    {key:'qr_rule',       label:'二维码规则', fields:[{k:'position','l':'位置参数'},{k:'code','l':'编码值'},{k:'type','l':'类型码'},{k:'meaning','l':'含义'}]},
  ],
};

export default function DeliverableWorkbench({
  notionProjectId, projectTitle, onClose, notice, project,
  factory = null, onFactoryChange,
}:{
  notionProjectId: string;
  projectTitle: string;
  onClose: ()=>void;
  notice: (s:string)=>void;
  project?: {customer?:string|null; owner?:string|null; stage?:string|null; startDate?:string|null};
  factory?: string|null;            // 当前工厂（null=项目级/全部）
  onFactoryChange?: (f:string|null)=>void;   // 提供后顶部显示工厂切换条
}){
  const [rows,setRows] = useState<DeliverableRow[]>([]);
  const [entries,setEntries] = useState<EntryRow[]>([]);
  const [busy,setBusy] = useState(false);
  const [openCode,setOpenCode] = useState<DeliverableCode|null>(null);
  const [schemaMissing,setSchemaMissing] = useState(false);
  const [factories,setFactories] = useState<string[]>([]);

  // 工厂清单（表不存在时静默降级为无工厂维度）
  useEffect(()=>{
    if(!supabase || !onFactoryChange) return;
    (async()=>{
      const {data} = await supabase.from('project_factories')
        .select('name').eq('notion_project_id', notionProjectId).order('sort_order');
      if(data && data.length) setFactories(data.map(r=>r.name as string));
    })();
  },[notionProjectId, onFactoryChange]);

  const hasFactory = Boolean(onFactoryChange) && (factories.length>0 || Boolean(factory));

  async function load(){
    if(!supabase) return;
    setBusy(true);
    let q1 = supabase.from('project_deliverables')
      .select('*').eq('notion_project_id', notionProjectId);
    let q2 = supabase.from('deliverable_entries')
      .select('*').eq('notion_project_id', notionProjectId).order('sort_order');
    if(hasFactory) q1 = q1.is('factory', factory ?? null);
    if(hasFactory) q2 = q2.is('factory', factory ?? null);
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
      const seed = DELIVERABLES.map(d=>({notion_project_id:notionProjectId, code:d.code, status:'未开始', factory: hasFactory? factory: null}));
      const {error:e2} = await supabase.from('project_deliverables').insert(seed);
      if(e2){ notice('初始化交付物失败：'+e2.message); return; }
      const againQ = supabase.from('project_deliverables')
        .select('*').eq('notion_project_id', notionProjectId);
      const {data:again} = await (hasFactory? againQ.is('factory', factory ?? null) : againQ);
      setRows((again||[]) as DeliverableRow[]);
    } else {
      setRows(data as DeliverableRow[]);
    }
    setEntries((eData||[]) as EntryRow[]);
  }
  useEffect(()=>{ load(); },[notionProjectId, factory]);

  const gates = useMemo(()=>computeGates(rows),[rows]);
  const stage = useMemo(()=>currentStage(rows),[rows]);
  const next = useMemo(()=>nextAction(rows),[rows]);
  const confirmed = rows.filter(r=>r.status==='已确认').length;

  async function setStatus(code:DeliverableCode, status:string){
    if(!supabase) return;
    // 必填校验：标记已确认前检查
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
    const stQ = hasFactory ? upQ.is('factory', factory ?? null) : upQ;
    const {error} = await stQ;
    if(error){ notice(error.message); return; }
    setRows(prev=>prev.map(r=>r.code===code?{...r,status}:r));
    notice(status==='已确认' ? `${code} 已确认` : `${code} 状态改为「${status}」`);
  }

  const nextMeta = next ? DELIVERABLES.find(d=>d.code===next.code)! : null;

  return <div className="dw">
    <button className="back" onClick={onClose}>← 返回项目</button>

    <div className="dwhead">
      <div>
        <span className="eyebrow">P001–P008 · 交付物{factory? ' · '+factory : ''}</span>
        <h1>{projectTitle}{factory? ' · '+factory : ''}</h1>
        <p className="dwsub">
          {project?.customer && <span>客户：{project.customer}</span>}
          {project?.owner && <span>负责人：{project.owner}</span>}
          {project?.stage && <span>阶段：{project.stage}</span>}
          <span>已确认 {confirmed}/{DELIVERABLES.length}</span>
        </p>
      </div>
    </div>

    {/* 工厂切换（三级结构：项目 → 工厂 → P001-008） */}
    {hasFactory && onFactoryChange && <div className="dwfactories">
      <span className="dwflabel">工厂</span>
      <button className={!factory?'on':''} onClick={()=>onFactoryChange(null)}>全部</button>
      {factories.map(f=><button key={f} className={factory===f?'on':''} onClick={()=>onFactoryChange(f)}>{f}</button>)}
    </div>}

    {/* 现在该做这个 —— 替代让用户自己找 */}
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

    {/* 阶段进度（一条横线，不占大块） */}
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
      <p>页面已就绪，但 <code>project_deliverables</code> / <code>deliverable_entries</code> 两张表还不存在。</p>
      <p>请在 Supabase Dashboard → SQL Editor 执行 <code>supabase/migration_v1_2_deliverables.sql</code>，执行后刷新本页。</p>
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
      factory={hasFactory? factory: null}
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
  code, meta, row, entries, notionProjectId, factory = null, onClose, onStatus, onReload, notice,
}:{
  code: DeliverableCode; meta: DeliverableMeta; row?: DeliverableRow;
  entries: EntryRow[]; notionProjectId: string; factory: string|null;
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
    const upF = factory !== null ? upQ.is('factory', factory) : upQ;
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
        {/* 一句话白话 + 时机（替代原来的"必须写明的内容"清单） */}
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

        {/* 核心字段（第一屏就这些） */}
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

        {/* 明细：折叠，不占首屏 */}
        {cats && <div className="dsec">
          <button className="dtoggle" onClick={()=>setShowDetail(v=>!v)}>
            {showDetail?'▾':'▸'} 明细记录（{entries.length} 条）
          </button>
          {showDetail && <EntrySection
            code={code} cats={cats} entries={entries}
            notionProjectId={notionProjectId} factory={factory}
            onReload={onReload} notice={notice}/>}
        </div>}
      </div>
    </div>
  </div>;
}

// ---- 明细区（P004 / P005 / P006 / P007）----
function EntrySection({code,cats,entries,notionProjectId,factory,onReload,notice}:{
  code: string;
  cats: {key:string;label:string;fields:{k:string;l:string}[]}[];
  entries: EntryRow[]; notionProjectId: string; factory: string|null;
  onReload:()=>void; notice:(s:string)=>void;
}){
  const [cat,setCat] = useState(cats[0].key);
  const [draft,setDraft] = useState<Record<string,string>>({});
  const [busy,setBusy] = useState(false);
  const [showAll,setShowAll] = useState(false);
  const [statusFilter,setStatusFilter] = useState('');
  const cur = cats.find(c=>c.key===cat)!;
  // P006 问题明细：按状态筛选（数据量大时默认只看 Open）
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
      payload:draft, sort_order:entries.length, factory,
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

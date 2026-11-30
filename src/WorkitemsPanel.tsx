// ============================================================
// 工作项面板 —— 任务型工作线的主轴 / 交付型工作线的关联视图
//   kind=task  : 任务指派（待办→进行中→已完成）
//   kind=issue : 现场问题（Open→Working→Waiting→Closed 四列看板）
// doc_code: 可选关联 P001-P008（双向可见，由父组件在卡片/抽屉聚合）
// ============================================================
import {useEffect, useMemo, useState} from 'react';
import {supabase} from './supabase';
import {DELIVERABLES} from './deliverables';
import './deliverables.css';

export type WorkItem = {
  id:number; notion_project_id:string; workstream_id:number|null;
  doc_code:string|null; kind:'task'|'issue'; title:string;
  assignee:string|null; due:string|null; status:string;
  note:string|null; created_at:string;
};

export const TASK_STATUSES = ['todo','doing','done'];
export const ISSUE_STATUSES = ['Open','Working','Waiting','Closed'];
export const TASK_STATUS_LABEL:Record<string,string> = {todo:'待办',doing:'进行中',done:'已完成'};
export const ISSUE_STATUS_LABEL:Record<string,string> = {Open:'Open',Working:'处理中',Waiting:'等待',Closed:'关闭'};

export const OPEN_ISSUE = (s:string) => s !== 'Closed';
export const OPEN_TASK = (s:string) => s !== 'done';

export default function WorkitemsPanel({
  notionProjectId, wsId, docLink = false,
  onCounts,
}:{
  notionProjectId:string; wsId:number;
  docLink?: boolean;               // delivery 型工作线：显示 P00x 关联
  onCounts?: (c:{task:number; issue:number})=>void;  // 报未完成数给父级卡片
}){
  const [items,setItems] = useState<WorkItem[]>([]);
  const [tab,setTab] = useState<'task'|'issue'>('task');
  const [docFilter,setDocFilter] = useState('');
  const [busy,setBusy] = useState(false);

  useEffect(()=>{
    (async()=>{
      let q = supabase!.from('project_workitems').select('*')
        .eq('notion_project_id', notionProjectId).eq('workstream_id', wsId)
        .order('created_at',{ascending:false});
      if(docFilter) q = q.eq('doc_code', docFilter);
      const {data} = await q;
      setItems((data||[]) as WorkItem[]);
    })();
  },[notionProjectId, wsId, docFilter]);

  const tasks = items.filter(i=>i.kind==='task');
  const issues = items.filter(i=>i.kind==='issue');
  useEffect(()=>{
    onCounts?.({
      task: tasks.filter(t=>OPEN_TASK(t.status)).length,
      issue: issues.filter(i=>OPEN_ISSUE(i.status)).length,
    });
  },[tasks, issues]);

  async function add(kind:'task'|'issue', title:string, assignee:string, due:string, doc_code:string){
    if(!title.trim()) return;
    const {error} = await supabase!.from('project_workitems').insert({
      notion_project_id:notionProjectId, workstream_id:wsId, doc_code:doc_code||null,
      kind, title:title.trim(), assignee:assignee.trim()||null,
      due: due||null, status: kind==='task'?'todo':'Open',
    });
    if(error) alert(error.message);
    else loadAgain();
  }
  async function setStatus(id:number, status:string){
    const {error} = await supabase!.from('project_workitems').update({status}).eq('id',id);
    if(error) alert(error.message);
    else loadAgain();
  }
  function loadAgain(){
    setBusy(true);
    (async()=>{
      const {data} = await supabase!.from('project_workitems').select('*')
        .eq('notion_project_id', notionProjectId).eq('workstream_id', wsId)
        .order('created_at',{ascending:false});
      setItems((data||[]) as WorkItem[]);
      setBusy(false);
    })();
  }

  return <div className="wip">
    <div className="wiptabs">
      <button className={tab==='task'?'on':''} onClick={()=>setTab('task')}>
        任务指派 <b>{tasks.length}</b>
      </button>
      <button className={tab==='issue'?'on':''} onClick={()=>setTab('issue')}>
        现场问题 <b>{issues.length}</b>
      </button>
      {docLink && <span className="wipdocfilter">
        按文档
        <select value={docFilter} onChange={e=>setDocFilter(e.target.value)}>
          <option value="">全部</option>
          {DELIVERABLES.map(d=><option key={d.code} value={d.code}>{d.code}</option>)}
        </select>
      </span>}
    </div>

    {tab==='task' && <TaskList
      items={tasks} onAdd={(t,w,d,dc)=>add('task',t,w,d,dc)} onStatus={setStatus} />}
    {tab==='issue' && <IssueBoard
      items={issues} onAdd={(t,w,d,dc)=>add('issue',t,w,d,dc)} onStatus={setStatus} />}
    {busy && <div className="loadingbar"/>}
  </div>;
}

// ---- 任务列表 ----
function TaskList({items,onAdd,onStatus}:{
  items:WorkItem[];
  onAdd:(title:string,assignee:string,due:string,doc:string)=>void;
  onStatus:(id:number,status:string)=>void;
}){
  const [title,setTitle] = useState(''); const [who,setWho] = useState('');
  const [due,setDue] = useState(''); const [doc,setDoc] = useState('');
  const add = ()=>{ onAdd(title,who,due,doc); setTitle(''); setWho(''); setDue(''); setDoc(''); };
  return <div className="wiptasklist">
    <div className="wiadd">
      <input placeholder="任务标题" value={title} onChange={e=>setTitle(e.target.value)}
        onKeyDown={e=>e.key==='Enter'&&add()} />
      <input placeholder="负责人" value={who} onChange={e=>setWho(e.target.value)}
        onKeyDown={e=>e.key==='Enter'&&add()} style={{width:120}} />
      <input type="date" value={due} onChange={e=>setDue(e.target.value)} style={{width:150}} />
      <select value={doc} onChange={e=>setDoc(e.target.value)} style={{width:100}} title="关联到 P001-P008（可选）">
        <option value="">不关联</option>
        {DELIVERABLES.map(d=><option key={d.code} value={d.code}>{d.code}</option>)}
      </select>
      <button className="primary" onClick={add}>添加</button>
    </div>
    {items.length===0 && <p className="wie">暂无任务。把要人跟进的事加进来（谁、做什么、什么时候）。{doc && '可关联到 P001-008。'}</p>}
    {items.map(it=><div key={it.id} className={'witrow'+(it.status==='done'?' done':'')}>
      <select value={it.status} onChange={e=>onStatus(it.id, e.target.value)}>
        {TASK_STATUSES.map(s=><option key={s} value={s}>{TASK_STATUS_LABEL[s]}</option>)}
      </select>
      <b className="wit-title">{it.title}</b>
      {it.doc_code && <code className="wipdoctag">{it.doc_code}</code>}
      <span className="wit-meta">{it.assignee && <span>👤 {it.assignee}</span>}
        {it.due && <span>⏰ {it.due}</span>}</span>
    </div>)}
  </div>;
}

// ---- 问题四列看板 ----
function IssueBoard({items,onAdd,onStatus}:{
  items:WorkItem[];
  onAdd:(title:string,assignee:string,due:string,doc:string)=>void;
  onStatus:(id:number,status:string)=>void;
}){
  const [title,setTitle] = useState(''); const [who,setWho] = useState('');
  const [due,setDue] = useState(''); const [doc,setDoc] = useState('');
  const add = ()=>{ onAdd(title,who,due,doc); setTitle(''); setWho(''); setDue(''); setDoc(''); };
  const byStatus = (s:string)=>items.filter(i=>i.status===s);
  return <div className="wiaddfull">
    <div className="wiadd">
      <input placeholder="问题描述" value={title} onChange={e=>setTitle(e.target.value)}
        onKeyDown={e=>e.key==='Enter'&&add()} />
      <input placeholder="责任人" value={who} onChange={e=>setWho(e.target.value)}
        onKeyDown={e=>e.key==='Enter'&&add()} style={{width:120}} />
      <input type="date" value={due} onChange={e=>setDue(e.target.value)} style={{width:150}} />
      <select value={doc} onChange={e=>setDoc(e.target.value)} style={{width:100}} title="关联到 P001-P008（可选）">
        <option value="">不关联</option>
        {DELIVERABLES.map(d=><option key={d.code} value={d.code}>{d.code}</option>)}
      </select>
      <button className="primary" onClick={add}>添加问题</button>
    </div>
    <div className="wiiboard">
      {ISSUE_STATUSES.map(s=>(
        <div key={s} className={'wiicol'+s}>
          <div className="wiicolhead">{ISSUE_STATUS_LABEL[s]} <b>{byStatus(s).length}</b></div>
          {byStatus(s).map(it=>
            <div key={it.id} className="wiicard">
              <b>{it.title}</b>
              {it.doc_code && <code className="wipdoctag">{it.doc_code}</code>}
              <div className="wiimeta">
                {it.assignee && <span>👤 {it.assignee}</span>}
                {it.due && <span>⏰ {it.due}</span>}
              </div>
              <div className="wiimove">
                {ISSUE_STATUSES.filter(x=>x!==s).map(x=>
                  <button key={x} title={ISSUE_STATUS_LABEL[x]} onClick={()=>onStatus(it.id,x)}>{ISSUE_STATUS_LABEL[x]}</button>)}
              </div>
            </div>)}
        </div>))}
    </div>
  </div>;
}

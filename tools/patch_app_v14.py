# App.tsx: wbFactory(工厂字符串) → wbWs(工作线对象) + 项目详情工作线卡片行 (幂等)
import io

p = r'D:\hiwork-workspace\2026-11-28-rjilbj1di\amr-management\src\App.tsx'
src = io.open(p, encoding='utf-8').read()
n0 = len(src)

def rep(old, new, tag):
    global src
    c = src.count(old)
    assert c == 1, f'{tag}: expected 1, found {c}'
    src = src.replace(old, new)
    print(f'ok {tag}')

# ---- 1. App state: wbFactory -> wbWs ----
if "[wbFactory,setWbFactory]=useState<string|null>(null);" in src:
    rep("[wbFactory,setWbFactory]=useState<string|null>(null);",
        "[wbWs,setWbWs]=useState<{id:number;name:string;mode:string}|null>(null);",
        'state')
else:
    print('skip state (already patched)')

# ---- 2. ProjectsPage 签名 ----
if "wbFactory,setWbFactory" in src:
    rep("function ProjectsPage({notice,query,activeIssues,wb,setWb,wbFactory,setWbFactory}:{notice:(s:string)=>void;query:string;activeIssues?:NotionIssue[];wb:NotionProject|null;setWb:(p:NotionProject|null)=>void;wbFactory:string|null;setWbFactory:(f:string|null)=>void}){",
        "function ProjectsPage({notice,query,activeIssues,wb,setWb,wbWs,setWbWs}:{notice:(s:string)=>void;query:string;activeIssues?:NotionIssue[];wb:NotionProject|null;setWb:(p:NotionProject|null)=>void;wbWs:{id:number;name:string;mode:string}|null;setWbWs:(w:{id:number;name:string;mode:string}|null)=>void}){",
        'signature')
else:
    print('skip signature (already patched)')

# ---- 3. wb 渲染处 ----
if "factory={wbFactory}" in src:
    rep("if(wb)return <DeliverableWorkbench notionProjectId={wb.id} projectTitle={wb.title} onClose={()=>setWb(null)} notice={notice} project={{customer:wb.customer,owner:wb.owner,stage:wb.stage,startDate:wb.startDate}} factory={wbFactory} onFactoryChange={setWbFactory}/>;",
        "if(wb)return <Workbench notionProjectId={wb.id} projectTitle={wb.title} onClose={()=>{setWb(null);setWbWs(null)}} notice={notice} project={{customer:wb.customer,owner:wb.owner,stage:wb.stage,startDate:wb.startDate}} ws={wbWs} onWsChange={setWbWs}/>;",
        'render')
else:
    print('skip render (already patched)')

# ---- 4. import ----
if "import DeliverableWorkbench from './DeliverableWorkbench';" in src:
    rep("import DeliverableWorkbench from './DeliverableWorkbench';",
        "import Workbench from './DeliverableWorkbench';",
        'import')
else:
    print('skip import (already patched)')

# ---- 5. ProjectDetail: 工作线卡片行 ----
if 'openWs' not in src:
    old5 = "function ProjectDetail({p,close,notice,refresh,openDeliverables}:{p:NotionProject;close:()=>void;notice:(s:string)=>void;refresh:()=>void;openDeliverables:()=>void}){\n const [edit,setEdit]=useState(false),[busy,setBusy]=useState(false),[note,setNote]=useState(p.note||''),[stage,setStage]=useState(p.stage||''),[owner,setOwner]=useState(p.owner||''),[customer,setCustomer]=useState(p.customer||'');"
    new5 = "function ProjectDetail({p,close,notice,refresh,openWs}:{p:NotionProject;close:()=>void;notice:(s:string)=>void;refresh:()=>void;openWs:(w:{id:number;name:string;mode:string}|null)=>void}){\n const [edit,setEdit]=useState(false),[busy,setBusy]=useState(false),[note,setNote]=useState(p.note||''),[stage,setStage]=useState(p.stage||''),[owner,setOwner]=useState(p.owner||''),[customer,setCustomer]=useState(p.customer||'');\n // 工作线清单 + 完成度（二级：项目 → 工作线 → P001-008）\n const [wsList,setWsList]=useState<{id:number;name:string;mode:string;ok:number;total:number;openTask:number;openIssue:number}[]>([]);\n useEffect(()=>{(async()=>{\n   const {data} = await supabase!.from('project_workstreams').select('id,name,mode,sort_order').eq('notion_project_id',p.id).order('sort_order');\n   if(!data) return;\n   const [dl,wi] = await Promise.all([\n     supabase.from('project_deliverables').select('code,status,workstream_id').eq('notion_project_id',p.id),\n     supabase.from('project_workitems').select('doc_code,kind,status,workstream_id').eq('notion_project_id',p.id),\n   ]);\n   setWsList(data.map(r=>{\n     const wsId=r.id as number;\n     const dlWs=(dl.data||[]).filter((x:any)=>x.workstream_id===wsId);\n     const wiWs=(wi.data||[]).filter((x:any)=>x.workstream_id===wsId);\n     return {id:wsId,name:r.name as string,mode:r.mode as string,\n       ok:dlWs.filter((x:any)=>x.status==='已确认').length,total:dlWs.length,\n       openTask:wiWs.filter((x:any)=>x.kind==='task'&&x.status!=='done').length,\n       openIssue:wiWs.filter((x:any)=>x.kind==='issue'&&x.status!=='Closed').length};\n   }));\n })()},[p.id]);"
    rep(old5, new5, 'detail-head')

    old6 = '<div className="idactions">{edit?<><button className="outline" onClick={()=>setEdit(false)}>取消</button><button className="primary" disabled={busy} onClick={save}>{busy?\'保存中…\':\'保存到 Notion\'}</button></>:<><button className="primary" onClick={openDeliverables}>P001–P008 交付物 →</button><button className="outline" onClick={()=>setEdit(true)}>编辑</button>{p.pageUrl&&<a className="outline linkbtn" href={p.pageUrl} target="_blank" rel="noreferrer">在 Notion 打开 ↗</a>}</>}</div>'
    new6 = "{wsList.length>0 && !edit && <div className=\"wscards\"><div className=\"wscardslabel\">工作线（项目 → 工作线 → P001-008）</div><div className=\"wscardrow\">{wsList.map(w=><button key={w.id} className=\"wscard\" onClick={()=>openWs(w)}>\n    <b>{w.mode==='delivery'?'📦 ':'🛠 '}{w.name}</b>\n    <span className=\"wscstat\">{w.mode==='delivery'\n      ? (w.total? `P00x 已确认 ${w.ok}/${w.total}` : 'P001-008 待建档')\n      : (w.openTask||w.openIssue? `未完成任务 ${w.openTask} · Open 问题 ${w.openIssue}` : '任务/问题清零')}</span>\n    <span className=\"wsgo\">进入 →</span></button>)}</div></div>}\n  <div className=\"idactions\">{edit?<><button className=\"outline\" onClick={()=>setEdit(false)}>取消</button><button className=\"primary\" disabled={busy} onClick={save}>{busy?'保存中…':'保存到 Notion'}</button></>:<>\n    {wsList.length===0 && <button className=\"primary\" onClick={()=>openWs(null)}>P001–P008 交付物 →</button>}\n    <button className=\"outline\" onClick={()=>setEdit(true)}>编辑</button>\n    {p.pageUrl&&<a className=\"outline linkbtn\" href={p.pageUrl} target=\"_blank\" rel=\"noreferrer\">在 Notion 打开 ↗</a>}</>}</div>"
    rep(old6, new6, 'detail-actions')

    old7 = "openDeliverables={()=>{setWb(detail);setDetail(null)}}"
    new7 = "openWs={(w)=>{setWbWs(w);setWb(detail);setDetail(null)}}"
    rep(old7, new7, 'call')
else:
    print('skip detail (already patched)')

io.open(p, 'w', encoding='utf-8').write(src)
print('size', n0, '->', len(src))

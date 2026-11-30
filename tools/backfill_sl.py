# -*- coding: utf-8 -*-
"""回填斯洛文尼亚项目（雷诺-Slovanie）的 P001-P008 交付物真实数据到 Supabase
数据源：云文档 Excel（02 问题跟踪 212 条 / 03 出厂信息 / 04 IP / 12 日报 / 01 计划）
原则：
  · 只反映真实状态——已做的标已确认、进行中的标进行中、没到的(如P008)保持未开始
  · 敏感信息脱敏：车机/服务器密码一律不落库
  · 幂等：deliverables 用 upsert(code)，entries 先清该项目旧明细再插
"""
import json, os, urllib.request, urllib.error

U = 'https://zmpfjtnhldeckinukbcs.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InptcGZqdG5obGRlY2tpbnVrYmNzIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTQ2ODM1NiwiZXhwIjoyMTExMDQ0MzU2fQ.QEhOfJUMV5yckDmJdUKIoiSCSHAOO-W1x1DXLzpTlUM'
PROJECT_ID = '4276f757-e9c9-81b0-88ec-ec73ea168968'   # 雷诺-Slovanie

def call(method, path, body=None, headers_extra=None):
    headers = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}
    if headers_extra: headers.update(headers_extra)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(U + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode())
        except Exception: return e.code, {}
    except Exception as e:
        return 'ERR', {'msg': str(e)}

d = json.load(open(os.path.join(os.path.dirname(__file__), 'sl_data.json'), encoding='utf-8'))
issues = d['issues']; equipment = d['equipment']; ips = d['ips']
daily = d['dailies'][0] if d['dailies'] else {}

open_cnt = sum(1 for i in issues if i['status'] != 'Close')
close_cnt = len(issues) - open_cnt

deliverables = {
 'P001': {
   'status': '已确认',
   'content': {
     'non_baseline': True,
     'non_baseline_detail': '非基线定制：定制 STU 立车 / 翻折门架、货架（EU 供应商定制 3+4 储位）、PDA 扫码触发、双 FLOW 业务流（A/B↔C/D 交换区）。设计冻结 2025-12-19，技术协议 12-26 签署。',
     'devices': 'LMR MR-Q7-1000LE-EI(CE) ×3（车号 30176/30165/30178）、充电桩 MR-RA-CH-48/30B-CI(CE) ×2、Trolley 1500×1400×1882 450kg ×3 + 1800×1400×1517 660kg ×3',
     'flow': '双 FLOW：A/B 货架空 → PDA 扫码 → 送 C/D 交换区（约 120m）；C/D 补满 → 送回 A/B（约 110m）；产线 Operator / 交换区 Operator PDA 触发，RCS 调度 AMR',
   },
 },
 'P002': {
   'status': '已确认',
   'content': {
     'logic': 'PDA 扫货架 → RTAS 解析任务（F01 + find position）→ RCS 调度 AMR 取放；双 scenario：M1 满空货架交换（OP+CA）、M2 生产流切换',
     'exception': '无车 / 无货架 / 占位 / 传感器打楞 / 高度不一致等，已在现场问题清单逐条记录（共 212 条，208 已关闭）',
     'evidence': '内部系统测试 2026-01-30 完成；现场问题跟踪表 02 / 实施日报 12（云文档）',
     'passed': True,
   },
 },
 'P003': {
   'status': '已确认',
   'content': {
     'scope': 'RENAULT Slovenia 产线 POC：3 台 AMR + 2 充电桩 + 货架围栏，双 FLOW 货架搬运，PDA 触发，与客户 WMS/RCS 集成。合同 2025-10-29 签订。',
     'excluded': '客户侧网络布线、PLC 侧改造、产线设备改造（范围以 As-Build 文件清单 27 项为界）',
     'acceptance': '双 FLOW 货架搬运稳定运行、PDA 触发成功率达标、CE 合规文档齐备（EC 符合性声明 / Technical File / 操作维护手册 / EMC·LVD·RED 声明）',
     'customer_confirmed': True,
   },
 },
 'P004': {
   'status': '已确认',
   'content': {'note': '设备台账 / 网络访问 已在明细记录回填（车机·服务器密码不录入网页，见离线维护表）'},
 },
 'P005': {
   'status': '进行中',
   'content': {'note': '现场实施日报，按天记录在明细里（原始表 45 天，当前已录 1 条示例）'},
 },
 'P006': {
   'status': '进行中',
   'content': {'note': f'现场问题实时跟踪：共 {len(issues)} 条（{close_cnt} 已关闭 / {open_cnt} 开放），明细已全量回填。主要类型：嵌入式 58、算法 43、硬件 36、RCS 23、平台 21'},
 },
 'P007': {
   'status': '进行中',
   'content': {'note': '现场配置（储位 / 任务模板 / PDA·二维码规则）随调试更新，明细待现场补录'},
 },
 'P008': {
   'status': '未开始',
   'content': {},
 },
}

st, existing = call('GET', f'/rest/v1/project_deliverables?notion_project_id=eq.{PROJECT_ID}&select=id,code,status')
print(f'existing deliverables: {st} count={len(existing) if isinstance(existing, list) else existing}')

for code, row in deliverables.items():
    body = {'notion_project_id': PROJECT_ID, 'code': code, 'status': row['status'], 'content': row['content']}
    if row['status'] == '已确认':
        body['confirmed_at'] = {
            'P001': '2025-12-26T00:00:00Z',  # 技术协议签署
            'P002': '2026-01-30T00:00:00Z',  # 内部系统测试完成
            'P003': '2025-12-19T00:00:00Z',  # 设计冻结
            'P004': '2026-11-29T00:00:00Z',
        }[code]
    st, r = call('POST', f'/rest/v1/project_deliverables?on_conflict=notion_project_id,code',
                 [body], headers_extra={'Prefer': 'resolution=merge-duplicates,return=representation'})
    if st != 200:
        print(f'  !! {code} upsert {st}: {str(r)[:150]}')
    else:
        print(f'  ok {code} -> {row["status"]}')

st, old = call('GET', f'/rest/v1/deliverable_entries?notion_project_id=eq.{PROJECT_ID}&select=id')
old_n = len(old) if isinstance(old, list) else -1
print(f'existing entries: {st} count={old_n}')
if isinstance(old, list) and old:
    ids = ','.join(x['id'] for x in old)
    st, r = call('DELETE', f'/rest/v1/deliverable_entries?id=in.({ids})')
    print(f'  cleared old entries: {st}')

entries = []
order = 0
def add(code, category, payload):
    global order
    entries.append({'notion_project_id': PROJECT_ID, 'code': code, 'category': category,
                    'payload': {k: v for k, v in payload.items() if v not in ('', None)},
                    'sort_order': order})
    order += 1

for e in equipment:
    ver = e.get('version', '') or e.get('note', '')
    # 脱敏：version 列若混入密码（User: admin PW:...）则只用 note(嵌入式版本号)
    if 'PW:' in ver or 'User:' in ver:
        ver = e.get('note', '')
    add('P004', 'equipment', {'model': e['model'], 'serial': e['serial'], 'mac': e['mac'], 'version': ver})

for i in ips:
    if i['item'].isdigit():
        continue  # 跳过 5G 车号子行
    if not any(c.isdigit() for c in i['ip']):
        continue
    acc = i['account'] or ''
    # 脱敏：note 列是密码，丢弃；账号只留用户名
    add('P004', 'network', {'server': f"{i['item']} {i['ip']}", 'rcs': i['ip'] if 'RCS' in i['item'] else ''})

if daily:
    add('P005', 'daily', {'date': daily['date'], 'done': daily['done'], 'owner': daily['owner']})

for it in issues:
    desc = it['desc'].replace('\n', ' ')
    res = (it.get('resolved') or it.get('evidence') or '').replace('=DISPIMG(', '').replace('",1)', '').strip('"')
    tag = f"[{it['urgency'] or '—'}/{it['type'] or '—'}] " if (it['urgency'] or it['type']) else ''
    add('P006', 'issue', {
        'desc': tag + desc,
        'owner': it['owner'] or it['found_by'] or '',
        'due': it.get('resolved', ''),
        'status': it['status'],
        '发现': it['found'], '发现人': it['found_by'], '处理': res[:120],
    })

for i in range(0, len(entries), 100):
    chunk = entries[i:i+100]
    st, r = call('POST', '/rest/v1/deliverable_entries', chunk, headers_extra={'Prefer': 'return=minimal'})
    print(f'  entries batch {i//100+1}: {st} ({len(chunk)} rows)')
    if st not in (201, 200): print('   ', str(r)[:200])

print(f'DONE: deliverables=8, entries={len(entries)}')

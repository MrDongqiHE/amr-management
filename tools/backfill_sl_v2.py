# -*- coding: utf-8 -*-
"""v2 回填斯洛文尼亚（POC 工作线 ws=4）：
① P006 issue 212 条现场问题单（208 Close / 4 Open，源 Excel 02-实施问题跟踪）
② P006 version 版本变更台账（到场基线 + 从问题单推导的升级事件，共 10 条）
③ 清理 P004 equipment 空行噪音 10 条
幂等：P006 先清后插；P004 噪音按特征删。
"""
import json, os, urllib.request, urllib.error, urllib.parse
from collections import Counter

U = 'https://zmpfjtnhldeckinukbcs.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InptcGZqdG5obGRlY2tpbnVrYmNzIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTQ2ODM1NiwiZXhwIjoyMTExMDQ0MzU2fQ.QEhOfJUMV5yckDmJdUKIoiSCSHAOO-W1x1DXLzpTlUM'
PID = '4276f757-e9c9-81b0-88ec-ec73ea168968'   # 雷诺-Slovanie
WS  = 4                                       # POC项目 工作线

def call(method, path, body=None, extra=None):
    headers = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}
    if extra: headers.update(extra)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(U + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode())
        except Exception: return e.code, {}

d = json.load(open(os.path.join(os.path.dirname(__file__), 'sl_data.json'), encoding='utf-8'))
issues = d['issues']

# ---------- 0) 预检 ----------
st, rows = call('GET', f'/rest/v1/deliverable_entries?notion_project_id=eq.{PID}&code=eq.P006&select=id')
print(f'[pre] P006 现存 {len(rows)} 条（回填前先清）')

# ---------- 1) 清 P006 旧数据（幂等） ----------
st, _ = call('DELETE', f'/rest/v1/deliverable_entries?' + urllib.parse.urlencode(
    {'notion_project_id': f'eq.{PID}', 'code': 'eq.P006'}), extra={'Prefer': 'return=minimal'})
print(f'[1] P006 清理: {st}')

# ---------- 2) 组装 212 条 issue ----------
entries = []
for it in issues:
    desc = it['desc'].replace('\n', ' ').strip()
    if '描述缺失' in desc:
        desc = '（源表描述缺失，见原始 02 表）'
    res = (it.get('resolved') or it.get('evidence') or '').replace('=DISPIMG(', '').replace('",1)', '').strip('"')
    tag = f"[{it['urgency'] or '—'}/{it['type'] or '—'}] " if (it['urgency'] or it['type']) else ''
    entries.append({
        'notion_project_id': PID, 'code': 'P006', 'category': 'issue',
        'workstream_id': WS, 'sort_order': len(entries),
        'payload': {
            'desc': tag + desc,
            'owner': it['owner'] or it['found_by'] or '',
            'due': it.get('resolved', ''),
            'status': it['status'] or 'Open',
            '发现': it['found'], '发现人': it['found_by'], '处理': res[:120],
        },
    })

# ---------- 3) 版本变更台账（10 条：到场基线 1 + 升级事件 9） ----------
def ver(i, date, component, change, result, serial='', who=''):
    entries.append({
        'notion_project_id': PID, 'code': 'P006', 'category': 'version',
        'workstream_id': WS, 'sort_order': len(entries),
        'payload': {'date': date, 'component': component, 'change': change,
                    'result': result, 'serial': serial, 'who': who},
    })

ver(0, '到场时', '主控（车端嵌入式）',
    '到场初始版本：车端嵌入式 LE7H107',
    '基线版本，后续所有升级从此版本出发（源：03.0 出厂信息表）',
    'MR-Q7×3（30176/30165/30178）+ 充电桩×2', '')
ver(1, '2026/8/14', 'RCS 平台', 'RCS 平台版本升级',
    '升级后出现车辆能力异常，已解决（详见问题单 #190）', '', '杨治佩')
ver(2, '2026/8/19', '主控', '车 24129 升级至与其他小车同版本',
    '升级后电量显示异常（未 100%），已修复（详见问题单 #194）', '车号24129', '陈军伟/张佳星')
ver(3, '2026/8/20', '主控（加密升级）', '车 24129 加密升级',
    '升级后能力集未从 UQL0014 替换为 UQL0005，已修复（详见问题单 #195）', '车号24129', '鲁挺')
ver(4, '2026/8/25', '主控（属性文件）', 'STU 升级属性文件',
    '升级后 STO 触发无法自恢复，已修复（详见问题单 #200）', 'STU', '李凌云')
ver(5, '2026/8/25', '主控（通信）', 'T50 升级 mqtt 通信版本',
    '升级后频繁掉线，已修复（详见问题单 #203）', 'T50', '龚世裕')
ver(6, '2026/8/27', 'UWB', 'UWB 升级',
    '无法正常升级、手环触发减速/停止失效，已修复（详见问题单 #204）', 'UWB 手环', '张佳星')
ver(7, '2026/9/2', '主控', 'T50 升级至支持 mqtt 的最新版本',
    '升级后无法正常执行任务，已修复（详见问题单 #208）', 'T50', '龚世裕')
ver(8, '2026/9/3', '主控 + 属性文件', '两台 STU 升级主控版本及属性文件',
    '升级后 STO 触发恢复仍误报告警（实际可移动，暂停继续后消除），已修复（详见问题单 #209）', 'STU×2', '李凌云')
ver(9, '2026/9/7', '主控（通信）', 'T50 切换 mqtt 通信 + 远程配置',
    '远程配置后无法上线，已修复（详见问题单 #210）', 'T50', '龚世裕')

# ---------- 4) 批量写入 ----------
for i in range(0, len(entries), 100):
    chunk = entries[i:i+100]
    st, r = call('POST', '/rest/v1/deliverable_entries', chunk, extra={'Prefer': 'return=minimal'})
    print(f'[4] P006 批次 {i//100+1}: {st} ({len(chunk)} rows)')
    if st not in (201, 200): print('   ', str(r)[:200])

# ---------- 5) 清 P004 空行噪音 ----------
st, p4 = call('GET', f'/rest/v1/deliverable_entries?notion_project_id=eq.{PID}&code=eq.P004&category=eq.equipment&select=id,payload')
noise = [e['id'] for e in p4
         if not str(e['payload'].get('model','')).strip()
         and str(e['payload'].get('serial','')).strip().startswith('车号 / SN')]
print(f'[5] P004 空行噪音 {len(noise)} 条')
for eid in noise:
    st2, _ = call('DELETE', f'/rest/v1/deliverable_entries?id=eq.{eid}', extra={'Prefer': 'return=minimal'})
    assert st2 in (200, 204), f'noise delete failed {eid}: {st2}'
print(f'[5] 已删 {len(noise)} 条')

# ---------- 6) 验证 ----------
st, rows = call('GET', f'/rest/v1/deliverable_entries?notion_project_id=eq.{PID}&select=code,category,workstream_id')
c = Counter((r['code'], r['category']) for r in rows)
print('[6] 回填后:', dict(c))
ws_c = Counter((r['workstream_id']) for r in rows if r['code'] == 'P006')
print('[6] P006 workstream 分布:', dict(ws_c))
open_cnt = sum(1 for e in entries if e['category']=='issue' and e['payload']['status']!='Close')
print(f'[6] issue Close {212-open_cnt} / Open {open_cnt}')

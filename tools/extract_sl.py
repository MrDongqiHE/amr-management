# -*- coding: utf-8 -*-
"""从云文档 Excel（14MB 已下载缓存）按列位置精确提取回填数据 → sl_data.json"""
import io, json, os, sys, zipfile

# 复用 dump_hikdoc 的下载 + patch
TOOLKIT = r'C:\Users\dongqi.he\.hiwork\skills\HikLink云文档工具包\toolkit'
sys.path.insert(0, TOOLKIT)
os.environ.setdefault('GDOC_HOST', 'https://docs.hikvision.com')
TOKEN = 'nodcnJcpj28Nq-do5ab2ZE75YIc'

import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation
_orig = DataValidation.__init__
def _patched(self, *a, **kw):
    kw.pop('id', None); _orig(self, *a, **kw)
DataValidation.__init__ = _patched

from gdoc import docops
data = docops.download_bytes(TOKEN)
print(f'downloaded {len(data)} bytes')
wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)

def cells(ws):
    """返回 [[row1...],[row2...]] 保留空值"""
    return [[c for c in row] for row in ws.iter_rows(values_only=True)]

def sheet(name_part):
    for ws in wb.worksheets:
        if name_part in ws.title:
            return ws
    raise SystemExit(f'sheet not found: {name_part}')

def s(v):
    if v is None: return ''
    t = str(v)
    if ' ' in t and len(t) > 16 and t[10:13] == ':00':  # datetime 形如 2025-10-29 00:00:00
        return t[:10]
    return t.strip()

out = {'issues': [], 'dailies': [], 'equipment': [], 'ips': [], 'stakeholders': [], 'plan_milestones': []}

# ---------- 02 问题跟踪表（按列位置：A序号 B紧急 C状态 D发现时间 E发现方 F类型 G问题描述 H处理 I责任人 J备注 K实际解决 L问题单号 M周期）
ws = sheet('02-实施问题跟踪')
rows = cells(ws)
header_idx = None
for i, r in enumerate(rows):
    if r and s(r[0]) == '序号':
        header_idx = i; break
for r in rows[header_idx+1:]:
    if not r or not s(r[0]): continue
    no = s(r[0])
    if not no.isdigit(): continue
    out['issues'].append({
        'desc': s(r[6]) or f'（问题 #{no}，描述缺失，原始表第 {header_idx+1} 行）',
        'evidence': s(r[7]), 'owner': s(r[8]), 'due': s(r[9]),
        'status': s(r[2]) or 'Open', 'urgency': s(r[1]),
        'found': s(r[3]), 'found_by': s(r[4]), 'type': s(r[5]),
        'resolved': s(r[10]), 'cycle_days': s(r[12]),
    })
print(f'issues: {len(out["issues"])}')

# ---------- 12 日报（A日期 B星期 C记录 D备注 E负责人 F人员）
ws = sheet('12-实施记录日报')
for r in cells(ws):
    if not r or not r[0]: continue
    d = s(r[0])
    if not d or d in ('日期',): continue
    if not s(r[2]): continue  # 无记录内容跳过
    out['dailies'].append({'date': d, 'done': s(r[2])[:500], 'tomorrow': s(r[3]), 'blocker': '',
                           'owner': s(r[4]), 'team': s(r[5])})
print(f'dailies(有内容): {len(out["dailies"])}')

# ---------- 03.0 AGV 出厂信息（A No B铭牌型号 C物料代码 D车号 E MAC F SN G软件标识 H嵌入式版本）
ws = sheet('03.0')
for r in cells(ws):
    if not r or not s(r[0]) or not s(r[0]).isdigit(): continue
    out['equipment'].append({
        'model': s(r[1]), 'serial': f'车号{s(r[3])} / SN {s(r[5])}',
        'mac': s(r[4]), 'version': s(r[7]), 'note': s(r[6])})
print(f'equipment: {len(out["equipment"])}')

# ---------- 04 设备 IP（A名称 B IP C账号 ...）
ws = sheet('04-设备IP')
for r in cells(ws):
    if not r or not s(r[0]): continue
    name = s(r[0]); ip = s(r[1])
    if not ip or not any(c.isdigit() for c in ip): continue
    out['ips'].append({'item': name, 'ip': ip, 'account': s(r[2]), 'note': s(r[3])[:60]})
print(f'ips: {len(out["ips"])}')

# ---------- 00 干系人（找表头）
for part in ('00-干系人', '00-项目信息'):
    try:
        ws = sheet(part)
        for r in cells(ws)[:30]:
            vals = [s(c) for c in r if s(c)]
            if len(vals) >= 2:
                out['stakeholders'].append(' | '.join(vals[:5])[:120])
        break
    except SystemExit:
        continue
print(f'stakeholders: {len(out["stakeholders"])}')

# ---------- 01 计划表里程碑（No 列有数字且 Start 有日期）
ws = sheet('01-项目计划表')
for r in cells(ws):
    if not r or len(r) < 8: continue
    no, detail = s(r[1]), s(r[4])
    start, end = s(r[6]), s(r[7])
    if no.isdigit() and detail and start and any(c.isdigit() for c in start):
        out['plan_milestones'].append(f'{no} {detail}: {start} → {end}')
print(f'milestones: {len(out["plan_milestones"])}')

dst = os.path.join(os.path.dirname(__file__), 'sl_data.json')
with open(dst, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print('written', dst)

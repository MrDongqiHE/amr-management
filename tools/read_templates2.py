# -*- coding: utf-8 -*-
"""补读：P004 剩余表格 + P006 完整列 + P001 剩余表格"""
import sys, os
from docx import Document
from openpyxl import load_workbook

BASE = r'D:\LivraisionDuProjet\rrrrrrr\斯洛文尼亚\斯洛文尼亚_项目管理_09092026'
out = []
W = out.append

f = os.path.join(BASE, 'P004_斯洛文尼亚_PM_V1.0Build07092026_Lucas.docx')
d = Document(f)
W('=== P004 全部表格标题行（30 个）===')
for i, t in enumerate(d.tables):
    hdr = []
    if t.rows:
        for c in t.rows[0].cells:
            v = (c.text or '').replace('\n', ' ').strip()[:24]
            if not hdr or hdr[-1] != v:
                hdr.append(v)
    W(f'  表{i+1:02d} ({len(t.rows)}行×{len(t.columns)}列): ' + ' | '.join(hdr[:8]))

f = os.path.join(BASE, 'P001_斯洛文尼亚_内部技术协议V1.1Build09092026_Lucas.docx')
d = Document(f)
W('\n=== P001 剩余表格（13-15）===')
for i, t in enumerate(d.tables):
    if i < 12:
        continue
    hdr = []
    if t.rows:
        for c in t.rows[0].cells:
            v = (c.text or '').replace('\n', ' ').strip()[:24]
            if not hdr or hdr[-1] != v:
                hdr.append(v)
    W(f'  表{i+1:02d} ({len(t.rows)}行×{len(t.columns)}列): ' + ' | '.join(hdr[:8]))

f = os.path.join(BASE, 'P005_日报_P006_问题处理_升级记录_模板.xlsx')
wb = load_workbook(f, data_only=True)
W('\n=== P006 完整表头（20 列）===')
ws = wb['P006_问题_追踪']
for r in range(1, 5):
    vals = []
    for c in range(1, 21):
        v = ws.cell(row=r, column=c).value
        vals.append('' if v is None else str(v).replace('\n', ' ')[:26])
    W(f'  r{r}: ' + ' | '.join(vals))

W('\n=== P005 日报完整结构（28 行×10 列）===')
ws = wb['P005_日报']
for r in range(1, 29):
    vals = []
    for c in range(1, 11):
        v = ws.cell(row=r, column=c).value
        vals.append('' if v is None else str(v).replace('\n', ' ')[:30])
    line = ' | '.join(vals).rstrip(' |')
    if line.strip():
        W(f'  r{r}: {line}')

res = '\n'.join(out)
p = r'D:\hiwork-workspace\2026-11-28-rjilbj1di\amr-management\tools\templates_detail.txt'
with open(p, 'w', encoding='utf-8') as fh:
    fh.write(res)
sys.stdout.buffer.write((f'写入 {p}\n').encode('utf-8'))

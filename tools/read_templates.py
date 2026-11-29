# -*- coding: utf-8 -*-
"""读取斯洛文尼亚 P001-P008 模板骨架：标题层级 + 表格列名"""
import sys, os, glob
from docx import Document
from openpyxl import load_workbook

BASE = r'D:\LivraisionDuProjet\rrrrrrr\斯洛文尼亚\斯洛文尼亚_项目管理_09092026'
out = []
W = out.append

for f in sorted(glob.glob(os.path.join(BASE, '*.docx'))):
    name = os.path.basename(f)
    W('\n' + '=' * 90)
    W(f'### {name}')
    W('=' * 90)
    try:
        d = Document(f)
    except Exception as e:
        W(f'[打开失败] {e}')
        continue
    # 标题结构
    W('\n--- 标题结构 ---')
    n = 0
    for p in d.paragraphs:
        st = (p.style.name or '')
        txt = (p.text or '').strip()
        if not txt:
            continue
        if st.startswith('Heading') or st.startswith('标题') or ('Title' in st):
            lvl = ''.join(c for c in st if c.isdigit()) or '1'
            W('  ' * (int(lvl) - 1) + f'[H{lvl}] {txt[:120]}')
            n += 1
            if n > 60:
                W('  ... (标题过多，截断)')
                break
    # 表格
    W('\n--- 表格 ({len} 个) ---'.replace('{len}', str(len(d.tables))))
    for i, t in enumerate(d.tables[:12]):
        rows = len(t.rows)
        cols = len(t.columns) if t.rows else 0
        W(f'\n  [表{i+1}] {rows} 行 x {cols} 列')
        # 前 3 行作为表头/示例
        for r in t.rows[:3]:
            cells = [(c.text or '').replace('\n', ' ').strip()[:40] for c in r.cells]
            # 去重相邻相同（合并单元格）
            ded = []
            for c in cells:
                if not ded or ded[-1] != c:
                    ded.append(c)
            W('    | ' + ' | '.join(ded[:10]))

# xlsx
for f in sorted(glob.glob(os.path.join(BASE, '*.xlsx'))):
    name = os.path.basename(f)
    W('\n' + '=' * 90)
    W(f'### {name}')
    W('=' * 90)
    try:
        wb = load_workbook(f, data_only=True)
    except Exception as e:
        W(f'[打开失败] {e}')
        continue
    W(f'工作表: {wb.sheetnames}')
    for ws in wb.worksheets[:8]:
        W(f'\n  [表 {ws.title}] {ws.max_row} 行 x {ws.max_column} 列')
        for r in range(1, min(ws.max_row, 6) + 1):
            vals = []
            for c in range(1, min(ws.max_column, 12) + 1):
                v = ws.cell(row=r, column=c).value
                vals.append('' if v is None else str(v).replace('\n', ' ')[:30])
            W(f'    r{r}: ' + ' | '.join(vals))

# pptx 只取页标题
try:
    from pptx import Presentation
    for f in sorted(glob.glob(os.path.join(BASE, '*.pptx'))):
        name = os.path.basename(f)
        W('\n' + '=' * 90)
        W(f'### {name}')
        W('=' * 90)
        prs = Presentation(f)
        W(f'共 {len(prs.slides)} 页')
        for i, s in enumerate(prs.slides, 1):
            txts = []
            for sh in s.shapes:
                if sh.has_text_frame:
                    t = sh.text_frame.text.strip().replace('\n', ' / ')
                    if t:
                        txts.append(t[:100])
            W(f'  P{i}: ' + ' || '.join(txts[:3]))
except Exception as e:
    W(f'[pptx 读取失败] {e}')

res = '\n'.join(out)
p = r'D:\hiwork-workspace\2026-11-28-rjilbj1di\amr-management\tools\templates_skeleton.txt'
with open(p, 'w', encoding='utf-8') as fh:
    fh.write(res)
sys.stdout.buffer.write((f'写入 {p}，共 {len(res)} 字符\n').encode('utf-8'))

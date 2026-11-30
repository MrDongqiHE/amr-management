# -*- coding: utf-8 -*-
"""下载 docs.hikvision.com 上的 EXCEL 并 dump 全文（绕开 gdoc CLI 的 openpyxl DataValidation 坑）"""
import io, os, sys

TOKEN = 'nodcnJcpj28Nq-do5ab2ZE75YIc'
OUT = os.path.join(os.path.dirname(__file__), 'hikdoc_dump.txt')

# 复用工具包的登录态 + 下载
TOOLKIT = r'C:\Users\dongqi.he\.hiwork\skills\HikLink云文档工具包\toolkit'
sys.path.insert(0, TOOLKIT)
os.environ.setdefault('GDOC_HOST', 'https://docs.hikvision.com')
os.environ.setdefault('GDOC_TOKEN', TOKEN)

import openpyxl
# WPS 导出的 xlsx 带 <dataValidation id="...">，openpyxl 不认 → 吞掉
from openpyxl.worksheet.datavalidation import DataValidation
_orig = DataValidation.__init__
def _patched(self, *a, **kw):
    kw.pop('id', None)
    _orig(self, *a, **kw)
DataValidation.__init__ = _patched

from gdoc import docops
data = docops.download_bytes(TOKEN)
print(f'downloaded {len(data)} bytes')

wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
lines = []
for ws in wb.worksheets:
    lines.append(f'===== SHEET: {ws.title}  (rows={ws.max_row}, cols={ws.max_column}) =====')
    for row in ws.iter_rows(values_only=True):
        vals = []
        for v in row:
            if v is None or (isinstance(v, str) and not v.strip()):
                continue
            vals.append(str(v).replace('\n', '⏎').strip())
        if vals:
            lines.append(' | '.join(vals))
    lines.append('')
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print(f'written {OUT}: {len(lines)} lines, sheets={wb.sheetnames}')

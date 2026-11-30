# -*- coding: utf-8 -*-
import io, os, sys
TOOLKIT = r'C:\Users\dongqi.he\.hiwork\skills\HikLink云文档工具包\toolkit'
sys.path.insert(0, TOOLKIT)
os.environ.setdefault('GDOC_HOST', 'https://docs.hikvision.com')
import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation
_orig = DataValidation.__init__
def _patched(self, *a, **kw):
    kw.pop('id', None); _orig(self, *a, **kw)
DataValidation.__init__ = _patched
from gdoc import docops
data = docops.download_bytes('nodcnJcpj28Nq-do5ab2ZE75YIc')
wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)

def s(v): return '' if v is None else str(v).strip()

ws = [w for w in wb.worksheets if '12-' in w.title][0]
print('=== 12 日报前 8 行（列号:值）===')
for i, row in enumerate(ws.iter_rows(values_only=True)):
    if i > 8: break
    print(i, [(j, s(c)[:34]) for j, c in enumerate(row) if s(c)])

ws2 = [w for w in wb.worksheets if '01-项目计划' in w.title][0]
print('\n=== 01 计划表前 9 行（列号:值）===')
for i, row in enumerate(ws2.iter_rows(values_only=True)):
    if i > 9: break
    print(i, [(j, s(c)[:24]) for j, c in enumerate(row[:12]) if s(c)])

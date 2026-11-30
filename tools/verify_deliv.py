# -*- coding: utf-8 -*-
"""验证 deliverables 表现状：斯洛文尼亚数据是否还在 + 全库统计"""
import json, urllib.request

U = 'https://zmpfjtnhldeckinukbcs.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InptcGZqdG5obGRlY2tpbnVrYmNzIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTQ2ODM1NiwiZXhwIjoyMTExMDQ0MzU2fQ.QEhOfJUMV5yckDmJdUKIoiSCSHAOO-W1x1DXLzpTlUM'
SL = '4276f757-e9c9-81b0-88ec-ec73ea168968'

def call(path, extra=''):
    r = urllib.request.Request(U + '/rest/v1/' + path,
        headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY,
                 'Content-Range': '0-999'})
    with urllib.request.urlopen(r, timeout=30) as f:
        return f.status, json.load(f)

st, rows = call('project_deliverables?select=notion_project_id,code,status')
print('project_deliverables 状态:', st, '总行数(<=100):', len(rows))
from collections import Counter
by_proj = Counter(r['notion_project_id'] for r in rows)
print('按项目分布:')
for k, v in by_proj.most_common():
    print('  ', k, v)
sl = [r for r in rows if r['notion_project_id'] == SL]
print('\n斯洛文尼亚 8 条:')
for r in sl:
    print('  ', r['code'], r['status'], 'factory=', r.get('factory'))

st2, er = call('deliverable_entries?select=notion_project_id,deliverable_code,category&notion_project_id=eq.' + SL)
print('\n斯洛文尼亚明细行数:', len(er))
c = Counter(e['category'] for e in er)
print('按分类:', dict(c))

# 试 factory 列是否存在
st3, x = call('project_deliverables?select=code,factory&limit=1')
print('\nfactory 列存在:', st3)

# -*- coding: utf-8 -*-
import json, urllib.request, urllib.error
U = 'https://zmpfjtnhldeckinukbcs.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InptcGZqdG5obGRlY2tpbnVrYmNzIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTQ2ODM1NiwiZXhwIjoyMTExMDQ0MzU2fQ.QEhOfJUMV5yckDmJdUKIoiSCSHAOO-W1x1DXLzpTlUM'
def call(method, path, body=None, hx=None):
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}
    if hx: h.update(hx)
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(U + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=60) as x:
            return x.status, json.loads(x.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode())
        except Exception: return e.code, {}

st, d = call('GET', '/rest/v1/project_deliverables?select=*&limit=1')
print('deliverables sample:', st, str(d)[:300])
st, d = call('GET', '/rest/v1/deliverable_entries?select=*&limit=1')
print('entries sample:', st, str(d)[:300])
# 唯一约束检查：直接试一次 upsert 探测（插一条再删掉）
st, d = call('POST', '/rest/v1/project_deliverables?on_conflict=notion_project_id,code',
             [{'notion_project_id': 'test-probe-x1', 'code': 'P001', 'status': '未开始', 'content': {}}],
             hx={'Prefer': 'resolution=merge-duplicates,return=representation'})
print('probe upsert:', st, str(d)[:300])
if st == 200:
    for row in d:
        call('DELETE', f"/rest/v1/project_deliverables?id=eq.{row['id']}")
    print('probe cleaned')

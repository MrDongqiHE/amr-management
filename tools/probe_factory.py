# -*- coding: utf-8 -*-
import json, urllib.request, urllib.error
U = 'https://zmpfjtnhldeckinukbcs.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InptcGZqdG5obGRlY2tpbnVrYmNzIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTQ2ODM1NiwiZXhwIjoyMTExMDQ0MzU2fQ.QEhOfJUMV5yckDmJdUKIoiSCSHAOO-W1x1DXLzpTlUM'

def call(method, path, body=None):
    r = urllib.request.Request(U + '/rest/v1/' + path,
        data=json.dumps(body).encode() if body else None,
        headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json',
                 'Prefer': 'return=representation'}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            t = f.read().decode()
            return f.status, json.loads(t) if t else []
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]

st, x = call('GET', 'project_factories?select=*&limit=3')
print('project_factories:', st, x)

st2, x2 = call('DELETE', "project_deliverables?notion_project_id=eq.test-probe-x1")
print('删测试行:', st2, x2)

st3, x3 = call('GET', 'project_deliverables?select=code,factory&limit=1')
print('factory 列:', st3, x3)

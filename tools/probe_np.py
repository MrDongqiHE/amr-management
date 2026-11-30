# -*- coding: utf-8 -*-
import json, urllib.request, urllib.error
U = 'https://zmpfjtnhldeckinukbcs.supabase.co'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InptcGZqdG5obGRlY2tpbnVrYmNzIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTQ2ODM1NiwiZXhwIjoyMTExMDQ0MzU2fQ.QEhOfJUMV5yckDmJdUKIoiSCSHAOO-W1x1DXLzpTlUM'

def call(path):
    r = urllib.request.Request(U + '/rest/v1/' + path,
        headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.load(f)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]

st, x = call('notion_projects?select=*&limit=2')
print('notion_projects:', st)
if st == 200 and x:
    print('列名:', list(x[0].keys()))
    print('样例:', x[0])
else:
    print(x)

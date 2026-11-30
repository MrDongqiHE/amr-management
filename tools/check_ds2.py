# -*- coding: utf-8 -*-
"""用新版 API 查项目文档库的真实 data_source 和视图"""
import json, os, urllib.request, urllib.error
T = os.environ.get('NOTION_TOKEN', 'ntn_29919537')
DOCS_DB = '4276f757-e9c9-8181-8a6e-d4eeb63e7400'

def req(method, path, body=None, version='2025-09-03'):
    r = urllib.request.Request('https://api.notion.com/v1/' + path,
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': 'Bearer ' + T, 'Notion-Version': version,
                 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.load(f)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')

st, j = req('GET', 'databases/' + DOCS_DB)
print('status', st)
ds_list = j.get('data_sources') or []
print('data_sources:', [(d.get('id'), d.get('name')) for d in ds_list])
for d in ds_list:
    print('  views in db object:', len(d.get('views') or []))
    for v in d.get('views') or []:
        print('   -', v.get('name'), '|', v.get('type'))
    # 再单独 GET data_source
    st2, j2 = req('GET', 'data_sources/' + d['id'])
    print('  GET data_source:', st2, 'views:', len(j2.get('views') or []))
    for v in j2.get('views') or []:
        print('   -', v.get('name'), '|', v.get('type'))

# -*- coding: utf-8 -*-
"""补建未完成清单视图 + 打印最终视图清单"""
import json, os, urllib.request, urllib.error
T = os.environ.get('NOTION_TOKEN')
assert T and len(T) > 40, 'token too short: %r' % (T[:8] if T else None)
DB = '4276f757-e9c9-8181-8a6e-d4eeb63e7400'
DS = '4276f757-e9c9-81dd-9d48-000bc1ad356b'

def req(method, path, body=None, version='2025-09-03'):
    r = urllib.request.Request('https://api.notion.com/v1/' + path,
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': 'Bearer ' + T, 'Notion-Version': version, 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.load(f)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')

body = {'database_id': DB, 'data_source_id': DS, 'name': '未完成清单', 'type': 'table',
        'sorts': [{'property': '文档编号', 'direction': 'ascending'}],
        'filter': {'property': '状态', 'select': {'does_not_equal': '已交付'}}}
st, j = req('POST', 'views', body)
print('未完成清单:', st, j.get('id','')[:14] if st == 200 else j)

st2, j2 = req('GET', 'data_sources/' + DS)
print('data_source views:', len(j2.get('views') or []))
st3, j3 = req('GET', 'databases/' + DB, version='2022-06-28')
print('database views:', len(j3.get('views') or []), [v.get('name') for v in (j3.get('views') or [])])
# 也查新版 GET database
st4, j4 = req('GET', 'databases/' + DB)
ds = (j4.get('data_sources') or [{}])[0]
print('new-API database data_source views:', len(ds.get('views') or []), [v.get('name') for v in (ds.get('views') or [])])

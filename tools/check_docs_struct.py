# -*- coding: utf-8 -*-
"""检查 Notion 项目文档库结构: 字段/视图/是否有二级页面层级"""
import json, os, urllib.request, urllib.error

T = os.environ.get('NOTION_TOKEN', 'ntn_29919537')
DOCS_DB = '4276f757-e9c9-8181-8a6e-d4eeb63e7400'
DS_ID = '4276f757-e9c9-81dd-9d48-000bc1ad356b'

def req(method, path, body=None, version='2022-06-28'):
    r = urllib.request.Request('https://api.notion.com/v1/' + path,
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': 'Bearer ' + T, 'Notion-Version': version,
                 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.load(f)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')

# 1) 文档库字段
st, j = req('GET', 'databases/' + DOCS_DB)
print('=== 项目文档库 fields ===')
for p in j.get('properties', {}).values():
    print(' -', p['name'], '|', p['type'])

# 2) 视图
st2, j2 = req('GET', 'data_sources/' + DS_ID, version='2025-09-03')
print('\n=== data_source views ===')
for v in (j2.get('views') or []):
    print(' -', v.get('name'), '|', v.get('type'))

# 3) 取 3 条记录看是否有页面子块(二级页面)
st3, j3 = req('POST', 'databases/' + DOCS_DB + '/query', {'page_size': 3})
print('\n=== 样例记录 ===')
for r in j3.get('results', []):
    props = r['properties']
    name = props.get('标题', {}).get('title', [{}])[0].get('plain_text', '?')
    proj = props.get('所属项目', {}).get('rich_text', [{}])[0].get('plain_text', '?')
    url = r.get('url', '')
    # 查该页面有没有子块
    pid = r['id'].replace('-', '')
    stb, jb = req('GET', 'blocks/' + pid + '/children?page_size=5')
    kids = jb.get('results', [])
    print(' -', name, '| 项目:', proj, '| 子块数:', len(kids) if 'results' in jb else j3, '|', url)

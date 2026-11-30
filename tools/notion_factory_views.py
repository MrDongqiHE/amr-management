# -*- coding: utf-8 -*-
"""Notion 项目文档库: 1) 加工厂 select 字段 2) 重建视图(按工厂/状态/阶段)"""
import json, os, urllib.request, urllib.error

T = os.environ.get('NOTION_TOKEN', 'ntn_29919537')
DB = '4276f757-e9c9-8181-8a6e-d4eeb63e7400'
DS = '4276f757-e9c9-81dd-9d48-000bc1ad356b'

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

# 1) 加工厂字段(幂等: 先查有没有)
st, j = req('GET', 'databases/' + DB)
props = j.get('properties', {})
if '工厂' not in props:
    st2, j2 = req('PATCH', 'databases/' + DB, {
        'properties': {'工厂': {'select': {
            'options': [
                {'name': 'Carrocias'}, {'name': 'Valadollid'}, {'name': 'Palencia'},
                {'name': '项目级(通用)'},
            ]}}}})
    print('加工厂字段:', st2, '工厂' in j2.get('properties', {}))
else:
    print('工厂字段已存在')

# 2) 重建视图(新版 API POST /v1/views)
st3, j3 = req('GET', 'data_sources/' + DS, version='2025-09-03')
views = j3.get('views') or []
print('当前视图数:', len(views), [v.get('name') for v in views])

def create_view(name, vtype, **extra):
    body = {'database_id': DB, 'data_source_id': DS, 'name': name, 'type': vtype, **extra}
    st, j = req('POST', 'views', body, version='2025-09-03')
    ok = st == 200
    print(f'  {name}:', st, j.get('id', '')[:12] if ok else j.get('message', j))
    return ok

print('重建视图:')
create_view('按工厂分组', 'board',
    board_properties={'group_by': {'property': '工厂', 'sort': {'type': 'ascending'}}})
create_view('状态看板', 'board',
    board_properties={'group_by': {'property': '状态', 'sort': {'type': 'ascending'}}})
create_view('阶段流程', 'board',
    board_properties={'group_by': {'property': '阶段', 'sort': {'type': 'ascending'}}})

# table 视图(用属性名, 新版 API 接受 name)
def tview(name, sort_prop=None, filter_prop=None, filter_val=None):
    extra = {}
    if sort_prop:
        extra['sorts'] = [{'property': sort_prop, 'direction': 'ascending'}]
    if filter_prop:
        extra['filter'] = {'property': filter_prop, 'select': {'is_any_of': filter_val or []}}
    return create_view(name, 'table', **extra)

tview('全部文档', '文档编号')
tview('未完成清单', '文档编号', '状态', ['未开始', '进行中'])

# -*- coding: utf-8 -*-
"""查 Notion 项目管理库全部项目，找斯洛文尼亚对应的 page_id（POST 查询，旧版 API）"""
import json, os, urllib.request, urllib.error, time, ssl
TOKEN = os.environ['NOTION_TOKEN']
DB = '4226f757-e9c9-812e-97e3-caddf180ffc2'
ctx = ssl.create_default_context()

def req(path, body=None):
    headers = {'Authorization': f'Bearer {TOKEN}', 'Notion-Version': '2022-06-28', 'Content-Type': 'application/json'}
    r = urllib.request.Request('https://api.notion.com/v1' + path, data=json.dumps(body).encode(), headers=headers, method='POST')
    for a in range(4):
        try:
            with urllib.request.urlopen(r, context=ctx, timeout=30) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(1.5); continue
            return e.code, json.loads(e.read().decode() or '{}')
        except Exception as ex:
            print('  !', ex); time.sleep(1)
    return -1, {'_err': 'retry-exhausted'}

results, cursor = [], None
while True:
    body = {'page_size': 100}
    if cursor: body['start_cursor'] = cursor
    st, j = req(f'/databases/{DB}/query', body)
    if st != 200:
        print('ERR', st, str(j)[:300]); break
    for row in j.get('results', []):
        props = row.get('properties', {})
        t = (props.get('项目名', {}).get('title') or [{}])[0].get('plain_text', '')
        results.append((t.strip(), row['id']))
    if not j.get('has_more'): break
    cursor = j.get('next_cursor')

print(f'共 {len(results)} 个项目:')
for t, i in results:
    mark = '  <== 斯洛文尼亚?' if any(k in t for k in ('斯洛', 'Slov', 'SLOV', 'Novo')) else ''
    print(f'  {t}  [{i}]{mark}')

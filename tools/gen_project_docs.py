# -*- coding: utf-8 -*-
"""为 15 个项目批量生成 P001-P008 项目文档（幂等，可重复运行）。
运行: python tools/gen_project_docs.py
"""
import os, json, time, urllib.request, urllib.error

TOKEN = os.environ['NOTION_TOKEN']
H = {'Authorization': f'Bearer {TOKEN}', 'Notion-Version': '2022-06-28', 'Content-Type': 'application/json'}
DB_ID = '4276f757-e9c9-8181-8a6e-d4eeb63e7400'       # 项目文档库
PROJ_DB = '4226f757-e9c9-812e-97e3-caddf180ffc2'     # 项目管理库

DOCS = [
    ('P001', '项目需求整理', '售前/启动', '把客户诉求整理成项目需求'),
    ('P002', '测试需求', '售前/启动', '明确测试范围与验收标准'),
    ('P003', '测试结果与实施风险', '出发前', '测试结果 + 识别实施风险'),
    ('P004', '需求冻结（PM）', '出差前', 'PM 与客户定死预期，不再加新需求'),
    ('P005', '现场实施日报', '现场', '每日进展与问题记录'),
    ('P006', '现场信息收集', '现场', '小车数量、型号、软标、IP、密码等'),
    ('P007', '现场配置记录', '现场', '内部现场配置留档'),
    ('P008', '客户使用与异常处理指导', '交接', '教会客户用、出事知道怎么办'),
]

def notion(method, path, body=None):
    for a in range(4):
        req = urllib.request.Request('https://api.notion.com/v1' + path, method=method,
            headers=H, data=json.dumps(body).encode() if body else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(1.5); continue
            return {'_err': e.code, '_body': e.read().decode()[:200]}
    return {'_err': 'retry-exhausted'}

def query_all(db):
    rows, cursor = [], None
    while True:
        body = {'page_size': 100}
        if cursor: body['start_cursor'] = cursor
        d = notion('POST', f'/databases/{db}/query', body)
        if '_err' in d:
            raise SystemExit(f'query {db} 失败: {d}')
        rows.extend(d['results'])
        if not d.get('has_more'): break
        cursor = d['next_cursor']
        time.sleep(0.3)
    return rows

def main():
    projects = [((p['properties'].get('项目名', {}).get('title') or [{}])[0].get('plain_text', ''))
                for p in query_all(PROJ_DB)]
    print(f'项目数: {len(projects)}', flush=True)

    existing = set(((p['properties'].get('标题', {}).get('title') or [{}])[0].get('plain_text', ''))
                   for p in query_all(DB_ID))
    print(f'现有文档: {len(existing)}（已存在的跳过）', flush=True)

    created, skipped, failed = 0, 0, []
    for ptitle in projects:
        for num, name, stage, desc in DOCS:
            ttl = f'{ptitle} - {num} {name}'
            if ttl in existing:
                skipped += 1; continue
            r = notion('POST', '/pages', {
                'parent': {'database_id': DB_ID},
                'properties': {
                    '标题': {'title': [{'text': {'content': ttl}}]},
                    '文档编号': {'select': {'name': num}},
                    '阶段': {'select': {'name': stage}},
                    '一句话': {'rich_text': [{'text': {'content': desc}}]},
                    '所属项目': {'rich_text': [{'text': {'content': ptitle}}]},
                    '负责人': {'select': {'name': '其他'}},
                    '状态': {'select': {'name': '未开始'}},
                },
            })
            if '_err' in r:
                failed.append(f'{ptitle} {num}: {r.get("_body", "")[:80]}')
            else:
                created += 1
            time.sleep(0.38)  # Notion ~3 rps 限速
            if (created + len(failed)) % 20 == 0:
                print(f'  进度: 新建 {created}, 失败 {len(failed)}', flush=True)
    print(f'完成: 新建 {created}, 跳过 {skipped}, 失败 {len(failed)}', flush=True)
    for f in failed[:10]:
        print('  FAIL:', f, flush=True)

if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""
创建 Notion「项目文档库」并为 15 个项目批量生成 P001-P008 文档。
API: Notion 2025-09-03
运行: python tools/create_project_docs.py
依赖: 环境变量 NOTION_TOKEN
"""
import os, json, time, urllib.request, urllib.error, sys

TOKEN = os.environ['NOTION_TOKEN']
API = '2025-09-03'
H = {'Authorization': f'Bearer {TOKEN}', 'Notion-Version': API, 'Content-Type': 'application/json'}
PROJECTS_DB = '4226f757-e9c9-812e-97e3-caddf180ffc2'  # 项目管理库
DOCS_DB = '4276f757-e9c9-814e-8fe4-f1ae4a1859b3'      # 项目文档库（已建，旧版 API 可查）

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
PEOPLE = ['Dongqi HE', 'Xincheng YE', 'Xian ZOU', 'Yuxing WANG', 'Yuqi LIU', 'Dian QU', '其他']

def notion(method, path, body=None, retries=4, version=None):
    hdrs = dict(H)
    if version:
        hdrs['Notion-Version'] = version
    for a in range(retries):
        req = urllib.request.Request('https://api.notion.com/v1' + path, method=method,
            headers=hdrs, data=json.dumps(body).encode() if body else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(1.5)
                continue
            print(f'  ! {e.code} {e.read().decode()[:250]}', flush=True)
            return {'_err': e.code}
        except Exception as ex:
            print(f'  ! {ex}', flush=True)
            time.sleep(1)
    return {'_err': 'retry-exhausted'}

def props():
    return {
        '标题': {'title': {}},
        '文档编号': {'select': {'options': [{'name': x[0]} for x in DOCS]}},
        '阶段': {'select': {'options': [
            {'name': '售前/启动'}, {'name': '出发前'}, {'name': '出差前'},
            {'name': '现场'}, {'name': '交接'}]}},
        '一句话': {'rich_text': {}},
        '负责人': {'select': {'options': [{'name': p} for p in PEOPLE]}},
        '状态': {'select': {'options': [
            {'name': '未开始'}, {'name': '进行中'}, {'name': '已交付'}]}},
        '所属项目': {'relation': {'type': 'single',
                     'database_id': PROJECTS_DB, 'synced_property_ids': []}},
        '完成日期': {'date': {}},
        '文档链接': {'url': {}},
        '备注': {'rich_text': {}},
    }

def main():
    db_id = DOCS_DB
    # 1) 拉全部项目（旧版 API，已验证）
    projects, cursor = [], None
    while True:
        d = notion('POST', f'/databases/{PROJECTS_DB}/query',
                   {'page_size': 100, 'start_cursor': cursor}, version='2022-06-28')
        if '_err' in d:
            print('拉项目失败:', d); sys.exit(1)
        for p in d['results']:
            t = (p['properties'].get('项目名', {}).get('title') or [{}])[0].get('plain_text', '')
            projects.append((t, p['id']))
        if not d.get('has_more'):
            break
        cursor = d['next_cursor']
    print(f'项目数: {len(projects)}', flush=True)

    # 2) 幂等：拉现有文档页标题，跳过已存在的
    existing = set()
    cursor = None
    while True:
        d = notion('POST', f'/databases/{db_id}/query',
                   {'page_size': 100, 'start_cursor': cursor}, version='2022-06-28')
        if '_err' in d:
            print('查现有文档失败:', d); sys.exit(1)
        for p in d['results']:
            t = (p['properties'].get('标题', {}).get('title') or [{}])[0].get('plain_text', '')
            existing.add(t)
        if not d.get('has_more'):
            break
        cursor = d['next_cursor']
    print(f'现有文档页: {len(existing)}（已存在的会跳过）', flush=True)

    # 3) 批量生成 15*8 文档页
    created, skipped, failed = 0, 0, []
    for ptitle, pid in projects:
        for num, name, stage, desc in DOCS:
            ttl = f'{ptitle} - {num} {name}'
            if ttl in existing:
                skipped += 1
                continue
            body = {
                'parent': {'database_id': db_id},
                'properties': {
                    '标题': {'title': [{'text': {'content': ttl}}]},
                    '文档编号': {'select': {'name': num}},
                    '阶段': {'select': {'name': stage}},
                    '一句话': {'rich_text': [{'text': {'content': desc}}]},
                    '负责人': {'select': {'name': '其他'}},
                    '状态': {'select': {'name': '未开始'}},
                    '所属项目': {'relation': {'page_id': pid}},
                },
            }
            r = notion('POST', '/pages', body, version='2022-06-28')
            if '_err' in r:
                failed.append(f'{ptitle} {num}')
            else:
                created += 1
            time.sleep(0.35)  # Notion 限 ~3 rps
    print(f'完成: 新建 {created} 条, 跳过 {skipped} 条, 失败 {len(failed)} 条', flush=True)
    if failed:
        print('失败清单:', failed)
        with open(os.path.join(os.path.dirname(__file__), 'docs_failed.json'), 'w', encoding='utf-8') as f:
            json.dump(failed, f, ensure_ascii=False, indent=1)
    print(f'DB_ID = "{db_id}"')

if __name__ == '__main__':
    main()

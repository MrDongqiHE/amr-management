# -*- coding: utf-8 -*-
"""查 Notion 项目管理库，找到斯洛文尼亚项目的 page_id 和字段值"""
import json, os, urllib.request, ssl

NOTION_KEY = os.environ.get('NOTION_API_KEY') or ''
# 从 tools 里已知的 key 文件读
key_file = os.path.join(os.path.dirname(__file__), 'notion_key.txt')
if not NOTION_KEY and os.path.exists(key_file):
    NOTION_KEY = open(key_file, encoding='utf-8').read().strip()

ctx = ssl.create_default_context()

def req(method, url, body=None):
    headers = {'Authorization': f'Bearer {NOTION_KEY}', 'Notion-Version': '2022-06-28', 'Content-Type': 'application/json'}
    data = json.dumps(body).encode() if body else None
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, context=ctx, timeout=30) as resp:
        return resp.status, json.loads(resp.read().decode())

# 项目管理库（真项目库，title 属性=项目名）
DB = '4226f757-e9c9-812e-97e3'  # 占位，下方覆盖
print('run with env NOTION_DB_ID')

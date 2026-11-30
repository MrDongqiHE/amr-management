# Supabase MCP 客户端 —— 复用 Claude Code 缓存的 OAuth token
# 用法: from mcp_supabase import call_tool, sql
#   sql("select 1 as ok")
#   call_tool("list_tables", {"schemas": ["public"]})
import json, urllib.request, urllib.error

CFG_PATH = r'C:\Users\dongqi.he\.claude\.credentials.json'
UA = 'claude-cli/1.0.60'
_session = None

def _entry():
    cfg = json.load(open(CFG_PATH, encoding='utf-8'))
    for k, v in cfg['mcpOAuth'].items():
        if v.get('serverName') == 'supabase' and v.get('accessToken') and 'zmpfjtnhldeckinukbcs' in v.get('serverUrl', ''):
            return v
    raise RuntimeError('no valid supabase mcp oauth entry')

def _http(url, payload, session=None):
    headers = {'Authorization': f'Bearer {_entry()["accessToken"]}',
               'Content-Type': 'application/json',
               'Accept': 'application/json, text/event-stream',
               'User-Agent': UA}
    if session:
        headers['Mcp-Session-Id'] = session
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, dict(r.headers), r.read().decode()

def _ensure_session():
    global _session
    if _session:
        return
    entry = _entry()
    s, h, b = _http(entry['serverUrl'],
                    {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
                     'params': {'protocolVersion': '2025-03-26', 'capabilities': {},
                                'clientInfo': {'name': 'claude-cli', 'version': '1.0.60'}}})
    assert s == 200, f'initialize failed: {s} {b[:300]}'
    _session = h.get('mcp-session-id') or h.get('Mcp-Session-Id')
    assert _session, f'no session header: {h}'
    try:
        _http(entry['serverUrl'], {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, _session)
    except urllib.error.HTTPError as e:
        if e.code not in (202, 204, 400):
            raise

def call_tool(name, arguments=None):
    _ensure_session()
    s, h, b = _http(_entry()['serverUrl'],
                    {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
                     'params': {'name': name, 'arguments': arguments or {}}}, _session)
    data = json.loads(b)
    if 'error' in data:
        return {'ok': False, 'status': s, 'error': data['error']}
    res = data.get('result', {})
    texts = [c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text']
    out = {'ok': not res.get('isError', False), 'status': s, 'text': '\n'.join(texts)}
    # 尝试解析 text 里的 JSON
    try:
        out['data'] = json.loads(out['text'])
    except Exception:
        pass
    return out

def sql(query):
    return call_tool('execute_sql', {'query': query})

if __name__ == '__main__':
    r = sql('select count(*) as n from public.project_deliverables')
    print('count deliverables:', r.get('ok'), r.get('text', r.get('error'))[:300])
    r2 = sql("select notion_project_id, name, sort_order from public.project_factories order by sort_order")
    print('factories:', r2.get('ok'), r2.get('text', r2.get('error'))[:400])
    r3 = sql("select table_name from information_schema.tables where table_schema='public' order by 1")
    print('tables:', r3.get('ok'), r3.get('text', r3.get('error'))[:600])

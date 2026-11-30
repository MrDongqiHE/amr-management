# Supabase MCP: 带 session 头完整调用
import json, urllib.request

cfg = json.load(open(r'C:\Users\dongqi.he\.claude\.credentials.json', encoding='utf-8'))
entry = cfg['mcpOAuth']['supabase|b56bd3c1d30369ef']
url = entry['serverUrl']
tok = entry['accessToken']
UA = 'claude-cli/1.0.60'

def mcp(body_dict, uid=None, session=None):
    headers = {'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json',
               'Accept': 'application/json, text/event-stream', 'User-Agent': UA}
    if session:
        headers['Mcp-Session-Id'] = session
    payload = {'jsonrpc': '2.0', 'method': body_dict['method']}
    if uid is not None:
        payload['id'] = uid
    if 'params' in body_dict:
        payload['params'] = body_dict['params']
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, dict(r.headers), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode()

s, h, b = mcp({'method': 'initialize', 'params': {'protocolVersion': '2025-03-26',
              'capabilities': {}, 'clientInfo': {'name': 'claude-cli', 'version': '1.0.60'}}}, uid=1)
print('initialize:', s)
session = h.get('Mcp-Session-Id') or h.get('mcp-session-id')
print('session:', session)
print('resp headers:', {k: v for k, v in h.items() if k.lower().startswith('mcp') or 'session' in k.lower()})

# initialized 通知 (带 session)
s2, h2, b2 = mcp({'method': 'notifications/initialized'}, session=session)
print('initialized:', s2, b2[:200])

# tools/list
s3, h3, b3 = mcp({'method': 'tools/list', 'params': {}}, uid=2, session=session)
print('tools/list:', s3)
try:
    data = json.loads(b3)
    for t in data.get('result', {}).get('tools', []):
        print(' -', t['name'], ':', (t.get('description') or '')[:80])
except Exception:
    print(b3[:600])

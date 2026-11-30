# Supabase MCP: initialize + list tools (走 Claude Code 缓存的 OAuth token)
import json, urllib.request

cfg = json.load(open(r'C:\Users\dongqi.he\.claude\.credentials.json', encoding='utf-8'))
entry = cfg['mcpOAuth']['supabase|b56bd3c1d30369ef']
url = entry['serverUrl']
tok = entry['accessToken']

def mcp(body_dict, uid=1):
    req = urllib.request.Request(
        url, data=json.dumps(body_dict).encode(),
        headers={'Authorization': f'Bearer {tok}',
                 'Content-Type': 'application/json',
                 'Accept': 'application/json, text/event-stream',
                 'User-Agent': 'claude-cli/1.0.60'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

# initialize
s, b = mcp({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
            'params': {'protocolVersion': '2025-03-26', 'capabilities': {},
                       'clientInfo': {'name': 'claude-cli', 'version': '1.0.60'}}})
print('initialize:', s)
print(b[:400])
print('---')

# initialized notification (stateful server 需要)
req = urllib.request.Request(
    url, data=json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}).encode(),
    headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json',
             'Accept': 'application/json, text/event-stream',
             'User-Agent': 'claude-cli/1.0.60'})
try:
    with urllib.request.urlopen(req, timeout=15) as r:
        print('initialized notify:', r.status)
except urllib.error.HTTPError as e:
    print('initialized notify:', e.code)

# tools/list
s, b = mcp({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list', 'params': {}}, uid=2)
print('tools/list:', s)
try:
    data = json.loads(b)
    tools = [t['name'] for t in data.get('result', {}).get('tools', [])]
    print('tools:', tools)
except Exception:
    print(b[:500])

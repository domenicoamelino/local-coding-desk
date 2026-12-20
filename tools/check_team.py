"""Check the real routing and MCP discovery without starting an editor or team."""
import argparse
import http.client
import json
from pathlib import Path
import subprocess
import sys

CONTROL = Path(__file__).resolve().parents[1] / 'platform/control'
sys.path.insert(0, str(CONTROL))
import routing


def inventory():
    conn = http.client.HTTPConnection('127.0.0.1', 11434, timeout=5)
    try:
        conn.request('GET', '/api/tags')
        res = conn.getresponse()
        if res.status != 200:
            raise SystemExit(f'Ollama returned HTTP {res.status}')
        return {m['name'] for m in json.load(res)['models']}
    except (OSError, ValueError, KeyError) as err:
        raise SystemExit(f'Cannot read local Ollama tags: {err}')
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ollama', action='store_true', help='also check local tags without loading weights')
    args = parser.parse_args()
    for profile in routing.PROFILES:
        cfg = routing.route(profile)
        print(profile, json.dumps(cfg))
    query = json.dumps(dict(jsonrpc='2.0', id=1, method='tools/list'))
    raw = subprocess.check_output([sys.executable, '-I', '-B', str(CONTROL/'platform_mcp.py')],
                                  input=query+'\n', text=True, timeout=10)
    names = {t['name'] for t in json.loads(raw)['result']['tools']}
    missing = {'team', 'status', 'questions', 'review', 'pause', 'resume'} - names
    if missing:
        raise SystemExit(f'Missing workspace tools: {missing}')
    print('PASS local routing and MCP tool discovery')
    if args.ollama:
        required = {routing.NEW, routing.G, routing.Q, routing.CODER,
                    'devstral-small-2:24b', 'qwen3.5:27b-q4_K_M'}
        missing = required - inventory()
        if missing:
            raise SystemExit('Missing Ollama tags: ' + ', '.join(sorted(missing)))
        print('PASS six tags present. Inference and RAM still need a live check.')


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""Chuyen 8 file .request.yaml thanh collection Postman dat OUTSIDE repo.

Khong can cac thu muc tests/ hay postman/ trong project: Newman chi can duong
dan tuyet doi toi file .json. Script nay chi doc cac file YAML nguon co san va
ghi ra D:\\KiểmThửPhầnMềm\\postman\\.

Chay: .venv\\Scripts\\python.exe auto_report_tests\\make_external_postman.py
"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'postman' / 'collections' / 'Pobby V13 - CN-10 Danh muc (GET-POST-PUT-DELETE)'
ENV_SRC = ROOT / 'postman' / 'environments' / 'Pobby V13 - Local.environment.yaml'
OUT = Path(r'D:\KiểmThửPhầnMềm\postman')
COLLECTION = OUT / 'Pobby_CN10.postman_collection.json'
ENVIRONMENT = OUT / 'Pobby_Local.postman_environment.json'
RUNNER = OUT / 'chay_postman.bat'


def build_item(path):
    raw = yaml.safe_load(path.read_text(encoding='utf-8'))
    name = path.name.replace('.request.yaml', '')
    request = {
        'method': raw['method'],
        'header': [
            {'key': k.strip(), 'value': str(v).strip()}
            for k, v in (raw.get('headers') or {}).items()
        ],
        'url': raw['url'],
    }
    body = raw.get('body')
    if body and body.get('content'):
        request['body'] = {
            'mode': 'raw',
            'raw': body['content'],
            'options': {'raw': {'language': 'json'}},
        }

    events = []
    for script in raw.get('scripts') or []:
        listen = {'beforeRequest': 'prerequest',
                  'afterResponse': 'test'}.get(script.get('type'))
        if not listen:
            continue
        events.append({
            'listen': listen,
            'script': {'type': 'text/javascript', 'exec': script['code'].splitlines()},
        })

    item = {'id': name[:40], 'name': name, 'request': request}
    if events:
        item['event'] = events
    return item, int(raw.get('order', 0))


def main():
    items = [build_item(p) for p in SRC.glob('*.request.yaml')]
    items.sort(key=lambda x: x[1])

    collection = {
        'info': {
            '_postman_id': 'pobby-cn10-danh-muc-v13',
            'name': 'Pobby V13 - CN-10 Danh muc (GET-POST-PUT-DELETE)',
            'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
        },
        'item': [x[0] for x in items],
        'variable': [
            {'key': 'baseUrl', 'value': 'http://localhost:5000'},
            {'key': 'ten_danh_muc', 'value': ''},
            {'key': 'ten_danh_muc_moi', 'value': ''},
            {'key': 'category_id', 'value': ''},
        ],
    }

    env_yaml = yaml.safe_load(ENV_SRC.read_text(encoding='utf-8'))
    environment = {
        'id': 'pobby-v13-local',
        'name': env_yaml['name'],
        '_postman_variable_scope': 'environment',
        'values': [
            {'key': str(v['key']), 'value': str(v['value']),
             'type': 'default', 'enabled': True}
            for v in env_yaml['values']
        ],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    COLLECTION.write_text(json.dumps(collection, ensure_ascii=False, indent=2),
                          encoding='utf-8')
    ENVIRONMENT.write_text(json.dumps(environment, ensure_ascii=False, indent=2),
                           encoding='utf-8')
    RUNNER.write_text(
        '@echo off\r\n'
        'REM Chay Postman ma khong can dat file trong project\r\n'
        'cd /d "%~dp0"\r\n'
        'call npx --yes newman run "%~dp0Pobby_CN10.postman_collection.json" ^\r\n'
        '  -e "%~dp0Pobby_Local.postman_environment.json" ^\r\n'
        '  -r cli,json --reporter-json-export "%~dp0ket_qua.json"\r\n'
        'exit /b %errorlevel%\r\n',
        encoding='utf-8')

    assertions = sum(
        1 for item in collection['item']
        for ev in item.get('event', []) if ev['listen'] == 'test'
        for line in ev['script']['exec'] if 'pm.test(' in line
    )
    print('COLLECTION:', COLLECTION)
    print('ENVIRONMENT:', ENVIRONMENT)
    print('RUNNER:', RUNNER)
    print('requests:', len(collection['item']), '| pm.test lines:', assertions)


if __name__ == '__main__':
    main()

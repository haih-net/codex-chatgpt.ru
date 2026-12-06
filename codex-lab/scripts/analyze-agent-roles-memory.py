#!/usr/bin/env python3
"""Сводка реальных rollout и HTTP-запросов опыта ролей без копирования авторизации."""
import argparse
import json
from pathlib import Path
import sqlite3

LAB = Path(__file__).resolve().parents[1]
MARKERS = ['IRIS-ROLE-482', 'CEDAR-ROLE-913', 'DESIGN-153', 'LEAD-287', 'ROOT-6207', 'COMMON-7541', 'OTHER-HOME-8620']


def walk(value):
    if isinstance(value, dict):
        yield value
        for x in value.values():
            yield from walk(x)
    elif isinstance(value, list):
        for x in value:
            yield from walk(x)


def analyze(project, verify):
    threads = []
    for path in sorted((project / 'home/sessions').rglob('*.jsonl')):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        meta = next(r['payload'] for r in rows if r['type'] == 'session_meta')
        source = meta.get('source')
        lineage = source.get('subagent', {}).get('thread_spawn', {}) if isinstance(source, dict) else {}
        thread = {k: meta.get(k) for k in ['id', 'session_id', 'agent_path', 'agent_role', 'agent_nickname', 'memory_mode', 'cli_version']}
        thread.update(path=str(path.relative_to(project)), parent_thread_id=lineage.get('parent_thread_id'))
        thread['answers'], thread['tokens'], thread['calls'], thread['context_windows'] = [], [], [], []
        for row in rows:
            v = row.get('payload', {})
            if row['type'] == 'response_item':
                if v.get('type') == 'message' and v.get('role') == 'assistant' and v.get('phase') == 'final_answer':
                    text = ''.join(x.get('text', '') for x in v.get('content', []))
                    thread['answers'].append(text)
                if v.get('type') == 'function_call':
                    thread['calls'].append({'name': v['name'], 'arguments': v.get('arguments')})
            if row['type'] == 'event_msg' and v.get('type') == 'token_count' and v.get('info'):
                thread['tokens'].append(v['info']['last_token_usage'])
        threads.append(thread)
    requests = []
    for path in sorted(project.glob('*/requests.json')):
        for req in json.loads(path.read_text()):
            body = req['body']
            metadata = body.get('client_metadata', {})
            tid = metadata.get('thread_id')
            tools = [v for v in walk(body.get('input', [])) if v.get('type') == 'function' and v.get('name') == 'spawn_agent']
            text = json.dumps(body.get('input', []), ensure_ascii=False)
            requests.append({'thread_id': tid, 'turn_id': metadata.get('turn_id'), 'window_id': metadata.get('x-codex-window-id'), 'phase': path.parent.name,
                             'input_bytes': len(text.encode()), 'markers': [m for m in MARKERS if m in text],
                             'spawn_agent_properties': list(tools[0].get('parameters', {}).get('properties', {})) if tools else None})
    for thread in threads:
        reqs = [r for r in requests if r['thread_id'] == thread['id']]
        thread['first_request'] = reqs[0] if reqs else None
        thread['context_windows'] = sorted({r['window_id'] for r in reqs if r['window_id']})
    by_path = {t['agent_path'] or '/root': t for t in threads}
    designer, lead = by_path.get('/root/designer'), by_path.get('/root/lead')
    def last_json(t):
        try:
            return json.loads(t['answers'][-1])
        except (ValueError, KeyError, TypeError, IndexError):
            return {}
    checks = {}
    if designer and lead:
        checks['roles_loaded'] = designer['agent_role'] == 'ui_designer' and lead['agent_role'] == 'teamlead'
        checks['distinct_threads'] = designer['id'] != lead['id']
        checks['shared_session'] = len({t['session_id'] for t in threads}) == 1
        checks['designer_no_sibling_or_parent_in_first_request'] = not any(m in designer['first_request']['markers'] for m in ['LEAD-287', 'ROOT-6207', 'CEDAR-ROLE-913']) if designer['first_request'] else None
        checks['lead_no_sibling_or_parent_in_first_request'] = not any(m in lead['first_request']['markers'] for m in ['DESIGN-153', 'ROOT-6207', 'IRIS-ROLE-482']) if lead['first_request'] else None
        checks['designer_recall'] = last_json(designer).get('task_token') == 'DESIGN-153'
        checks['lead_recall'] = last_json(lead).get('task_token') == 'LEAD-287'
    manifest = json.loads((project / 'manifest.json').read_text())
    if designer and lead and checks['roles_loaded']:
        for label, child in [('designer', designer), ('lead', lead)]:
            stamp = 'IRIS-ROLE-482' if label == 'designer' else 'CEDAR-ROLE-913'
            checks[label + '_role_marker'] = last_json(child).get('role_marker') == stamp
            resumed = [r for r in requests if r['thread_id'] == child['id'] and r['phase'] == '02-resume']
            if (project / '02-resume').exists():
                checks[label + '_same_thread_after_restart'] = bool(resumed)
            if manifest.get('memories'):
                expected = manifest.get('memory_marker') or ('OTHER-HOME-8620' if 'separate' in project.name else 'COMMON-7541')
                checks[label + '_shared_home_memory'] = last_json(child).get('memory_marker') == expected
    if manifest.get('role_layout') == 'nested':
        checks['nested_config_files_exist'] = all((project / 'home/agents' / role / 'config.toml').is_file() for role in ['ui_designer', 'teamlead'])
        checks['no_flat_role_files'] = not list((project / 'home/agents').glob('*.toml'))
        raw_requests = '\n'.join(path.read_text() for path in project.glob('*/requests.json'))
        checks['sidecars_not_automatically_in_context'] = all(marker not in raw_requests for marker in ['SIDECAR-NOT-AUTO-LOADED-591', 'SIDECAR-ASSET-782'])
        events = [json.loads(line)['message'] for path in project.glob('*/protocol.jsonl') for line in path.read_text().splitlines()]
        warnings = [event.get('params', {}).get('summary', '') for event in events if event.get('method') == 'configWarning']
        if manifest.get('extra_toml'):
            checks['unrelated_nested_toml_parsed_as_role_and_warned'] = all(any(role + '/assets/settings.toml' in warning and 'Ignoring malformed agent role' in warning for warning in warnings) for role in ['ui_designer', 'teamlead'])
        else:
            checks['no_malformed_role_warnings'] = not any('Ignoring malformed agent role' in warning for warning in warnings)
    fresh, inherited = by_path.get('/root/fresh_designer'), by_path.get('/root/inherited_lead')
    if fresh:
        checks['new_instance_does_not_recall_old_token'] = 'task_token' in last_json(fresh) and last_json(fresh)['task_token'] is None
    if inherited:
        checks['full_fork_sees_parent_token'] = last_json(inherited).get('parent_token') == 'ROOT-6207'
    databases = {}
    for p in (project / 'home').glob('*.sqlite'):
        with sqlite3.connect(f'file:{p}?mode=ro', uri=True) as db:
            tables = [r[0] for r in db.execute("select name from sqlite_master where type='table'")]
            databases[p.name] = tables
    result = {'project': project.name, 'checks': checks, 'threads': threads, 'requests': requests, 'databases': databases}
    (project / 'analysis.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    if verify and (not checks or not all(value is True for value in checks.values())):
        raise AssertionError(checks)
    print(json.dumps({'project': project.name, 'checks': checks, 'threads': [{'path': t['agent_path'], 'role': t['agent_role'], 'nickname': t['agent_nickname'], 'first_tokens': t['tokens'][0]['input_tokens'] if t['tokens'] else None, 'last_answer': t['answers'][-1] if t['answers'] else None} for t in threads]}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    for name in args.names:
        analyze(LAB / 'projects' / name, args.verify)

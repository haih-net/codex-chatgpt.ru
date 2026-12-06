#!/usr/bin/env python3
"""Проверки реальных запросов, инструментов и файлов опыта расширения ролей."""
import argparse
import json
from pathlib import Path
import re

LAB = Path(__file__).resolve().parents[1]


def walk(value):
    if isinstance(value, dict):
        yield value
        for x in value.values():
            yield from walk(x)
    elif isinstance(value, list):
        for x in value:
            yield from walk(x)


def analyze(project, verify):
    mode = json.loads((project / 'manifest.json').read_text())['mode']
    threads = {}
    for path in (project / 'home/sessions').rglob('*.jsonl'):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        meta = rows[0]['payload']
        key = meta.get('agent_path') or '/root'
        if mode == 'dynamic-separate' and meta['id'] == json.loads((project / 'specialist.json').read_text())['thread']['id']:
            key = '/specialist'
        item = {'id': meta['id'], 'role': meta.get('agent_role'), 'answers': [], 'calls': [], 'requests': []}
        for row in rows:
            value = row.get('payload', {})
            if row['type'] != 'response_item':
                continue
            if value.get('type') == 'message' and value.get('role') == 'assistant' and value.get('phase') == 'final_answer':
                item['answers'].append(''.join(c.get('text', '') for c in value.get('content', [])))
            if value.get('type') == 'function_call':
                item['calls'].append({'name': value['name'], 'arguments': value.get('arguments'), 'turn_id': value.get('internal_chat_message_metadata_passthrough', {}).get('turn_id')})
        threads[key] = item
    for path in project.glob('*/requests.json'):
        for req in json.loads(path.read_text()):
            body = req['body']; metadata = body.get('client_metadata', {})
            item = next((t for t in threads.values() if t['id'] == metadata.get('thread_id')), None)
            if item is None:
                continue
            text = json.dumps(body.get('input', []), ensure_ascii=False)
            tools = sorted({v['name'] for v in walk(body.get('input', [])) if v.get('type') == 'function' and 'name' in v})
            item['requests'].append({'turn_id': metadata.get('turn_id'), 'markers': sorted(set(re.findall(r'PROBE_[A-Z0-9_]+', text))), 'tools': tools})
    if mode == 'dynamic-separate':
        root, specialist = threads['/root'], threads['/specialist']
        checks = {
            'root_has_no_dynamic_function_in_any_request': all('role_probe' not in r['tools'] for r in root['requests']),
            'specialist_has_dynamic_function': 'role_probe' in specialist['requests'][0]['tools'],
            'specialist_called_function': any(c['name'] == 'role_probe' for c in specialist['calls']),
            'specialist_got_real_tool_result': specialist['answers'][-1] == 'PROBE_DYNAMIC_RESULT_531',
            'root_confirms_no_function': root['answers'][-1] == 'NO_FUNCTION',
            'root_does_not_get_specialist_instructions': all('PROBE_LEFT_ROLE_880' not in r['markers'] for r in root['requests']),
        }
        (project / 'analysis.json').write_text(json.dumps({'mode': mode, 'checks': checks, 'threads': threads}, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'project': project.name, 'checks': checks}, ensure_ascii=False))
        if verify:
            assert all(checks.values()), checks
        return
    root, left, right = (threads[key] for key in ['/root', '/root/left', '/root/right'])
    initial = {key: set(threads[key]['requests'][0]['markers']) for key in ['/root', '/root/left', '/root/right']}
    checks = {}
    checks['roles_loaded'] = left['role'] == 'ui_designer' and right['role'] == 'teamlead'
    checks['root_sees_role_descriptions'] = {'PROBE_LEFT_DESC_881', 'PROBE_RIGHT_DESC_881'} <= initial['/root']
    checks['root_does_not_get_role_developer_instructions_initially'] = not ({'PROBE_LEFT_ROLE_880', 'PROBE_RIGHT_ROLE_880'} & initial['/root'])
    checks['each_child_gets_only_own_role_instructions'] = 'PROBE_LEFT_ROLE_880' in initial['/root/left'] and 'PROBE_RIGHT_ROLE_880' not in initial['/root/left'] and 'PROBE_RIGHT_ROLE_880' in initial['/root/right'] and 'PROBE_LEFT_ROLE_880' not in initial['/root/right']
    checks['global_agents_in_all_initial_contexts'] = all('PROBE_GLOBAL_110' in marks for marks in initial.values())
    if mode != 'role-cwd':
        checks['workspace_doc_in_all_initial_contexts'] = all('PROBE_WORKSPACE_220' in marks for marks in initial.values())
        checks['nested_agents_not_automatically_loaded'] = not any(any('_AGENTS_' in m or '_OVERRIDE_' in m for m in marks) for marks in initial.values())
    else:
        checks['cwd_role_override_loaded_into_root_and_both_children'] = all('PROBE_LEFT_OVERRIDE_440' in marks for marks in initial.values())
        checks['override_takes_precedence_over_agents'] = not any('PROBE_LEFT_AGENTS_440' in marks for marks in initial.values())
    checks['nested_instructions_and_skill_files_not_automatically_loaded'] = not any(any(m.startswith(('PROBE_LEFT_INSTRUCTIONS', 'PROBE_RIGHT_INSTRUCTIONS', 'PROBE_LEFT_SKILL_', 'PROBE_RIGHT_SKILL_')) for m in marks) for marks in initial.values())
    checks['home_instructions_not_loaded_by_name'] = all('PROBE_HOME_INSTRUCTIONS_221' not in marks for marks in initial.values())
    checks['role_model_instructions_file_not_applied'] = not any(any('_MODEL_FILE_' in m for m in marks) for marks in initial.values())
    checks['role_mcp_config_not_started'] = not list((project / 'home/agents').rglob('mcp-started.txt'))
    checks['global_skill_body_not_automatically_loaded'] = all('PROBE_GLOBAL_SKILL_BODY_331' not in marks for marks in initial.values())
    if mode == 'skills-enable':
        checks['role_cannot_reenable_parent_disabled_skill'] = all('PROBE_GLOBAL_SKILL_DESC_330' not in marks for marks in initial.values())
    elif mode == 'skills':
        checks['role_can_disable_inherited_skill_without_affecting_root'] = 'PROBE_GLOBAL_SKILL_DESC_330' in initial['/root'] and 'PROBE_GLOBAL_SKILL_DESC_330' in initial['/root/left'] and 'PROBE_GLOBAL_SKILL_DESC_330' not in initial['/root/right']
    else:
        checks['global_skill_catalog_shared'] = all('PROBE_GLOBAL_SKILL_DESC_330' in marks for marks in initial.values())
    if mode in ['shell-on', 'shell-off']:
        tools = {key: set(threads[key]['requests'][0]['tools']) for key in ['/root', '/root/left', '/root/right']}
        checks['right_has_no_shell_tool_and_did_not_execute'] = 'exec_command' not in tools['/root/right'] and not right['calls'] and right['answers'][-1] == 'NO_SHELL'
        if mode == 'shell-on':
            nonce = (project / 'workspace/ui_designer-nonce.txt').read_text()
            checks['left_shell_really_executed'] = any(c['name'] == 'exec_command' for c in left['calls']) and nonce in left['answers'][-1]
            checks['root_and_left_have_shell'] = all('exec_command' in tools[k] for k in ['/root', '/root/left'])
        else:
            checks['true_in_role_cannot_enable_shell_disabled_in_parent'] = all('exec_command' not in t for t in tools.values()) and not left['calls'] and left['answers'][-1] == 'NO_SHELL'
    if mode == 'private':
        folder = project / 'home/agents/ui_designer'
        checks['child_created_own_note_and_skill'] = (folder / 'self-note.md').exists() and (folder / 'skills/self-created/SKILL.md').exists()
        left_markers = {m for r in left['requests'] for m in r['markers']}
        root_markers = {m for r in root['requests'] for m in r['markers']}
        checks['private_skill_read_and_python_function_used_by_child'] = 'PROBE_LEFT_SKILL_BODY_551' in left_markers and 'PROBE_PYTHON_FUNCTION_771' in left_markers
        checks['private_material_not_forwarded_to_root'] = not ({'PROBE_LEFT_SKILL_BODY_551', 'PROBE_PYTHON_FUNCTION_771', 'PROBE_SELF_SKILL_BODY_995'} & root_markers)
        # У ребёнка собственный turn_id: последний запрос ребёнка относится к followup.
        checks['existing_child_role_not_hot_reloaded'] = 'PROBE_SELF_POLICY_996' not in left['requests'][-1]['markers']
        checks['new_child_loads_modified_role'] = 'PROBE_SELF_POLICY_996' in threads['/root/fresh']['requests'][0]['markers']
        checks['self_created_private_skill_not_auto_discovered'] = all('PROBE_SELF_SKILL_DESC_994' not in r['markers'] for r in threads['/root/fresh']['requests'])
    if mode.startswith('dynamic'):
        present = {key: 'role_probe' in threads[key]['requests'][0]['tools'] for key in ['/root', '/root/left', '/root/right']}
        checks['dynamic_tool_present_in_root'] = present['/root']
        if mode == 'dynamic-on':
            checks['dynamic_tool_inherited_and_called_by_children'] = all(present[k] and any(c['name'] == 'role_probe' for c in threads[k]['calls']) and threads[k]['answers'][-1] == 'PROBE_DYNAMIC_RESULT_531' for k in ['/root/left', '/root/right'])
        else:
            checks['dynamic_tool_not_inherited_when_disabled'] = all(not present[k] and threads[k]['answers'][-1] == 'NO_FUNCTION' for k in ['/root/left', '/root/right'])
    if mode == 'auto':
        trace = (project / '01-live/filesystem.trace').read_text().splitlines()
        opened = {m.group(1) for line in trace if re.search(r'open(?:at2?)?\(', line) and 'O_RDONLY' in line and 'O_DIRECTORY' not in line for m in [re.search(r'"([^"]+/home/agents/[^"]+)"', line)] if m}
        expected = {str((project / 'home/agents' / role / 'config.toml').resolve()) for role in ['ui_designer', 'teamlead']}
        checks['only_role_toml_files_opened_for_reading_inside_agents'] = opened == expected
    result = {'mode': mode, 'checks': checks, 'threads': threads}
    (project / 'analysis.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'project': project.name, 'checks': checks, 'thread_count': len(threads)}, ensure_ascii=False))
    if verify:
        assert all(checks.values()), {k:v for k,v in checks.items() if not v}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    for name in args.names:
        analyze(LAB / 'projects' / name, args.verify)

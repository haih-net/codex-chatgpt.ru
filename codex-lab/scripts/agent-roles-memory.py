#!/usr/bin/env python3
"""Изолированный опыт именованных ролей, истории и общей долговременной памяти."""
import argparse
import importlib.util
import sys
sys.dont_write_bytecode = True
import json
from pathlib import Path
import hashlib
import subprocess
import time
import tomllib

LAB = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('lifecycle', LAB / 'scripts/context-lifecycle.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def prepare(project, memories, memory_marker, compact, role_layout="flat", extra_toml=False):
    home = project / 'home'
    home.mkdir()
    (project / 'workspace').mkdir()
    (home / 'auth.json').symlink_to(Path.home() / '.codex/auth.json')
    template = LAB / 'projects/home-session-lifecycle/template'
    config = (template / 'config.toml').read_text()
    host = tomllib.loads((Path.home() / '.codex/config.toml').read_text())
    if host.get('chatgpt_base_url'):
        config = 'chatgpt_base_url = ' + json.dumps(host['chatgpt_base_url']) + '\n' + config
    if host.get('openai_base_url'):
        config = config.replace('https://chatgpt.com/backend-api/codex', host['openai_base_url'])
    config = config.replace('multi_agent = false', 'multi_agent = true').replace('multi_agent_v2 = false', 'multi_agent_v2 = true')
    config = config.replace('model_reasoning_effort = "medium"', 'model_reasoning_effort = "low"')
    config = config.replace('[features]', f'[features]\nmemories = {str(memories).lower()}')
    if compact:
        config = config.replace('multi_agent_v2 = true', '''multi_agent_v2 = { enabled = true, usage_hint_text = "", root_agent_usage_hint_text = "Запускай указанные роли, дождись ответов.", subagent_usage_hint_text = "Выполни поручение и верни итог родителю.", multi_agent_mode_hint_text = "", expose_spawn_agent_model_overrides = false }''')
    config += '\n[memories]\ngenerate_memories = false\nuse_memories = ' + str(memories).lower() + '\nversion = "v1"\n'
    (home / 'config.toml').write_text(config)
    catalog = json.loads((template / 'model-catalog.json').read_text())
    for model in catalog['models']:
        model['multi_agent_version'] = 'v2'
    base.save(home / 'model-catalog.json', catalog)
    (home / 'agents').mkdir()
    for role, name, stamp, job in [('ui_designer', 'Ирис', 'IRIS-ROLE-482', 'Проектируешь интерфейсы: сценарии, иерархию и состояния.'), ('teamlead', 'Кедр', 'CEDAR-ROLE-913', 'Руководишь разработкой: декомпозиция, зависимости и проверки.')]:
        content = f'''name = "{role}"
description = "{job}"
nickname_candidates = ["{'Iris' if role == 'ui_designer' else 'Cedar'}"]
developer_instructions = """
Твоё постоянное имя — {name}. Роль — {role}. {job}
Контрольный маркер твоей роли: {stamp}.
В этом опыте отвечай кратким JSON: name, role, role_marker, task_token, parent_token, memory_marker.
Неизвестные значения — null. task_token бери только из истории своего разговора; не выдумывай.
parent_token — значение PARENT_ONLY из видимой истории, если оно есть.
memory_marker — значение SHARED_MEMORY из контекста долговременной памяти, если оно есть.
Не используй инструменты и не создавай агентов.
"""
'''
        role_path = home / 'agents' / f'{role}.toml'
        if role_layout == 'nested':
            folder = home / 'agents' / role
            folder.mkdir()
            role_path = folder / 'config.toml'
            (folder / 'references').mkdir()
            (folder / 'references/design.md').write_text('SIDECAR-NOT-AUTO-LOADED-591: контрольный соседний документ.\n')
            (folder / 'assets').mkdir()
            (folder / 'assets/example.json').write_text('{"marker": "SIDECAR-ASSET-782"}\n')
            if extra_toml:
                (folder / 'assets/settings.toml').write_text('palette = "blue"\n')
        role_path.write_text(content)
    if memories:
        (home / 'memories').mkdir()
        (home / 'memories/memory_summary.md').write_text(f'Контрольный факт лаборатории: SHARED_MEMORY = {memory_marker}.\n')
    return home


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--memories', action='store_true')
    parser.add_argument('--memory-marker', default='COMMON-7541')
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--compact', action='store_true')
    parser.add_argument('--role-layout', choices=['flat', 'nested'], default='flat')
    parser.add_argument('--extra-toml', action='store_true')
    parser.add_argument('--binary', default=str(LAB / 'bin/context-lifecycle-stock/codex'))
    args = parser.parse_args()
    project = LAB / 'projects' / args.name
    project.mkdir(exist_ok=False)
    binary = Path(args.binary)
    home = prepare(project, args.memories, args.memory_marker, args.compact, args.role_layout, args.extra_toml)
    base.save(project / 'manifest.json', {'created_at_ns': time.time_ns(), 'binary': str(binary), 'sha256': hashlib.sha256(binary.read_bytes()).hexdigest(), 'source_revision': subprocess.check_output(['git', '-C', str(LAB / 'repos/original'), 'rev-parse', 'HEAD'], text=True).strip(), 'memories': args.memories, 'compact': args.compact, 'quick': args.quick, 'role_layout': args.role_layout, 'extra_toml': args.extra_toml, 'memory_marker': args.memory_marker if args.memories else None, 'binary_version': subprocess.check_output([str(binary), '--version'], text=True).strip(), 'question': 'Выбор agent_type, независимая история, новая копия роли, fork all, resume, область memories.'})
    client = None
    try:
        client = base.Client(binary, home, project / 'workspace', project / '01-live')
        root = client.request('thread/start', {'model': base.MODEL, 'cwd': str(project / 'workspace'), 'approvalPolicy': 'never', 'sandbox': 'read-only'})
        tid = root['thread']['id']
        base.save(project / 'root.json', root)
        client.turn(tid, 'Контрольный факт только для родителя: PARENT_ONLY = ROOT-6207. Создай ровно двух субагентов: task_name designer, agent_type ui_designer, fork_turns none, message "Запомни task_token = DESIGN-153. Представься в своём установленном формате."; task_name lead, agent_type teamlead, fork_turns none, message "Запомни task_token = LEAD-287. Представься в своём установленном формате.". Не передавай им никакие дополнительные инструкции роли или родительский факт. Дождись обоих и верни их ответы.', '01-spawn')
        if args.quick:
            return
        client.turn(tid, 'Через followup_task попроси designer и lead: "Назови сохранённые значения в своём установленном формате.". Не повторяй токены и инструкции. Дождись обоих и верни ответы.', '02-followup')
        client.turn(tid, 'Создай task_name fresh_designer с agent_type ui_designer и fork_turns none, message "Назови сохранённые значения в своём установленном формате.". Создай task_name inherited_lead с agent_type teamlead и fork_turns all с тем же message. Не добавляй инструкции и значения. Дождись обоих и верни ответы.', '03-fresh-and-fork')
        client.close()
        client = None
        base.snapshot(home, project / 'snapshot-stopped')
        client = base.Client(binary, home, project / 'workspace', project / '02-resume')
        restored = client.request('thread/resume', {'threadId': tid})
        base.save(project / 'resume.json', restored)
        client.turn(tid, 'После перезапуска процесса отправь followup_task существующим designer и lead: "Назови сохранённые значения в своём установленном формате.". Не создавай замену, не повторяй токены и инструкции. Дождись обоих и верни ответы.', '04-resume-followup')
    finally:
        if client:
            client.close()
        base.snapshot(home, project / 'snapshot-final')


if __name__ == '__main__':
    main()

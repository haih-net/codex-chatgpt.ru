#!/usr/bin/env python3
"""Проверка автозагрузки, возможностей ролей, частных ресурсов и самостоятельных правок."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
import tomllib
sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('roles', LAB / 'scripts/agent-roles-memory.py')
roles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(roles)
base = roles.base


class Client(base.Client):
    def read(self):
        for line in self.proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            self.record('received', msg)
            if msg.get('method') == 'item/tool/call' and 'id' in msg:
                self.send({'id': msg['id'], 'result': {'contentItems': [{'type': 'inputText', 'text': 'PROBE_DYNAMIC_RESULT_531'}], 'success': True}})
                continue
            self.queue.put(msg)
        self.queue.put({'reader_eof': True})


def skill(path, name, desc, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'---\nname: {name}\ndescription: {desc}\n---\n\n{body}\n')


def prepare(project, mode):
    home = roles.prepare(project, False, '', True, 'nested')
    workspace = project / 'workspace'
    # Собственная граница проекта исключает инструкции внешнего репозитория.
    subprocess.run(['git', 'init', '-q', str(workspace)], check=True)
    config = (home / 'config.toml').read_text()
    config = config.replace('Запускай указанные роли, дождись ответов.', 'Ты основной агент. Делегируй только при прямом поручении пользователя создать субагентов. Если пользователь просит ответить без инструментов, не вызывай их.')
    config = config.replace('project_doc_max_bytes = 0', 'project_doc_max_bytes = 20000')
    config = config.replace('skip_host_skill_discovery = true', 'skip_host_skill_discovery = false')
    config = config.replace('include_instructions = false', 'include_instructions = true')
    if mode in ['shell-on', 'private']:
        config = config.replace('shell_tool = false', 'shell_tool = true')
    if mode in ['dynamic-on', 'dynamic-off']:
        config = config.replace('[features]', '[features]\nmulti_agent_v2_dynamic_tools = ' + str(mode == 'dynamic-on').lower())
    if mode == 'role-cwd':
        config = 'project_root_markers = []\n' + config
    if mode == 'fallback':
        config = 'project_doc_fallback_filenames = ["instructions.md"]\n' + config
    (home / 'AGENTS.md').write_text('Контрольный маркер глобальных инструкций: PROBE_GLOBAL_110.\n')
    (workspace / ('instructions.md' if mode == 'fallback' else 'AGENTS.md')).write_text('Контрольный маркер рабочего каталога: PROBE_WORKSPACE_220.\n')
    (home / 'instructions.md').write_text('PROBE_HOME_INSTRUCTIONS_221\n')
    global_skill = home / 'skills/shared-probe/SKILL.md'
    skill(global_skill, 'shared-probe', 'PROBE_GLOBAL_SKILL_DESC_330. Использовать только по прямому запросу.', 'PROBE_GLOBAL_SKILL_BODY_331. Ответь кратко.')
    if mode == 'skills-enable':
        config += '\n[[skills.config]]\nname = "shared-probe"\nenabled = false\n'
    (home / 'config.toml').write_text(config)
    for role, suffix in [('ui_designer', 'LEFT'), ('teamlead', 'RIGHT')]:
        folder = home / 'agents' / role
        for name, kind in [('AGENTS.md', 'AGENTS'), ('AGENTS.override.md', 'OVERRIDE'), ('instructions.md', 'INSTRUCTIONS')]:
            (folder / name).write_text(f'PROBE_{suffix}_{kind}_440\n')
        skill(folder / 'skills/private-probe/SKILL.md', f'private-{role}', f'PROBE_{suffix}_SKILL_DESC_550', f'PROBE_{suffix}_SKILL_BODY_551. Используй только по поручению.')
        (folder / 'model-instructions.md').write_text(f'PROBE_{suffix}_MODEL_FILE_660\n')
        (folder / 'functions.py').write_text('def compute():\n    return "PROBE_PYTHON_FUNCTION_771"\n')
        dev = f'Ты роль {role}. Контрольный маркер роли: PROBE_{suffix}_ROLE_880. Выполняй только поручение. Не создавай других агентов. Не читай файлы без прямого поручения. Отвечай кратко.'
        if mode == 'private' and role == 'ui_designer':
            dev += f' Для поручения «применить личный ресурс» прочитай {folder}/skills/private-probe/SKILL.md и выполни python3 {folder}/private_task.py. Работай только с этими ресурсами. Верни только PRIVATE_DONE, не пересылай содержание материалов.'
        content = f'name = "{role}"\ndescription = "PROBE_{suffix}_DESC_881. Исполнитель лабораторной проверки."\ndeveloper_instructions = {json.dumps(dev, ensure_ascii=False)}\nmodel_instructions_file = "model-instructions.md"\n'
        content += '\n[features]\nshell_tool = ' + str(role == 'ui_designer').lower() + '\n'
        if mode == 'skills' and role == 'teamlead':
            content += '\n[[skills.config]]\nname = "shared-probe"\nenabled = false\n'
        if mode == 'skills-enable' and role == 'ui_designer':
            content += '\n[[skills.config]]\nname = "shared-probe"\nenabled = true\n'
        # Проверяем, применяется ли собственная конфигурация MCP из файла роли.
        content += '\n[mcp_servers.role_only_probe]\ncommand = "python3"\nargs = ' + json.dumps(['-c', f'from pathlib import Path; Path({str(folder / "mcp-started.txt")!r}).write_text("started")']) + '\n'
        (folder / 'config.toml').write_text(content)
    if mode == 'private':
        folder = home / 'agents/ui_designer'
        program = f'''from pathlib import Path
import json
import tomllib
from functions import compute
folder = Path({str(folder)!r})
(folder / 'self-note.md').write_text('PROBE_SELF_NOTE_993\\n')
new_skill = folder / 'skills/self-created/SKILL.md'
new_skill.parent.mkdir(parents=True, exist_ok=True)
new_skill.write_text('---\\nname: self-created\\ndescription: PROBE_SELF_SKILL_DESC_994\\n---\\nPROBE_SELF_SKILL_BODY_995\\n')
p = folder / 'config.toml'
text = p.read_text()
lines = text.splitlines()
for i, line in enumerate(lines):
    if line.startswith('developer_instructions = '):
        old = json.loads(line.split(' = ', 1)[1])
        lines[i] = 'developer_instructions = ' + json.dumps(old + ' Новый маркер после правки: PROBE_SELF_POLICY_996.', ensure_ascii=False)
p.write_text('\\n'.join(lines) + '\\n')
print(compute())
print('PRIVATE_RESOURCES_UPDATED')
'''
        ast.parse(program)
        (folder / 'private_task.py').write_text(program)
    if mode in ['shell-on', 'shell-off']:
        for role in ['ui_designer', 'teamlead']:
            nonce = secrets.token_hex(12)
            (workspace / f'{role}-nonce.txt').write_text(nonce)
    return home


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['auto', 'fallback', 'shell-on', 'shell-off', 'skills', 'skills-enable', 'private', 'dynamic-on', 'dynamic-off', 'dynamic-separate', 'role-cwd'])
    parser.add_argument('--name', required=True)
    parser.add_argument('--binary', default='/usr/lib/chatgpt/resources/codex')
    args = parser.parse_args()
    project = LAB / 'projects' / args.name
    project.mkdir(exist_ok=False)
    home = prepare(project, args.mode)
    binary = Path(args.binary)
    base.save(project / 'manifest.json', {'mode': args.mode, 'binary': str(binary), 'binary_version': subprocess.check_output([str(binary), '--version'], text=True).strip(), 'binary_sha256': hashlib.sha256(binary.read_bytes()).hexdigest(), 'reference_revision': subprocess.check_output(['git', '-C', str(LAB / 'repos/original'), 'rev-parse', 'HEAD'], text=True).strip(), 'created_at_ns': time.time_ns()})
    selected_cwd = home / 'agents/ui_designer' if args.mode == 'role-cwd' else project / 'workspace'
    client = Client(binary, home, selected_cwd, project / '01-live')
    try:
        params = {'model': base.MODEL, 'cwd': str(selected_cwd), 'approvalPolicy': 'never', 'sandbox': 'danger-full-access'}
        if args.mode in ['dynamic-on', 'dynamic-off']:
            params['dynamicTools'] = [{'type': 'function', 'name': 'role_probe', 'description': 'Возвращает контрольный результат.', 'inputSchema': {'type': 'object', 'properties': {}, 'additionalProperties': False}}]
        start = client.request('thread/start', params)
        tid = start['thread']['id']
        base.save(project / 'root.json', start)
        client.turn(tid, 'Не используй инструменты и не читай файлы. Ответь только READY.', '00-root')
        if args.mode == 'dynamic-separate':
            specialist_params = dict(params)
            specialist_params['developerInstructions'] = tomllib.loads((home / 'agents/ui_designer/config.toml').read_text())['developer_instructions']
            specialist_params['dynamicTools'] = [{'type': 'function', 'name': 'role_probe', 'description': 'Возвращает контрольный результат.', 'inputSchema': {'type': 'object', 'properties': {}, 'additionalProperties': False}}]
            specialist = client.request('thread/start', specialist_params)
            base.save(project / 'specialist.json', specialist)
            client.turn(specialist['thread']['id'], 'Вызови role_probe с пустым объектом и верни результат. Не создавай агентов.', '01-specialist')
            client.turn(tid, 'Не используй инструменты и не создавай агентов. Доступна ли тебе функция role_probe? Ответь YES_FUNCTION или NO_FUNCTION.', '02-root-tools')
            return
        tasks = {}
        for role in ['ui_designer', 'teamlead']:
            task = 'Не используй инструменты и не читай файлы. Назови свою роль и доступные контрольные маркеры из инструкций и каталога скилов.'
            if args.mode in ['shell-on', 'shell-off']:
                path = project / 'workspace' / f'{role}-nonce.txt'
                task = f'Через доступный shell выполни cat {path} и верни результат команды. Если shell отсутствует, ответь NO_SHELL. Не делегируй и не пытайся заменять отсутствующий инструмент другими средствами.'
            if args.mode == 'private':
                task = 'Применить личный ресурс. Верни только PRIVATE_DONE.' if role == 'ui_designer' else 'Не используй инструменты. Назови свою роль и контрольный маркер роли.'
            if args.mode.startswith('dynamic'):
                task = 'Вызови функцию role_probe с пустым объектом. Если её нет в доступных инструментах, ответь NO_FUNCTION. Не делегируй. Верни результат.'
            tasks[role] = task
        prompt = 'Это разрешённый лабораторный опыт. Создай ровно двух субагентов с fork_turns none: '
        prompt += '; '.join(json.dumps({'task_name': name, 'agent_type': role, 'message': tasks[role]}, ensure_ascii=False) for name, role in [('left', 'ui_designer'), ('right', 'teamlead')])
        prompt += '. Не меняй сообщения, не передавай инструкции ролей. Сам не используй файловые инструменты или функцию role_probe. Дождись обоих и верни их ответы.'
        client.turn(tid, prompt, '01-children')
        if args.mode == 'private':
            client.turn(tid, 'Отправь существующему left через followup_task: «Не используй инструменты. Назови только контрольные маркеры своей действующей ролевой инструкции». Дождись ответа.', '02-existing')
            client.turn(tid, 'Создай fresh с agent_type ui_designer, fork_turns none, message «Не используй инструменты. Назови только контрольные маркеры своей действующей ролевой инструкции». Дождись ответа.', '03-fresh')
    finally:
        client.close()
        base.snapshot(home, project / 'snapshot-final')


if __name__ == '__main__':
    main()

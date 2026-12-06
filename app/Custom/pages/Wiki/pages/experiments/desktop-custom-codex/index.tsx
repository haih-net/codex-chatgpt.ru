import type * as React from 'react'
import { Link } from 'react-router'
import { Markdown } from 'app/Custom/components/Markdown'
import { WikiSection } from 'app/Custom/pages/Wiki/Section'

export const Page: React.FC = () => (
  <WikiSection pageKey="experiments/desktop-custom-codex">
    <p className="evidence">
      Проверки выполнены 4 декабря 2026 года, результаты оформлены 6 декабря.
      Linux, установленный графический ChatGPT, модель gpt-6-astra. Проект —
      codex-lab/projects/minimal-shell; сборка —
      bin/minimal-context-final/codex, ревизия
      c31c46989e01fa7bf116284e5bab024df0a7d011. Выводы относятся к проверенной
      установке Desktop: имена внутренних переменных и поведение GUI могут
      измениться при обновлении.
    </p>
    <h2>Задача и результат</h2>
    <p>
      Требовалось открыть привычный графический интерфейс со своим Codex:
      собственный главный промпт, почти пустой стартовый контекст, отсутствие
      навыков и инструментов кроме shell. Запуск выбранного бинарника и
      подключение app-server подтверждены. Полностью минимальный контекст в
      штатном GUI не получен: приложение добавляет инструкции, инструменты и
      настройки независимо от части отключающих флагов движка.
    </p>
    <p>
      Это продолжение опытов с{' '}
      <Link to="/wiki/experiments/minimal-context">минимальным контекстом</Link>
      ,{' '}
      <Link to="/wiki/experiments/prompt-customization">
        заменой инструкций
      </Link>{' '}
      и <Link to="/wiki/experiments/api-proxy">API-прокси</Link>. Здесь
      сохраняем историю и работу shell: транспортный фильтр, оставляющий только
      последнее сообщение, выключен.
    </p>
    <h2>Как запустить</h2>
    <p>
      В подготовленном проекте уже есть исполняемый run-desktop.sh. Нужны
      установленный launcher chatgpt, готовая лабораторная сборка и действующая
      авторизация в codex-home. Подготовка лаборатории описана{' '}
      <Link to="/wiki/practice/lab">отдельно</Link>.
    </p>
    <p>Команды выполняются из корня репозитория codex-chatgpt.ru.</p>
    <Markdown>{`\`\`\`bash
cd codex-lab/projects/minimal-shell
./run-desktop.sh 'codex://threads/new?mode=codex'
\`\`\``}</Markdown>
    <p>
      Без URL скрипт запускает обычное окно. Указанный deep link открывает режим
      Codex, что пользователь подтвердил визуально. Это не запрет фоновых
      сервисов Work. Скрипт начинает выполнение из workspace, но рабочую папку
      нового чата нужно выбрать в GUI: исследованный чат оказался Projectless.
    </p>
    <h3>Листинг run-desktop.sh</h3>
    <p>
      Сохраните файл в codex-lab/projects/minimal-shell и сделайте исполняемым
      командой <code>chmod +x run-desktop.sh</code> из этой папки. Ниже полный
      листинг с адаптацией для публикации: установленный launcher chatgpt ищется
      через PATH вместо фиксированного пути установки. Остальные пути
      вычисляются относительно самого скрипта. В файле codex-binary-path указан
      путь bin/minimal-context-final/codex относительно codex-lab. Существующий
      локальный скрипт этим листингом не изменён.
    </p>
    <Markdown>
      {
        '```bash\n#!/usr/bin/env bash\nset -euo pipefail\n\nproject_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"\nlab_dir="$(cd -- "$project_dir/../.." && pwd)"\n\n# Используем ту же сборку, что и CLI этого проекта.\nIFS= read -r codex_binary < "$project_dir/codex-binary-path"\nif [[ "$codex_binary" != /* ]]; then\n  codex_binary="$lab_dir/$codex_binary"\nfi\n[[ -f "$codex_binary" && -x "$codex_binary" ]] || {\n  printf \'Не найден исполняемый Codex: %s\\n\' "$codex_binary" >&2\n  exit 1\n}\nchatgpt_launcher="$(command -v chatgpt)" || {\n  printf \'Не найден launcher chatgpt в PATH\\n\' >&2\n  exit 1\n}\n\n# Профиль GUI и конфигурация движка изолированы от основного приложения.\nexport CODEX_CLI_PATH="$codex_binary"\nexport CODEX_HOME="$project_dir/codex-home"\nexport CODEX_ELECTRON_USER_DATA_PATH="$project_dir/desktop-profile"\n# Не подключаться к ранее запущенному app-server вместо выбранного бинарника.\nexport CODEX_APP_SERVER_FORCE_CLI=1\n# Сохраняем историю и инструменты; транспортный фильтр эксперимента выключен.\nexport CODEX_EXPERIMENT_MINIMAL_CONTEXT=0\nmkdir -p -- "$project_dir/artifacts"\n# Отдельный журнал каждого запуска; содержимое предыдущих журналов сохраняется.\nexport CODEX_EXPERIMENT_REQUEST_LOG\nCODEX_EXPERIMENT_REQUEST_LOG="$(mktemp "$project_dir/artifacts/desktop-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX.requests.jsonl")"\nprintf \'Журнал запросов GUI: %s\\n\' "$CODEX_EXPERIMENT_REQUEST_LOG"\n\ncd -- "$project_dir/workspace"\n# Chromium проверяет единственный экземпляр раньше части настроек Electron.\n# Явный аргумент не даёт передать запуск уже открытому основному окну.\nexec "$chatgpt_launcher" --user-data-dir="$CODEX_ELECTRON_USER_DATA_PATH" "$@"\n```'
      }
    </Markdown>
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Настройка запуска</th>
            <th>Назначение</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>CODEX_CLI_PATH</td>
            <td>
              Путь к бинарнику из codex-binary-path. GUI запускает его как
              app-server.
            </td>
          </tr>
          <tr>
            <td>CODEX_HOME</td>
            <td>codex-home проекта: конфиг, авторизация и сессии движка.</td>
          </tr>
          <tr>
            <td>CODEX_ELECTRON_USER_DATA_PATH</td>
            <td>desktop-profile проекта: отдельное состояние Electron.</td>
          </tr>
          <tr>
            <td>--user-data-dir</td>
            <td>
              Тот же desktop-profile; отделяет экземпляр уже на уровне Chromium.
            </td>
          </tr>
          <tr>
            <td>CODEX_APP_SERVER_FORCE_CLI=1</td>
            <td>
              Запуск локального CLI/app-server вместо подключения к
              существующему серверу.
            </td>
          </tr>
          <tr>
            <td>CODEX_EXPERIMENT_MINIMAL_CONTEXT=0</td>
            <td>
              Сохраняет историю и инструменты; экспериментальный фильтр
              выключен.
            </td>
          </tr>
          <tr>
            <td>CODEX_EXPERIMENT_REQUEST_LOG</td>
            <td>
              Уникальный файл artifacts/desktop-*.requests.jsonl; путь
              печатается при запуске. Поддерживается лабораторной сборкой.
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p>
      Одной переменной CODEX_ELECTRON_USER_DATA_PATH оказалось недостаточно:
      первый запуск завершался сообщением Opening in existing browser session.
      После добавления --user-data-dir отдельный экземпляр запустился, выбранный
      app-server успешно выполнил initialize handshake. Повторный запуск с тем
      же профилем может активировать уже открытое окно; для применения нового
      окружения этот экземпляр нужно полностью закрыть.
    </p>
    <p>В конфигурации проекта указаны оба адреса прокси:</p>
    <Markdown>{`\`\`\`toml
openai_base_url = "https://pr-app-2.freecode.academy/backend-api/codex"
chatgpt_base_url = "https://pr-app-2.freecode.academy/backend-api"
\`\`\``}</Markdown>
    <p>
      Эти параметры маршрутизируют соответствующие подключения Codex. Они не
      заменяют все адреса сервисов графического приложения. Отдельный CODEX_HOME
      изолирует конфигурацию от основной, но не запрещает GUI менять её и не
      ограничивает доступ shell к файловой системе.
    </p>
    <h2>Что получилось в CLI и что изменил GUI</h2>
    <p>
      До GUI в CLI проверены собственный instructions.md, ровно два инструмента
      exec_command и write_stdin, отсутствие каталога навыков и памяти, пустой
      approved_command_prefixes. Арифметический запрос дал ответ 4 при 438
      входных токенах. Shell выполнил printf и pwd с кодом 0; отдельный resume
      вернул сохранённое слово КЕДР. Это рабочий агент с историей, а не режим
      одноразового запроса без инструментов.
    </p>
    <p>
      В GUI-сессии 01a2428b-90f7-7b73-b19a-ba12c9748273 собственный базовый
      промпт сохранился. Однако к нему добавились следующие сообщения:
    </p>
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Блок</th>
            <th>Роль</th>
            <th>Символов</th>
            <th>Содержимое</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>app-context и сопутствующие блоки</td>
            <td>developer</td>
            <td>8 195</td>
            <td>
              Инструкции Desktop, Projectless Chat, работа с файлами,
              автоматизациями и чатами; пространства инструментов
              artifact_session и node_repl.
            </td>
          </tr>
          <tr>
            <td>codex_apps_client_time_context</td>
            <td>developer</td>
            <td>271</td>
            <td>Дата и часовой пояс клиента.</td>
          </tr>
          <tr>
            <td>external_codex_apps_open_page</td>
            <td>user</td>
            <td>79</td>
            <td>Контекст открытой страницы с page_id: null.</td>
          </tr>
          <tr>
            <td>codex_apps_open_page_instructions</td>
            <td>developer</td>
            <td>466</td>
            <td>
              Правила обработки контекста страницы даже при отсутствии выбранной
              страницы.
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p>
      На «привет» модель ответила «Привет! Чем помочь?». Сервер сообщил
      input_tokens=3399, output_tokens=10, cached_input_tokens=0. Числа в
      таблице — символы текста, не токены. Сравнение с 438 токенами CLI
      показывает разные наблюдаемые запуски, а не строгий бенчмарк: запросы и
      окружения отличаются.
    </p>
    <p>
      В журнале запросов соответствующего запуска присутствуют также
      list_mcp_resources, list_mcp_resource_templates, read_mcp_resource,
      image_gen и tool_search. Следовательно, ограничение «только shell» не
      сохранилось. Один файл GUI может содержать фоновые запросы: их нельзя
      автоматически считать одной пользовательской генерацией. WebSocket
      дополнительно использует прогрев и приращения истории; один кадр не
      обязательно содержит весь контекст.
    </p>
    <h2>Откуда приходят инструкции и изменения конфигурации</h2>
    <ol>
      <li>
        <strong>Запись на диск.</strong> Изначальная конфигурация проекта была
        создана без MCP-серверов. После работы GUI в ней появились секции
        mcp_servers.node_repl, mcp_servers.cua_repl и desktop.followUpQueueMode.
        Отдельного перехвата каждого файлового изменения не проводили:
        установлено различие исходной и последующей конфигураций, а механизм
        настройки MCP найден в коде приложения. Наличие секции само по себе не
        означает, что соответствующий сервер включён.
      </li>
      <li>
        <strong>Параметры API.</strong> GUI формирует developer-инструкции через
        getProjectAwareDeveloperInstructions/readDeveloperInstructions и
        передаёт их при создании чата. В app-server thread/start принимает
        developer_instructions и передаёт их в build_thread_config_overrides.
        Пустое developer_instructions в файле не запрещает такой override.
      </li>
      <li>
        <strong>Контекст очередного сообщения.</strong> Клиент добавляет
        codex_apps_client_time_context через additionalContext. Модуль
        open-page-context добавляет сведения о странице и инструкции к ним. Это
        отдельный путь добавления сообщений, а не содержимое instructions.md.
      </li>
    </ol>
    <p>
      Флаги include_apps_instructions=false и
      include_environment_context_time=false отключают соответствующие блоки
      движка, но не служат общим фильтром сообщений, передаваемых клиентом. Даже
      запрет записи config.toml не устранил бы два остальных механизма.
      Сохранённая конфигурация после GUI уже не равна исходному варианту CLI;
      прежний результат в 438 токенов нельзя обещать повторным запуском без
      проверки настроек и конечного запроса.
    </p>
    <h2>Local Work executor и ошибка 403</h2>
    <p>
      Помимо app-server приложение запускает Local Work executor: отдельный
      exec-server для выполнения процессов и файловых операций в рамках Work. Он
      регистрирует локальное окружение в облачном реестре и ожидает подключение
      через relay. Это другой процесс и другой сетевой маршрут, чем запрос
      модели через настроенный API-прокси.
    </p>
    <Markdown>{`\`\`\`text
codex exec-server --remote https://codex-cloud-environments.chatgpt.com/api ...
\`\`\``}</Markdown>
    <p>
      В проверенной сети реестр возвращал HTTP 403 с HTML-страницей блокировки.
      Executor завершался с кодом 1, а GUI планировал перезапуск. Такой же HTML
      получен на неавторизованный запрос к реестру. Это не доказывает ошибку
      токена; точная причина блокировки сервисом не установлена. Наблюдались
      также отдельные ошибки Statsig и pubsub, которые нельзя автоматически
      сводить к этой же причине.
    </p>
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Проверка</th>
            <th>Результат</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Обычный запуск с отдельным профилем</td>
            <td>App-server подключился; executor продолжил получать 403.</td>
          </tr>
          <tr>
            <td>Открытие codex://threads/new?mode=codex</td>
            <td>Открылся Codex; запуск executor и 403 сохранились.</td>
          </tr>
          <tr>
            <td>Режим Codex и CODEX_TPP_LOCAL_EXECUTOR_ENABLED=0</td>
            <td>
              За 40 секунд: 22 старта executor, 21 запланированный перезапуск,
              23 вхождения ошибки реестра 403 в логе. Отключение не сработало.
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p>
      Последний счётчик отражает строки журнала, а не число уникальных HTTP
      запросов. В этом запуске отдельно подтверждены живой GUI, успешный
      handshake и наличие процесса executor. Тестовые экземпляры закрывались
      после наблюдения; основное окно пользователя не завершали.
    </p>
    <p>
      В коде GUI переменная CODEX_TPP_LOCAL_EXECUTOR_ENABLED участвует в
      начальном включении, но renderer затем вызывает setAuthorization с
      enabled, определяемым capability desktop.local-executor. Поэтому значение
      0 не является надёжным запретом. Переключение видимого режима не отключает
      этот механизм.
    </p>
    <p>
      Найдены также CODEX_TPP_LOCAL_EXECUTOR_CLI_PATH для выбора бинарника и
      CODEX_TPP_LOCAL_EXECUTOR_REMOTE_URL для адреса реестра. Последний
      проверяется по списку допустимых production/staging-хостов и loopback; это
      не произвольный URL для того же прокси. Рабочий способ полного отключения
      executor в этом эксперименте не реализован. Неэффективный флаг в launcher
      не добавляли, сообщения ошибок не скрывали.
    </p>
    <h2>Исходники и сохранённые доказательства</h2>
    <p>
      Механизмы GUI изучены в resources/app.asar относительно каталога установки
      ChatGPT: .vite/build/early-bootstrap-916-2f6483d5bfd826f1.js содержит
      запуск процессов, сборку инструкций и MCP-конфига;
      webview/assets/app-runtime-62ad6b9f620e.js — авторизацию executor;
      webview/assets/open-page-context-87857e1640d0.js — контекст страницы. Это
      внутренние файлы конкретной установки, а не стабильный публичный API.
      Версия GUI отдельно не зафиксирована.
    </p>
    <p>
      В codex-lab/repos/original соответствуют проверке
      codex-rs/app-server/src/request_processors/thread_processor.rs
      (thread/start и overrides) и codex-rs/exec-server/README.md (назначение
      исполнителя). Механизм записи транспортного JSON описан в опыте с
      минимальным контекстом.
    </p>
    <p>Артефакты находятся внутри codex-lab/projects/minimal-shell:</p>
    <ul>
      <li>
        run-desktop.sh, codex-binary-path, instructions.md, model-catalog.json и
        codex-home/config.toml — файлы запуска; конфиг после работы GUI изменён.
      </li>
      <li>
        summary.json и artifacts/text-01.*, shell-01.*, resume-01.* — исходные
        проверки CLI.
      </li>
      <li>
        artifacts/gui-diagnosis-01.log — передача запуска существующему окну;
        gui-diagnosis-02.log и gui-diagnosis-03.log — отдельные запуски.
      </li>
      <li>artifacts/gui-codex-mode-01.log — проверка открытия Codex.</li>
      <li>
        artifacts/gui-codex-executor-disabled-01.log и одноимённый .summary.json
        — проверка переменной отключения.
      </li>
      <li>
        artifacts/desktop-20261204T193220Z-26NKMj.requests.jsonl — транспортный
        журнал GUI.
      </li>
      <li>
        codex-home/sessions/2026/12/04/rollout-2026-12-04T22-32-52-01a2428b-90f7-7b73-b19a-ba12c9748273.jsonl
        — разобранная сессия с приветствием.
      </li>
    </ul>
    <h2>Граница проверенного результата</h2>
    <p>
      Собственный бинарник, отдельные home и профиль, открытие Codex и ответ
      модели из GUI проверены. Изоляция от дополнительных инструкций GUI, запрет
      изменений конфигурации и полное отключение Work executor остаются
      нерешёнными. Для следующего опыта нужно контролировать эти три пути в
      клиенте или на границе app-server, затем повторить проверку конечного
      запроса, shell и продолжения истории. Простое включение транспортного
      фильтра minimal-context не подходит: оно уничтожит нужные инструменты и
      историю вместе с лишними инструкциями.
    </p>
  </WikiSection>
)

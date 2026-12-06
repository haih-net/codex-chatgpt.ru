import type { WikiPageMetadata } from 'app/Custom/pages/Wiki/model'

export const metadata: WikiPageMetadata = {
  date: Date.parse('2026-12-06T12:00:00+03:00'),
  title: 'Графический ChatGPT с кастомным Codex',
  description:
    'Запуск GUI со своей сборкой Codex и отдельным профилем: проверенные переменные, дополнительные инструкции, изменения конфига и Local Work executor.',
  intro: (
    <>
      Подключили графический ChatGPT к лабораторной сборке Codex. Проверили
      изоляцию профиля, открытие режима Codex и фактический запрос модели.
      Собственный движок запускается, но GUI добавляет контекст и настройки:
      минимальный режим CLI не переносится в Desktop автоматически.
    </>
  ),
}

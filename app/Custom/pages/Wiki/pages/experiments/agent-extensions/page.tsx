import type { WikiPageMetadata } from 'app/Custom/pages/Wiki/model'

export const metadata: WikiPageMetadata = {
  date: 1796561700000,
  title: 'Расширение субагентов без лишнего контекста у родителя',
  description:
    'Проверка AGENTS.md и instructions.md внутри ролей, личных скилов и функций, самостоятельного изменения профиля и раздельного доступа к shell.',
  intro: (
    <>
      Какие файлы автоматически попадают в контекст, что наследуют субагенты и
      как дать специалисту личные материалы и инструменты. Выводы проверены по
      исходникам, реальным запросам модели и выполненным командам.
    </>
  ),
  sourceVersion: {
    revision: 'c31c46989e01fa7bf116284e5bab024df0a7d011',
    inspectionDate: '2026-12-06',
  },
}

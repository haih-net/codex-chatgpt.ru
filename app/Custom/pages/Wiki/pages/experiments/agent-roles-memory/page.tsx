import type { WikiPageMetadata } from 'app/Custom/pages/Wiki/model'

export const metadata: WikiPageMetadata = {
  date: 1796558400000,
  title: 'Именованные субагенты: роли, сессии и память',
  description:
    'Реальные прогоны Codex с дизайнером и тимлидом: agent_type, инструкции из TOML, отдельные истории, восстановление после перезапуска и общая память CODEX_HOME.',
  intro: (
    <>
      Две роли загружаются из файлов и выбираются по имени без повторной
      передачи инструкций. Истории экземпляров разделены и восстанавливаются, но
      встроенная долговременная память принадлежит общему CODEX_HOME, а не
      отдельной роли.
    </>
  ),
  sourceVersion: {
    revision: 'c31c46989e01fa7bf116284e5bab024df0a7d011',
    inspectionDate: '2026-12-06',
  },
}

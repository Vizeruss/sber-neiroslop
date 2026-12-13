# Технический дизайн

## Контекст

Сейчас оформление страниц задаётся разметкой и набором классов в `frontend/src/styles.css`: кнопки, панели, списки и состояния описываются отдельно на каждой странице. Из-за этого одинаковые элементы выглядят по-разному, а сложные контролы (фильтры, режимы отчёта, подтверждение удаления) реализованы самодельно. Нужен один слой компонентов и токенов, на который переходят все страницы.

## Цели и не цели

Цель — единый UI-kit и предсказуемое поведение интерактивных элементов. Не цель — менять API, данные, бизнес-логику, добавлять страницы, тёмную тему или переходить на серверную обработку `/prod`.

## Решения

### 1. ARK-UI только для интерактивных примитивов

ARK-UI — headless-библиотека: она не даёт готовых `Button`, `Card` и `Badge`. Поэтому:

- `Button`, `IconButton`, `Card`, `PageHeader`, `StatCard`, `Badge`, `EmptyState`, `Spinner`, `Alert` — house-компоненты на HTML с классами `.ui-*`;
- `Field`, `Select`, `Tabs`, `Dialog`, `Tooltip`, `Toast` — обёртки над ARK-UI с нашими классами и текстами.

Альтернатива — тащить вторую UI-библиотеку ради кнопок: отклонено, пользователь просил ARK-UI и минимальные зависимости.

### 2. Каталог `frontend/src/ui/`

```
ui/
  ui.css
  Icons.jsx
  Button.jsx
  Card.jsx
  Form.jsx
  Select.jsx
  Tabs.jsx
  Dialog.jsx
  Tooltip.jsx
  Toast.jsx
  Feedback.jsx
  index.js
```

`ui.css` содержит токены, сброс, типографику и стили компонентов; `styles.css` — только каркас страниц (sidebar, topbar, content, сетки) на этих токенах. `ui.css` импортируется в `main.jsx` раньше `styles.css`.

### 3. Токены

Токены задаются в `:root`:

- цвет: `--ui-bg`, `--ui-surface`, `--ui-surface-muted`, `--ui-border`, `--ui-border-strong`, `--ui-text`, `--ui-muted`, `--ui-primary`, `--ui-primary-hover`, `--ui-primary-soft`, `--ui-danger`, `--ui-danger-bg`;
- отступы: `--ui-space-1…8` (4…48 px);
- типографика: `--ui-text-xs…3xl`, `--ui-font`;
- форма: `--ui-radius: 0px`, `--ui-border-width: 1px`;
- фокус: `--ui-focus-width: 2px`, `--ui-focus-offset: 2px`;
- тень: `--ui-shadow-popover`, `--ui-shadow-composer`.

Значения сохраняют предыдущую пастельную оранжевую тему, но переименованы в `--ui-*`, чтобы новые компоненты не зависели от старых ad-hoc переменных.

### 4. `Select` на ARK-UI

`SelectField` создаёт `ListCollection` из пар `{label, value}` и рендерит `Select.Root` → `Control` → `Trigger` → `ValueText`/`Indicator` → `Portal` → `Positioner` → `Content` → `Item`. Управление controlled: `value` — массив из одного значения, `onValueChange` отдаёт строку. Для «все предприятия/подразделения» используется значение `all`; страница переводит его в пустую строку. `positioning` — `sameWidth`, `fitViewport`, `bottom-start`. `HiddenSelect` сохраняет нативную форму и автозаполнение.

### 5. `Tabs` на ARK-UI

`SegmentedTabs` принимает `value`, `options` и `onValueChange`, рендерит `Tabs.Root` → `Tabs.List` → `Tabs.Trigger`, а содержимое — через `Tabs.Content` по `content`-словарю. Так сохраняется ARIA-связь `tab`/`tabpanel`, а `ReportCard` получает готовый переключатель «График/Таблица/Текст».

### 6. `Dialog` вместо `window.confirm`

В `App.jsx` появляется состояние `deleteTarget`; кнопка удаления открывает `ConfirmDialog` (`role="alertdialog"`, `lazyMount`, `unmountOnExit`). Подтверждение вызывает прежнюю функцию удаления, отмена закрывает диалог. Это даёт управление фокусом и единый вид подтверждения.

### 7. `Toast` вместо `window.alert`

`ToastProvider` монтируется в `main.jsx`, `toast` — модульный singleton. Ошибки обновления и результат пакетного обновления показываются уведомлениями; ошибки загрузки диалогов остаются `Alert` в контексте чата. В эффектах уведомления не создаются, поэтому `queueMicrotask` не требуется.

### 8. `Field` и `Tooltip`

`TextField`/`TextareaField` строятся на `Field.Root`/`Field.Label`/`Field.Input`/`Field.Textarea`; подпись может быть визуально скрытой (`sr-only`), но остаётся доступной. `Tooltip` оборачивает `Tooltip.Trigger asChild` вокруг `IconButton`, чтобы не появлялся лишний `button`.

### 9. Иконки

Иконки — собственные inline-SVG в `Icons.jsx` (`currentColor`, `strokeWidth=1.8`). Новая иконочная библиотека не добавляется.

### 10. Миграция

Страницы переписываются на компоненты UI-kit постепенно, но в одном изменении: сначала каталог, затем `main.jsx`, `App.jsx`, `Sidebar`, `ChatView`, `Overview`, `Dashboard`, `ReportsView`, `Results`. API и обработчики сохраняются; меняется только разметка и классы.

### 11. Совместимость с фоновым ответом `/prod`

Параллельно в бэкенде появилась фоновая обработка сообщений: `POST /prod/dialog/{id}/messages` для вопроса возвращает `status: pending`, а сервер сам дописывает ответ агента. Старый клиент вызывал `/ask` и дописывал ответ вторым запросом, из-за чего в диалоге появлялись два ответа и возникала гонка записи. Клиент проверяет `status` ответа: при `pending` он не отправляет сообщение `agent`, но по-прежнему вызывает `/ask` для интерактивной карточки отчёта. Полный переход на опрос статуса и отказ от `/ask` — отдельная задача; здесь только устранение дубля.

## Риски и компромиссы

- ARK-UI добавляет зависимость и вес бандла; это осознанная цена доступных контролов.
- Порталы ARK-UI рендерятся вне контейнера приложения, поэтому стили `Select`, `Dialog`, `Tooltip`, `Toast` должны быть глобальными в `ui.css`.
- Controlled `Select` чувствителен к пустым значениям: используется sentinel `all`, а не пустая строка.
- `Toast` требует обязательного провайдера: если забыть `ToastProvider`, уведомления не появятся.
- Тестов React в репозитории нет; проверка — сборка, CDP/DOM и ручные сценарии.
- В рабочем дереве параллельно меняется `/prod` (фоновая обработка); UI-kit её не касается, но e2e-проверка чата должна учитывать новое поведение бэкенда.

## Изменения файлов

- `frontend/package.json` — `@ark-ui/react`;
- `frontend/src/ui/**` — новый каталог;
- `frontend/src/main.jsx` — `ui.css`, `ToastProvider`;
- `frontend/src/App.jsx` — `ConfirmDialog`, `toast`, каркас;
- `frontend/src/components/**` — миграция;
- `frontend/src/Results.jsx` — `SegmentedTabs`, `Button`, `Card`;
- `frontend/src/styles.css` — каркас на токенах.

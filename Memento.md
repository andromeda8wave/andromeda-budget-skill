---
memento:
  description: "Public-safe operational memory for the andromeda-budget-skill: facts, project blocks, procedures, map, and verification sources for a new AI session."
  language: "ru"
  scope: "andromeda-budget-skill public repository"
  privacy: "No real transactions, balances, bank names, local user paths, credentials, or private database contents."
  last_updated: "2026-05-19"
---

# Memento: andromeda-budget-skill

Этот файл - сжатая операционная память проекта. Его задача - быстро ввести новую ИИ-сессию в контекст публичного скилла, не раскрывая персональные финансовые данные.

## 1. Татуировки: неизменные факты

- Проект - публичный OpenClaw workspace-skill для локального личного бюджета на SQLite.
- Публичный репозиторий должен содержать только код, схему, seed-данные, документацию, тесты и синтетические примеры.
- Реальные базы данных, WAL/SHM-файлы, raw-импорты, spreadsheet-файлы, бэкапы, экспорты и реальные транзакции никогда не коммитятся.
- Агент обязан использовать `scripts/budget_cli.py` для штатных операций; ручной SQL допустим только для диагностики и разработки.
- CLI использует параметризованные SQLite-запросы и не должен интерполировать пользовательский ввод в SQL.
- Все суммы транзакций хранятся положительными; знак в балансе определяется типом категории.
- Транзакции пишутся только на child categories, бюджеты - только на top-level categories.
- Переводы всегда создают пару `System - Outflow` и `System - Inflow` с общим `transfer_group`.
- Одиночные системные записи допустимы только как `adjust` с явной причиной: `correction`, `fee`, `reconcile`, `opening`, `credit-limit`.
- Скилл не даёт финансовых, кредитных, инвестиционных или affordability-советов; он сообщает только факты из базы.
- Перед публикацией обязательно прогонять privacy gate и проверять tracked files.
- Для финансовой и технической логики перед применением в новом окружении проверяй актуальные официальные источники и локальные тесты.
- Публичный статус: standalone repo подготовлен локально; public push остаётся отдельным действием только после явного подтверждения человека.
- Частные импорты, реальные остатки, реальные кошельки и staging-файлы относятся к private deployment и не должны попадать в этот публичный Memento.
- Следующие вероятные направления развития: безопасный CSV import workflow, команды управления справочниками и дальнейшая полировка локального HTML dashboard.

## 2. Полароиды: смысловые блоки системы

### P1. Публичный пакет скилла

Статус: принято решение. Причина: проект вынесен в отдельный standalone repository, чтобы не публиковать приватный OpenClaw workspace.

Описание: пакет содержит `SKILL.md`, CLI, SQL migrations/seeds, docs, tests, synthetic fixtures и пустой `data/.gitkeep`.

Зачем нужно: дать пользователям переносимый OpenClaw skill без зависимости от приватной истории или локального рабочего каталога.

Ключевые правила: публиковать только allowlisted файлы; не копировать реальные `data/` и `raw/`; не добавлять абсолютные user paths.

Типовые ошибки: случайно закоммитить SQLite DB, spreadsheet, bank export, кеши Python или локальный путь.

Проверка: `git ls-files`, `git check-ignore -v data/budget.db raw/example.xlsx`, privacy scan, unit tests.

Вход: исходники публичного repo.

Выход: GitHub-ready repository с локальным commit и без remote push до отдельного подтверждения.

### P2. Агентский интерфейс

Статус: активный. Причина: `SKILL.md` уже указывает агенту использовать CLI вместо ручного SQL.

Описание: OpenClaw загружает skill по metadata из `SKILL.md`; body описывает правила, setup и команды.

Зачем нужно: снизить риск ошибок агента при записи финансовых данных.

Ключевые правила: `init` перед первым использованием, `doctor` для проверки, mutating commands с `--dry-run` при сомнениях.

Типовые ошибки: записать транзакцию на top-level category; перепутать transfer и adjustment; ответить советом вместо фактической проверки бюджета.

Проверка: прочитать `SKILL.md`, выполнить синтетический add/transfer/report через CLI.

Вход: пользовательская просьба о записи, отчёте, балансе, бюджете или проверке покупки.

Выход: структурированный CLI output, предпочтительно `--json`.

### P3. SQLite модель и guardrails

Статус: проверяется. Причина: тесты покрывают базовые сценарии, но production data всегда нужно проверять через backup/copy.

Описание: core tables - `wallets`, `categories`, `transactions`, `budgets`; hardening - `schema_migrations`, `aliases`, transaction metadata.

Зачем нужно: сохранить простую модель личного бюджета, но добавить ограничения против типовых агентских ошибок.

Ключевые правила: включать `foreign_keys`, `busy_timeout`, WAL; хранить fingerprints для идемпотентности; использовать triggers для category shape.

Типовые ошибки: миграция existing DB без compatibility-проверки; seed-инъекция в непустую приватную базу; отчёт, считающий system transfers расходами.

Проверка: `doctor`, `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, тесты на transfer/report/duplicates.

Вход: SQLite DB path.

Выход: валидная база, где отчёты не завышают расходы системными операциями.

### P4. CLI runtime

Статус: активный. Причина: CLI реализует все v1 команды и покрыт unit tests.

Описание: `scripts/budget_cli.py` - stdlib-only Python CLI. Default DB path: `data/budget.db`; можно переопределить через `--db`.

Зачем нужно: дать агенту узкий, детерминированный интерфейс вместо SQL-by-prompt.

Ключевые правила: все ошибки возвращать nonzero; с `--json` выдавать structured output; mutating commands поддерживают `--dry-run`.

Типовые ошибки: забыть `--json` для агентского парсинга; не вызвать `init`; ожидать, что `--db` существует без parent directory.

Проверка: `python3 -m unittest discover -s tests`, `python3 -m py_compile scripts/budget_cli.py`.

Вход: CLI args.

Выход: JSON или человекочитаемый report.

### P5. Privacy gate

Статус: принято решение. Причина: проект предназначен для GitHub и должен быть безопасен до push.

Описание: privacy gate - набор проверок, который предотвращает публикацию private finance data.

Зачем нужно: financial data is sensitive; даже синтетический skill не должен случайно утянуть private artifacts.

Ключевые правила: `.gitignore` блокирует DB, raw, spreadsheets, backups, exports, caches; tracked CSV разрешён только в `tests/fixtures/`.

Типовые ошибки: relying on `.gitignore` after file already tracked; commit author metadata with private identity; privacy scan too narrow.

Проверка: `git ls-files`, `git status --short`, `git log -1 --format`, targeted `rg`, manual review of docs.

Вход: staged или committed repository.

Выход: clean tracked file list and generic commit metadata.

### P6. Документация и Memento

Статус: активный. Причина: docs уже есть, Memento нужен как быстрый context handoff для новых сессий.

Описание: README объясняет quick start; `docs/GETTING_STARTED.md` - setup flow; `docs/SCHEMA.md` - model; `PRIVACY.md` - publish checks; `Memento.md` - operational memory.

Зачем нужно: людям нужен вход в проект, агентам - правила работы и проверок.

Ключевые правила: docs публичные, без персональных данных; examples synthetic; technical docs in English except this Memento, which follows user language.

Типовые ошибки: продублировать приватную историю разработки; описать live private DB; добавить локальные absolute paths.

Проверка: privacy scan, manual read, consistency with current files.

Вход: public repo state.

Выход: documentation set ready for GitHub.

### P7. Частный импорт и эксплуатационный workflow

Статус: активный для частной установки, не часть публичного пакета. Причина: скилл уже используется с реальными данными, но repo должен оставаться public-safe.

Описание: private deployment может пересобирать локальную базу из staging CSV, применять сверочные корректировки и проверять итоги через CLI/SQL diagnostics. Эти действия документируются только как общий алгоритм, без реальных файлов, кошельков, сумм и комментариев.

Зачем нужно: сохранить опыт безопасной миграции и импорта, не загрязняя публичный repo персональными данными.

Ключевые правила: перед очисткой или миграцией делать timestamped backup; импортировать в контролируемом порядке; использовать deterministic `source` и `fingerprint`; после каждого этапа проверять row counts, контрольные суммы, `doctor`, `integrity_check` и `foreign_key_check`.

Типовые ошибки: импортировать поверх старых данных без идемпотентности; считать system transfers расходами; потерять одиночные корректировки; записать в публичную документацию реальные остатки или названия счетов.

Проверка: сверить количество строк, месячные суммы, известность категорий и кошельков; убедиться, что нет top-level transactions и child budgets.

Вход: private staging CSV и private DB copy.

Выход: валидная private DB, а в public repo остаются только generic алгоритмы.

### P8. HTML dashboard

Статус: активный. Причина: v1 реализован как self-contained HTML, который генерируется из локальной SQLite-базы.

Описание: dashboard - лёгкий локальный read-only HTML-интерфейс в визуальном стандарте Codex Aurora Glass. CLI обновляет private JSON snapshot и генерирует self-contained HTML, который можно открыть через `file://` без локального сервера.

Зачем нужно: дать человеку быстрый визуальный обзор без тяжёлой BI-системы и без передачи данных во внешние сервисы.

Ключевые правила: локальная работа, минимум сложности, фильтры по году/датам/кошелькам/категориям/транзакциям, аккуратная типографика, не перегружать экран декоративными элементами. Визуальный слой: светлый aurora background, frosted-glass panels, Codex-like system typography, cyan/violet/blue gradients, no external fonts/CDNs. Dashboard начинается сразу с filters panel, без metadata/header блока. Year filter должен быстро переключать доступные годы, а ручной ввод дат переводит период в Custom. Таблицы должны выглядеть как единая transparent glass surface; sticky headers/first column не должны превращаться в отдельные белые плашки. Top categories отображаются круговой диаграммой, total размещается в правой колонке над легендой и не перекрывает donut. Cumulative net cash flow показывает накопленный результат `income - expense` от нуля по месяцам выбранного периода; system movements в этой линии не учитываются. Selected category breakdown - treemap-прямоугольник с собственным selector: по умолчанию Auto/largest, но пользователь может выбрать любую top-level expense category независимо от глобального Top category filter; год/даты/кошельки/search при этом учитываются. Ending balance по кошелькам живёт рядом с monthly cash flow. Generated `data/dashboard/` files are private and ignored.

Типовые ошибки: строить громоздкую SaaS-панель вместо личного инструмента; смешивать системные переводы с расходами; не показывать cash flow bridge; раскрывать private data в public examples или tracked files.

Проверка: `dashboard --json` должен создавать JSON и HTML, dashboard должен открываться локально, корректно фильтровать данные, совпадать по totals с CLI reports и не зависеть от external finance services.

Вход: локальная SQLite DB.

Выход: private JSON snapshot and generated self-contained HTML.

## 3. Бумажки: алгоритмы и инструкции

### A1. Инициализируй новый локальный бюджет

Когда использовать: первый запуск skill или чистая тестовая база.

Входные данные: repository checkout, Python 3.10+, writable DB path.

Действия:

1. Перейди в корень repo.
2. Выполни `python3 scripts/budget_cli.py init --json`.
3. Выполни `python3 scripts/budget_cli.py doctor --json`.
4. Проверь, что `ok` равно `true`, wallet count равен `3`, child category count равен `27`.

Контрольные точки: `data/budget.db` создан локально, но не tracked; `doctor` показывает `integrity_check: ok`.

При ошибках: если DB path недоступен, проверь права и parent directory; если schema check failed, не продолжай запись данных.

Финальный результат: готовая пустая локальная база с seed categories/wallets.

### A2. Запиши транзакцию

Когда использовать: пользователь сообщает доход или расход.

Входные данные: date, positive amount, child category, wallet, optional comment/idempotency key.

Действия:

1. Проверь, что категория является child category.
2. Проверь, что wallet существует или есть alias.
3. Выполни `add` с `--json`; при риске дубля добавь `--idempotency-key`.
4. Если данные неоднозначны, задай один короткий уточняющий вопрос.
5. Подтверди запись по structured output.

Контрольные точки: `inserted: true` для новой записи; `inserted: false` для повторного idempotency key.

При ошибках: unknown wallet/category не обходи ручным SQL; попроси пользователя выбрать существующее значение или добавь отдельную поддерживаемую команду в будущей версии.

Финальный результат: одна валидная income/expense transaction.

### A3. Запиши перевод или корректировку

Когда использовать: money moves between wallets или нужна single system adjustment.

Входные данные: date, amount, wallets или adjustment direction/reason.

Действия:

1. Для движения между двумя кошельками используй `transfer`, не `add`.
2. Проверь, что source и destination wallet различаются.
3. Для одиночной операции используй `adjust` с explicit reason.
4. Запусти `balance --json` после записи, если пользователь просил остатки.

Контрольные точки: transfer создаёт две строки с одним `transfer_group`; adjustment создаёт одну system row с reason.

При ошибках: если причина adjustment не входит в allowlist, не выдумывай новую; предложи ближайшую или задай уточнение.

Финальный результат: баланс меняется корректно, отчёты расходов не завышаются system rows.

### A4. Построй месячный или недельный отчёт

Когда использовать: пользователь просит статистику, баланс, отчёт по месяцу или неделю.

Входные данные: `YYYY-MM` для month или start date `YYYY-MM-DD` для week.

Действия:

1. Выполни `report --month <YYYY-MM> --json` или `weekly --start <YYYY-MM-DD> --json`.
2. Смотри только `income` и `expense` totals; не смешивай system transfers с расходами.
3. Если нужны остатки, используй `balance --json`.
4. Формулируй выводы как факты, без advice.

Контрольные точки: month/week parsed successfully; categories sorted and totals rounded.

При ошибках: invalid date/month исправь через уточнение; если DB отсутствует, сначала `init`.

Финальный результат: factual report.

### A5. Проведи privacy gate перед GitHub push

Когда использовать: перед commit, tag, release, remote creation или push.

Входные данные: staged или committed repo.

Действия:

1. Выполни `git status --short`.
2. Выполни `git ls-files` и убедись, что нет DB, WAL/SHM, spreadsheets, backups, raw imports.
3. Выполни `git check-ignore -v data/budget.db raw/example.xlsx`.
4. Выполни targeted `rg` по private markers.
5. Выполни `python3 -m unittest discover -s tests`.
6. Выполни `python3 -m py_compile scripts/budget_cli.py`.
7. Выполни fresh `init` и `doctor` на `/tmp/budget-test.db`.
8. Проверь commit author/committer на generic public-safe values.

Контрольные точки: privacy scan has no matches; tracked file list is allowlisted; tests pass.

При ошибках: удали secret/private artifact из index, обнови `.gitignore`, при необходимости перепиши commit metadata до push.

Финальный результат: repository ready for GitHub push after explicit human approval.

### A6. Проверь миграцию existing DB безопасно

Когда использовать: перед применением CLI migration к реальной базе пользователя.

Входные данные: private DB path, temporary copy path.

Действия:

1. Создай timestamped backup или copy.
2. Работай только с copy.
3. Зафиксируй row counts core tables до миграции.
4. Запусти `init --db <copy> --json`.
5. Запусти `doctor --db <copy> --json`.
6. Сравни row counts после миграции.

Контрольные точки: counts core tables unchanged; `doctor.ok` true; no foreign key errors.

При ошибках: не применяй к live DB; исправь migration compatibility и повтори на новой copy.

Финальный результат: evidence-backed decision to migrate or stop.

### A7. Импортируй staging CSV в частную базу

Когда использовать: нужно загрузить исторические или банковские CSV в private deployment.

Входные данные: private DB path, staging CSV, ожидаемый формат колонок, маппинг кошельков и категорий.

Действия:

1. Создай timestamped backup live DB.
2. Валидируй CSV отдельно: headers, даты, положительные суммы, known wallets, known child categories, пустые обязательные поля.
3. Нормализуй даты и суммы в staging artifact вне public tracked files.
4. Проставь `source` и deterministic `fingerprint` для каждой строки.
5. Импортируй партиями; после каждой партии зафиксируй row count и контрольные суммы.
6. Для парных переводов заполняй общий `transfer_group`.
7. Для одиночных system rows заполняй `adjustment_reason`.
8. Запусти `doctor`, `PRAGMA integrity_check`, `PRAGMA foreign_key_check`.
9. Сверь итоги по годам, месяцам, кошелькам и категориям.

Контрольные точки: нет validation errors; нет top-level transactions; нет child budgets; totals совпадают с source/staging; повторный импорт не создаёт дублей.

При ошибках: останови импорт, сохрани report, не исправляй реальные данные догадками; уточни маппинг или нормализацию и повтори на backup/copy.

Финальный результат: private DB обновлена, public repo не содержит реальных CSV или чисел.

### A8. Обнови и открой локальный HTML dashboard

Когда использовать: пользователь просит "открыть дашборд", "показать dashboard" или "обновить dashboard".

Входные данные: DB path, optional output directory.

Действия:

1. Выполни `python3 scripts/budget_cli.py dashboard --open --json`.
2. Убедись, что команда обновила private JSON snapshot и self-contained HTML.
3. Если пользователь просит только обновить, можно запускать без `--open`.
4. При проверке сверяй generated totals с CLI `balance`, `report` и SQL контрольными суммами.
5. Убедись, что public examples используют synthetic data only.

Контрольные точки: интерфейс локальный, быстрый, не перегруженный, readable и glass-style; первый экран начинается с filters panel; year filter выставляет даты выбранного года; breakdown selector меняет treemap без изменения других графиков; cumulative net cash flow меняется вместе с периодом и фильтрами; таблицы не имеют контрастных белых sticky-плашек; фильтры меняют KPI, pie chart, treemap, monthly cash flow, wallet ending balances и transaction list; pie total не перекрывает donut; totals совпадают с источником; нет external resources; generated files ignored by git.

При ошибках: сначала проверь snapshot и правила знаков; затем UI bindings; не чинить расхождения косметикой.

Финальный результат: dashboard открыт или обновлён, данные не покинули локальную машину.

## 4. Настенная карта / схема

### Индекс материала

- T1-T15: project invariants, privacy, CLI-first behavior, category rules, advice boundary, private/public boundary, next development directions.
- P1-P8: package, agent interface, schema, CLI runtime, privacy gate, documentation, private import workflow, HTML dashboard.
- A1-A8: setup, write, transfer/adjust, reports, privacy gate, migration rehearsal, private CSV import, dashboard update/open.
- D1-D9: local project files, Memento instruction, and verification sources.

### Директория проекта и привязка полароидов

```text
andromeda-budget-skill/
├── SKILL.md                         # P2
├── README.md                        # P1, P6
├── Memento.md                       # P6
├── PRIVACY.md                       # P5
├── docs/
│   ├── GETTING_STARTED.md           # P6, A1-A4
│   └── SCHEMA.md                    # P3
├── dashboard/
│   └── template.html                # P8
├── migrations/
│   └── 001_init.sql                 # P3
├── seeds/
│   ├── categories.sql               # P3
│   └── wallets.sql                  # P3
├── scripts/
│   └── budget_cli.py                # P4
├── tests/
│   ├── fixtures/synthetic_transactions.csv
│   └── test_budget_cli.py           # P3-P5
└── data/
    └── .gitkeep                     # P5
```

### Связи и зависимости

- `SKILL.md` направляет агента к CLI.
- CLI применяет migrations/seeds, пишет SQLite, возвращает JSON.
- Migrations задают schema and triggers; seeds задают generic defaults.
- Tests фиксируют expected behavior CLI and schema.
- Privacy docs and `.gitignore` защищают GitHub package from private data.

### Текущее место на маршруте

Проект находится после initial hardening implementation and dashboard v1: CLI, schema, docs, tests и dashboard template обновлены локально. Следующие узлы маршрута - review/privacy gate, local commit, GitHub remote creation/push только после отдельного подтверждения, затем развитие import tooling and dashboard polish.

### Блокеры и риски

- Нет remote push approval в этом Memento; не пушить автоматически.
- Нет dedicated command для добавления wallets/categories; сейчас defaults and aliases ограничены seed data.
- Import pipeline из bank exports/screenshots не реализован в v1.
- HTML dashboard v1 следует проверять на fresh local snapshot перед пользовательской демонстрацией.
- Double-entry accounting и advanced credit tracking intentionally out of scope.
- Privacy scan must evolve with real contributor workflows.

### Закрытые развилки

- P1: выбран standalone repo вместо публикации из workspace repo, потому что это снижает риск утечки соседних файлов.
- P2: выбран CLI-first вместо raw SQL instructions, потому что agent-written SQL fragile for finance data.
- P3: оставлена simple SQLite budget model вместо double-entry rewrite, потому что v1 scope - hardening existing workflow.
- P5: public repo ships schema + seeds only, not demo DB, потому что даже anonymized DB повышает риск privacy mistakes.
- P7: private import procedures не переносятся в public repo как реальные файлы, потому что staging data is sensitive.

### Mermaid-схема процесса

```mermaid
flowchart TD
    A["User request"] --> B{"Is database initialized?"}
    B -- "No" --> C["Run init and doctor"]
    B -- "Yes" --> D["Classify action"]
    C --> D
    D --> E["add income or expense"]
    D --> F["transfer paired system rows"]
    D --> G["adjust single system row"]
    D --> H["set top-level budget"]
    D --> I["report, weekly, or balance"]
    D --> R["private CSV import workflow"]
    D --> S["local HTML dashboard"]
    E --> J["CLI writes parameterized SQLite"]
    F --> J
    G --> J
    H --> J
    R --> J
    I --> K["CLI reads SQLite"]
    S --> K
    J --> L["doctor and tests for verification"]
    K --> M["Factual response only"]
    L --> M
    M --> N{"Publishing?"}
    N -- "No" --> O["Stop"]
    N -- "Yes" --> P["Run privacy gate"]
    P --> Q["Commit or push only after approval"]
```

## 5. Досье

### D1. `SKILL.md`

Подтверждает: agent-facing workflow, setup, commands, advice boundary, category reference.

Дата проверки: 2026-05-19.

Доверие: высокое, repository source of truth for agent behavior.

Опираются: T4-T10, P2, A1-A4.

### D2. `scripts/budget_cli.py`

Подтверждает: CLI commands, parameterized writes, JSON errors, idempotency, transfer and adjustment behavior.

Дата проверки: 2026-05-19.

Доверие: высокое, executable implementation.

Опираются: T4-T9, P4, A1-A4, A6.

### D3. `migrations/001_init.sql`

Подтверждает: SQLite schema, triggers, indexes, guardrails, core and hardening tables.

Дата проверки: 2026-05-19.

Доверие: высокое, schema source.

Опираются: T5-T9, P3, A6.

### D4. `seeds/categories.sql` and `seeds/wallets.sql`

Подтверждает: public generic categories, wallets, and aliases.

Дата проверки: 2026-05-19.

Доверие: высокое, seed source.

Опираются: P3, A1-A4.

### D5. `tests/test_budget_cli.py`

Подтверждает: tested behavior for init, add, validation, transfer, adjustment, budget, report, idempotency, weekly reports, and post-command `--db`.

Дата проверки: 2026-05-19.

Доверие: высокое, automated regression checks.

Опираются: P3-P5, A1-A6.

### D6. `PRIVACY.md` and `.gitignore`

Подтверждает: publish checklist and ignored private artifact classes.

Дата проверки: 2026-05-19.

Доверие: высокое, privacy policy in repo.

Опираются: T2-T3, P5, A5.

### D7. OpenClaw Skills documentation

Источник: `https://docs.openclaw.ai/tools/skills`.

Подтверждает: skills are AgentSkills-compatible folders with `SKILL.md`; workspace skills live under `<workspace>/skills`.

Дата доступа: 2026-05-19.

Доверие: высокое, official docs; проверить актуальность перед changing installation guidance.

Опираются: P1, P2.

### D8. Memento instruction supplied for this task

Подтверждает: required five-layer structure, metadata, language, and quality rules for `Memento.md`.

Дата проверки: 2026-05-19.

Доверие: высокое, direct project instruction.

Опираются: весь файл.

### D9. Private import and dashboard planning experience

Подтверждает: practical lessons should be stored as public-safe algorithms, not as real finance data or local artifacts.

Дата проверки: 2026-05-19.

Доверие: среднее-высокое, based on current project work; implementation details require tests before being made reusable.

Опираются: T13-T15, P7-P8, A7-A8.

### Missing pages

- Нет public release URL, потому что remote push ещё не выполнен.
- Нет user-facing import guide for bank exports; import workflow пока описан как private-safe algorithm.
- Нет dedicated synthetic dashboard fixture beyond unit-test generated data; можно добавить перед public release.
- Нет maintainer release checklist beyond current privacy gate; добавить перед first public release.
- Нет compatibility matrix for Python versions and operating systems; текущий минимум указан как Python 3.10+.

## 6. Правила качества

- Отделяй факты от гипотез; будущие возможности помечай как out of scope или requiring verification.
- Не добавляй personal examples for convenience; synthetic examples only.
- Перед утверждением "готово" запускай fresh verification commands.
- Если меняешь schema или CLI behavior, сначала добавь или обнови tests.
- Если меняешь docs, проверь consistency with implementation and privacy gate.
- Если появляется новый data artifact, сначала реши, должен ли он быть tracked; default answer for finance data is no.

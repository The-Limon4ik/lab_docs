# Архитектура

> **Версия документа:** 1.0 · **Дата:** 12.12.2026 · **Автор:** АВТОР- Шуаев И. · **Относится к:** delivery-cli 0.1.0

Описание построено по модели [C4](https://c4model.com/) (уровни 1–3) и дополнено сценарием выполнения. Схемы написаны на Mermaid и отображаются на сайте документации и на GitHub.

## Уровень 1. Контекст системы

```mermaid
flowchart LR
    op["Оператор<br/>запускает расчёт"]
    adm["Системный администратор<br/>редактирует тарифы"]
    sys["delivery-cli<br/>расчёт стоимости доставки"]
    cfg[("configs/default.yaml<br/>тарифы, лимиты, логирование")]
    log[("delivery.log<br/>журнал работы")]

    op -- "аргументы CLI" --> sys
    sys -- "стоимость, ошибки<br/>(stdout / stderr, код выхода)" --> op
    adm -- "правит" --> cfg
    sys -- "читает" --> cfg
    sys -- "пишет" --> log
```

Внешних сетевых систем, баз данных и сервисов нет: утилита работает локально и без состояния между запусками.

## Уровень 2. Контейнеры

Система состоит из одного исполняемого процесса и двух файлов.

```mermaid
flowchart TB
    subgraph host["Рабочая станция / сервер"]
        proc["Процесс delivery-cli<br/>Python 3.10+, PyYAML"]
        yaml[("YAML-конфиг<br/>configs/default.yaml")]
        logf[("Файл журнала<br/>delivery.log, UTF-8")]
    end
    term["Терминал / вызывающий скрипт"]

    term -- "python -m src.cli ..." --> proc
    proc -- "stdout: Стоимость: N ₽" --> term
    proc -- "stderr: ошибки и записи журнала" --> term
    proc -- "yaml.safe_load" --> yaml
    proc -- "logging.FileHandler" --> logf
```

| Контейнер | Технология | Ответственность |
|---|---|---|
| Процесс delivery-cli | Python ≥ 3.10, PyYAML 6.0.2 | разбор аргументов, загрузка конфига, валидация, расчёт, вывод, код возврата |
| YAML-конфиг | YAML | тарифы (`tariffs`), ограничения (`limits`), логирование (`logging`) |
| Файл журнала | текстовый файл | история расчётов и ошибок; путь и уровень задаются в конфиге |

## Уровень 3. Компоненты процесса

```mermaid
flowchart LR
    cli["cli.py<br/>build_parser(), main()"]
    config["config.py<br/>load_config(), ConfigError"]
    delivery["delivery.py<br/>validate(), base_cost(),<br/>distance_cost(), calculate(),<br/>ValidationError"]
    logger["logger.py<br/>setup_logger()"]
    pyyaml(["PyYAML"])
    stdlog(["logging (stdlib)"])
    argp(["argparse (stdlib)"])

    cli --> config
    cli --> delivery
    cli --> logger
    cli --> argp
    config --> pyyaml
    logger --> stdlog
```

| Модуль | Роль | Побочные эффекты |
|---|---|---|
| `src/cli.py` | оркестрация: парсинг, порядок шагов, соответствие исключений кодам возврата | печать в stdout/stderr, `sys.exit` |
| `src/config.py` | чтение и структурная проверка YAML (корень — словарь, есть секции `tariffs` и `limits`) | чтение файла |
| `src/delivery.py` | бизнес-правила: проверка ограничений и формулы стоимости | **нет** (чистые функции) |
| `src/logger.py` | создание логгера с двумя обработчиками (файл и stderr) | создание/дозапись файла журнала |

Зависимости направлены строго от `cli` вниз: `delivery`, `config` и `logger` друг о друге не знают. Конфиг передаётся в `delivery` обычными словарями, поэтому бизнес-логику можно тестировать без файлов (так устроен `tests/test_delivery.py`).

## Сценарий выполнения

```mermaid
sequenceDiagram
    actor U as Оператор
    participant C as cli.main
    participant K as config.load_config
    participant L as logger.setup_logger
    participant D as delivery

    U->>C: --weight --distance [--express] [--insurance] [--config]
    Note over C: argparse: ошибка аргументов → код 2
    C->>K: load_config(path)
    K-->>C: dict или ConfigError
    Note over C: ConfigError → «Ошибка конфигурации», код 2
    C->>L: setup_logger(file, level)
    L-->>C: logger
    C->>D: validate(weight, distance, limits)
    D-->>C: ok или ValidationError
    Note over C: ValidationError → ERROR в журнал, «Ошибка ввода», код 1
    C->>D: calculate(weight, distance, express, insurance, tariffs)
    D-->>C: total
    Note over C: любое исключение → «Внутренняя ошибка», код 3
    C->>U: «Стоимость: N ₽», код 0
```

## Соответствие исключений кодам возврата

| Источник | Исключение / ситуация | Код | Сообщение |
|---|---|---|---|
| `argparse` | отсутствует обязательный аргумент, нечисловое значение | **2** | `usage: ...` и `delivery-cli: error: ...` в stderr |
| `config.load_config` | файл не найден, невалидный YAML, корень не словарь, нет секции | **2** | `Ошибка конфигурации: ...` |
| `delivery.validate` | `ValidationError`: значение вне диапазона или не число | **1** | `Ошибка ввода: ...` |
| `delivery.calculate` | любое `Exception` (например, нет ключа в `tariffs`) | **3** | `Внутренняя ошибка: ...` |
| — | успех | **0** | `Стоимость: N ₽` |

## Известные ограничения реализации

Эти места не соответствуют «идеальной» схеме кодов 0/1/2/3. Они **не исправлялись** (код в лабораторной не меняется) и зафиксированы как наблюдаемое поведение:

1. **Код 2 используется и `argparse`, и для ошибок конфига.** По коду выхода нельзя отличить «неверные аргументы» от «плохого конфига»; различает только текст в stderr.
2. **Неперехваченные исключения дают код 1 с трассировкой Python**, то есть неотличимы от ошибки ввода. Два подтверждённых случая: нет ключа в секции `limits` (`KeyError` в `validate`, вызывается вне блока, который ловит только `ValidationError`) и недоступный путь `logging.file` (`FileNotFoundError`/`PermissionError` при создании `FileHandler`).
3. **Конфиг проверяется только структурно:** наличие секций, но не ключей, типов и допустимых значений. Нет ключа в `tariffs` → код 3; строка вместо числа → код 3.
4. **Неизвестный уровень логирования** (`logging.level`) молча заменяется на `INFO`.
5. **Ошибки ввода пишутся в stderr дважды:** строка журнала (`[ERROR] ...`) и строка `Ошибка ввода: ...`.
6. **Подсказки `--help` содержат захардкоженные числа** (`+30%`, `0.1..50`), хотя реальные значения берутся из конфига.

Подробности и способы обхода — в [runbook](runbook.md#типовые-инциденты); решения, из-за которых это так получилось, — в [ADR](adr/002-exit-codes.md).

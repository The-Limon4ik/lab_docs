# API: спецификация CLI и модулей

> **Версия документа:** 1.0 · **Дата:** 12.12.2026 · **Автор:** АВТОР- Шуаев И. · **Относится к:** delivery-cli 0.1.0

CLI рассматривается как программный интерфейс: вход — аргументы и конфиг, выход — stdout, stderr и код возврата.

## Команда

```text
python -m src.cli --weight WEIGHT --distance DISTANCE [--express] [--insurance] [--config CONFIG]
```

Имя программы в справке — `delivery-cli`.

### Параметры

| Параметр | Тип | Обязательный | По умолчанию | Ограничения (из конфига по умолчанию) | Описание |
|---|---|---|---|---|---|
| `--weight` | float | да | — | 0.1 ≤ значение ≤ 50 | вес груза, кг |
| `--distance` | float | да | — | 1 ≤ значение ≤ 1000 | расстояние, км |
| `--express` | флаг | нет | выключен | — | экспресс-доставка, надбавка `tariffs.express_markup` |
| `--insurance` | флаг | нет | выключен | — | страхование, надбавка `tariffs.insurance_markup` |
| `--config` | строка | нет | `configs/default.yaml` | файл должен существовать и быть корректным YAML | путь к конфигу |
| `-h`, `--help` | флаг | нет | — | — | справка, код 0 |

Значения `nan` и `inf` синтаксически принимаются `argparse` как float, но отклоняются проверкой диапазона (код 1).

### Выход

| Канал | Содержимое |
|---|---|
| stdout | при успехе одна строка `Стоимость: <N.NN> ₽` |
| stderr | сообщения об ошибках (`Ошибка ввода: ...`, `Ошибка конфигурации: ...`, `Внутренняя ошибка: ...`), справка/ошибки `argparse`, дублирование записей журнала |
| файл журнала | записи `INFO` об успешных расчётах, `ERROR` об ошибках |

### Коды возврата и ошибки

| Код | Условие | Сообщение |
|---|---|---|
| 0 | успех | `Стоимость: N ₽` |
| 1 | `ValidationError`: вес или расстояние вне диапазона | `Ошибка ввода: weight must be in 0.1..50` / `distance must be in 1..1000` |
| 2 | `ConfigError` | `Ошибка конфигурации: Config file not found: <путь>` · `Invalid YAML in <путь>: ...` · `Config root must be a mapping` · `Missing required section: <секция>` |
| 2 | ошибка `argparse` | `delivery-cli: error: ...` |
| 3 | исключение в `calculate` | `Внутренняя ошибка: <текст>` |
| 1 | неперехваченное исключение (известное ограничение) | трассировка Python |

## Схема конфигурации

```yaml
tariffs:                       # обязательная секция
  base_cost: 200               # число, ₽
  weight_included_kg: 1        # число, кг
  weight_per_extra_kg: 50      # число, ₽ за начатый кг
  distance_included_km: 10     # число, км
  distance_per_extra_km: 20    # число, ₽ за начатый км
  express_markup: 0.30         # число, доля (0.30 = +30 %)
  insurance_markup: 0.05       # число, доля

limits:                        # обязательная секция
  weight_min: 0.1              # число, кг
  weight_max: 50
  distance_min: 1              # число, км
  distance_max: 1000

logging:                       # необязательная секция
  file: delivery.log           # строка; по умолчанию delivery.log
  level: INFO                  # DEBUG | INFO | WARNING | ERROR; по умолчанию INFO
```

Проверяется только: корень — словарь, есть секции `tariffs` и `limits`. Остальное не валидируется (см. [ограничения](architecture.md#известные-ограничения-реализации)).

## Python-функции

### `src/config.py`

| Сущность | Описание |
|---|---|
| `load_config(path: str = "configs/default.yaml") -> dict[str, Any]` | читает YAML (`yaml.safe_load`, UTF-8) и возвращает словарь; `ConfigError`, если файл не найден, YAML невалиден, корень не словарь или нет секции `tariffs` / `limits` |
| `ConfigError(Exception)` | ошибка чтения или проверки конфига |

### `src/delivery.py`

| Функция | Сигнатура | Возвращает / вызывает |
|---|---|---|
| `validate` | `(weight_kg, distance_km, limits: dict) -> None` | `ValidationError`, если значение — не `int`/`float` (включая `bool`) или выходит за границы `limits` (границы включены) |
| `base_cost` | `(weight_kg, tariffs: dict) -> float` | `base_cost`, если вес ≤ `weight_included_kg`; иначе `base_cost + ⌈вес − included⌉ · weight_per_extra_kg` |
| `distance_cost` | `(distance_km, tariffs: dict) -> float` | `0.0`, если расстояние ≤ `distance_included_km`; иначе `⌈расстояние − included⌉ · distance_per_extra_km` |
| `calculate` | `(weight_kg, distance_km, is_express, has_insurance, tariffs: dict) -> float` | `round((base_cost + distance_cost) · (1 + надбавки), 2)`; надбавки складываются |
| `ValidationError(ValueError)` | — | невалидные входные параметры |

### `src/logger.py`

| Функция | Сигнатура | Описание |
|---|---|---|
| `setup_logger` | `(name="delivery", log_file="delivery.log", level="INFO") -> logging.Logger` | настраивает логгер с `FileHandler` (UTF-8) и `StreamHandler(stderr)`; прежние обработчики удаляет; неизвестный уровень заменяется на `INFO` |

### `src/cli.py`

| Функция | Сигнатура | Описание |
|---|---|---|
| `build_parser` | `() -> argparse.ArgumentParser` | собирает парсер аргументов |
| `main` | `(argv: list[str] \| None = None) -> int` | выполняет сценарий и возвращает код выхода; при `argv=None` читает `sys.argv` |

### Пример использования из Python

```python
from src.config import load_config
from src.delivery import calculate, validate

cfg = load_config("configs/default.yaml")
validate(2.5, 15, cfg["limits"])
print(calculate(2.5, 15, True, False, cfg["tariffs"]))   # 520.0
```

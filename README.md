# docs-lab: лабораторная «Документирование ПО»

Starter-репозиторий для лабораторной работы по документированию программного обеспечения.

## О системе

**delivery-cli** — консольная утилита для расчёта стоимости доставки.

- Вход: `--weight` (кг), `--distance` (км), флаги `--express`, `--insurance`.
- Конфиг: `configs/default.yaml` (тарифы и ограничения).
- Логи: `delivery.log` + stderr.
- Коды возврата: `0` — успех, `1` — ошибка ввода, `2` — ошибка конфига, `3` — внутренняя ошибка.

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.cli --weight 2.5 --distance 15 --express
# Стоимость: 520.00 ₽
```

## Тесты

```bash
pytest
```

## Документация

Документы лежат в `docs/` (трек B: ISO/IEC/IEEE + docs-as-code):

- [Обзор](docs/README.md)
- [Руководство пользователя](docs/user-guide.md)
- [Runbook](docs/runbook.md)
- [Архитектура](docs/architecture.md)
- [ADR](docs/adr/001-yaml-config.md): [001](docs/adr/001-yaml-config.md), [002](docs/adr/002-exit-codes.md), [003](docs/adr/003-logging.md)
- [API (CLI)](docs/api.md)
- [Матрица трассировки](docs/traceability.md)
- [CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md)

Проверка соответствия документов коду: `python tools/verify_examples.py`.

Сайт документации (MkDocs Material):

```bash
mkdocs serve      # локально на http://127.0.0.1:8000
mkdocs build      # в папку site/
```

## Задание

См. методичку лабораторной. Код **не меняется** — только документируется.
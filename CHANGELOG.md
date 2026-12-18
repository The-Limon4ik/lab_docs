# Changelog

Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/), версионирование — [SemVer](https://semver.org/lang/ru/).

## [Unreleased]

### Added
- Комплект документации в `docs/`: обзор, архитектура (C4, 3 уровня), руководство пользователя, runbook, спецификация CLI, 3 ADR, матрица трассировки.
- Сайт документации на MkDocs Material (поддержка схем Mermaid).
- `tools/verify_examples.py`: проверка примеров и кодов возврата из документации относительно кода.
- `CONTRIBUTING.md` и этот файл.
- Шаг проверки примеров документации в CI (`.github/workflows/docs.yml`).

### Changed
- `README.md`: раздел «Документация» со ссылками на документы.
- `mkdocs.yml`: добавлены страница «Матрица трассировки» и отрисовка Mermaid.

### Fixed
- `pyproject.toml`: добавлено `pythonpath = ["."]` в настройки pytest — без него `pytest -q` не находил пакет `src` (`ModuleNotFoundError`) и CI «tests» падал. Код в `src/` не менялся.

## [0.1.0] - 2026-12-11

### Added
- CLI `delivery-cli` для расчёта стоимости доставки (`src/cli.py`).
- Расчёт по весу, расстоянию, надбавкам за экспресс и страхование (`src/delivery.py`).
- Загрузка тарифов и ограничений из YAML (`src/config.py`, `configs/default.yaml`).
- Логирование в файл и stderr (`src/logger.py`).
- Тесты расчёта и валидации (`tests/test_delivery.py`).

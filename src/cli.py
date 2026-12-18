"""CLI-интерфейс delivery-cli.

Коды возврата:
    0 — успех;
    1 — ошибка валидации ввода;
    2 — ошибка конфигурации;
    3 — внутренняя ошибка.
"""

import argparse
import sys

from src.config import ConfigError, load_config
from src.delivery import ValidationError, calculate, validate
from src.logger import setup_logger


def build_parser() -> argparse.ArgumentParser:
    """Собирает парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="delivery-cli",
        description="Расчёт стоимости доставки",
    )
    parser.add_argument("--weight", type=float, required=True,
                        help="Вес груза, кг (0.1..50)")
    parser.add_argument("--distance", type=float, required=True,
                        help="Расстояние, км (1..1000)")
    parser.add_argument("--express", action="store_true",
                        help="Экспресс-доставка (+30%%)")
    parser.add_argument("--insurance", action="store_true",
                        help="Страхование (+5%%)")
    parser.add_argument("--config", default="configs/default.yaml",
                        help="Путь к YAML-конфигу")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI. Возвращает код выхода."""
    args = build_parser().parse_args(argv)

    try:
        cfg = load_config(args.config)
    except ConfigError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        return 2

    log_cfg = cfg.get("logging", {})
    logger = setup_logger(
        log_file=log_cfg.get("file", "delivery.log"),
        level=log_cfg.get("level", "INFO"),
    )

    try:
        validate(args.weight, args.distance, cfg["limits"])
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"Ошибка ввода: {exc}", file=sys.stderr)
        return 1

    try:
        total = calculate(args.weight, args.distance,
                          args.express, args.insurance, cfg["tariffs"])
    except Exception as exc:  # noqa: BLE001 — верхнеуровневый перехват для CLI
        logger.exception("Unexpected error")
        print(f"Внутренняя ошибка: {exc}", file=sys.stderr)
        return 3

    logger.info(
        "Calculated: weight=%.2f distance=%.2f express=%s insurance=%s total=%.2f",
        args.weight, args.distance, args.express, args.insurance, total,
    )
    print(f"Стоимость: {total:.2f} ₽")
    return 0


if __name__ == "__main__":
    sys.exit(main())
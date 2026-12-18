"""Загрузка YAML-конфигурации delivery-cli."""

from typing import Any

import yaml


class ConfigError(Exception):
    """Ошибка чтения или валидации конфигурации."""


REQUIRED_SECTIONS = ("tariffs", "limits")


def load_config(path: str = "configs/default.yaml") -> dict[str, Any]:
    """Загружает конфиг из YAML-файла.

    Args:
        path: путь к YAML-файлу.

    Returns:
        Словарь с секциями tariffs, limits, logging.

    Raises:
        ConfigError: файл не найден, YAML невалиден,
            отсутствует обязательная секция или конфиг не является словарём.
    """
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except FileNotFoundError as exc:
        raise ConfigError(f"Config file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError("Config root must be a mapping")

    for section in REQUIRED_SECTIONS:
        if section not in data:
            raise ConfigError(f"Missing required section: {section}")

    return data
"""Настройка логирования для delivery-cli.

Логи пишутся одновременно в файл и в stderr.
"""

import logging
import sys


def setup_logger(name: str = "delivery",
                 log_file: str = "delivery.log",
                 level: str = "INFO") -> logging.Logger:
    """Создаёт и настраивает логгер.

    Args:
        name: имя логгера.
        log_file: путь к файлу лога.
        level: уровень логирования (DEBUG/INFO/WARNING/ERROR).

    Returns:
        Настроенный экземпляр logging.Logger.
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # очистка прежних обработчиков, чтобы не дублировать записи при повторном вызове
    for handler in list(logger.handlers):
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stderr)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger
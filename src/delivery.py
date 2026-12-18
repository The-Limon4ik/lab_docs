"""Расчёт стоимости доставки.

Правила:
    1. Базовая стоимость: 200 ₽ за первые 1 кг, далее +50 ₽ за каждый
       начатый кг сверх 1.
    2. Расстояние: первые 10 км включены; свыше 10 км — +20 ₽ за каждый
       начатый км.
    3. Экспресс-доставка: +30 % к сумме п.1–2.
    4. Страхование: +5 % к сумме п.1–2.
       Надбавки складываются аддитивно: express + insurance = +35 %.
    5. Ограничения: weight 0.1..50 кг, distance 1..1000 км.
    6. Результат округляется до 2 знаков.
"""

import math
from typing import Any


class ValidationError(ValueError):
    """Невалидные входные параметры."""


def validate(weight_kg: float, distance_km: float,
             limits: dict[str, Any]) -> None:
    """Проверяет входные параметры на соответствие ограничениям.

    Raises:
        ValidationError: если параметр не число или выходит за границы.
    """
    if isinstance(weight_kg, bool) or not isinstance(weight_kg, (int, float)):
        raise ValidationError("weight must be a number")
    if isinstance(distance_km, bool) or not isinstance(distance_km, (int, float)):
        raise ValidationError("distance must be a number")

    w_min, w_max = limits["weight_min"], limits["weight_max"]
    d_min, d_max = limits["distance_min"], limits["distance_max"]

    if not w_min <= weight_kg <= w_max:
        raise ValidationError(f"weight must be in {w_min}..{w_max}")
    if not d_min <= distance_km <= d_max:
        raise ValidationError(f"distance must be in {d_min}..{d_max}")


def base_cost(weight_kg: float, tariffs: dict[str, Any]) -> float:
    """Базовая стоимость по весу (п.1 правил)."""
    included = tariffs["weight_included_kg"]
    if weight_kg <= included:
        return float(tariffs["base_cost"])
    extra = math.ceil(weight_kg - included)
    return float(tariffs["base_cost"] + extra * tariffs["weight_per_extra_kg"])


def distance_cost(distance_km: float, tariffs: dict[str, Any]) -> float:
    """Надбавка за расстояние (п.2 правил)."""
    included = tariffs["distance_included_km"]
    if distance_km <= included:
        return 0.0
    extra = math.ceil(distance_km - included)
    return float(extra * tariffs["distance_per_extra_km"])


def calculate(weight_kg: float, distance_km: float,
              is_express: bool, has_insurance: bool,
              tariffs: dict[str, Any]) -> float:
    """Итоговая стоимость доставки, округлённая до 2 знаков."""
    subtotal = base_cost(weight_kg, tariffs) + distance_cost(distance_km, tariffs)

    markup = 0.0
    if is_express:
        markup += tariffs["express_markup"]
    if has_insurance:
        markup += tariffs["insurance_markup"]

    return round(subtotal * (1 + markup), 2)
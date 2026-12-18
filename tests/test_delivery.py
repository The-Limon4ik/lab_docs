"""Тесты расчёта доставки. Фиксируют текущее поведение."""

import pytest

from src.delivery import (
    ValidationError,
    base_cost,
    calculate,
    distance_cost,
    validate,
)

LIMITS = {
    "weight_min": 0.1,
    "weight_max": 50,
    "distance_min": 1,
    "distance_max": 1000,
}

TARIFFS = {
    "base_cost": 200,
    "weight_included_kg": 1,
    "weight_per_extra_kg": 50,
    "distance_included_km": 10,
    "distance_per_extra_km": 20,
    "express_markup": 0.30,
    "insurance_markup": 0.05,
}


# ---------- validate ----------

def test_validate_ok():
    validate(1.0, 10.0, LIMITS)


def test_validate_weight_too_small():
    with pytest.raises(ValidationError):
        validate(0.05, 10.0, LIMITS)


def test_validate_distance_too_big():
    with pytest.raises(ValidationError):
        validate(1.0, 1500.0, LIMITS)


def test_validate_rejects_bool():
    with pytest.raises(ValidationError):
        validate(True, 10.0, LIMITS)


# ---------- base_cost ----------

def test_base_cost_min_weight():
    assert base_cost(0.1, TARIFFS) == 200.0


def test_base_cost_2_1_kg():
    # 200 + ceil(2.1-1)*50 = 200 + 2*50 = 300
    assert base_cost(2.1, TARIFFS) == 300.0


# ---------- distance_cost ----------

def test_distance_cost_within_included():
    assert distance_cost(5.0, TARIFFS) == 0.0


def test_distance_cost_15_5_km():
    # ceil(15.5-10)*20 = 6*20 = 120
    assert distance_cost(15.5, TARIFFS) == 120.0


# ---------- calculate ----------

def test_calculate_basic():
    assert calculate(1.0, 10.0, False, False, TARIFFS) == 200.0


def test_calculate_express():
    assert calculate(1.0, 10.0, True, False, TARIFFS) == pytest.approx(260.0)


def test_calculate_insurance():
    assert calculate(1.0, 10.0, False, True, TARIFFS) == pytest.approx(210.0)


def test_calculate_both_markups_additive():
    # 200 * (1 + 0.30 + 0.05) = 200 * 1.35 = 270
    assert calculate(1.0, 10.0, True, True, TARIFFS) == pytest.approx(270.0)
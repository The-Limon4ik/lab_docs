"""Проверка согласованности документации с кодом.

Запускает CLI с примерами из документов и сверяет вывод и коды возврата.
Дополнительно проверяет, что в документах упомянуты все ключи конфига
и что docs/changelog.md совпадает с CHANGELOG.md.

Запуск из корня репозитория:  python tools/verify_examples.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CFG = ROOT / "configs" / "default.yaml"

results: list[tuple[str, bool, str]] = []


def run_cli(args: list[str], cwd: Path):
    return subprocess.run(
        [sys.executable, "-m", "src.cli", *args],
        cwd=cwd, capture_output=True, text=True, encoding="utf-8",
        env={"PYTHONPATH": str(ROOT), "PYTHONUTF8": "1", "PATH": ""},
    )


def check(case_id: str, desc: str, ok: bool) -> None:
    results.append((case_id, ok, desc))


def case(case_id, desc, args, code, out=None, err=None, cfg=DEFAULT_CFG, cwd=None):
    """Один запуск CLI: сверка кода возврата, stdout и фрагмента stderr."""
    with tempfile.TemporaryDirectory() as tmp:
        proc = run_cli([*args, "--config", str(cfg)] if cfg else args, cwd or Path(tmp))
    ok = proc.returncode == code
    if out is not None:
        ok = ok and proc.stdout.strip() == out
    if err is not None:
        ok = ok and err in proc.stderr
    detail = "" if ok else f" (код {proc.returncode}, stdout={proc.stdout!r}, stderr={proc.stderr[-200:]!r})"
    check(case_id, desc + detail, ok)


def make_cfg(tmp: Path, name: str, mutate=None, raw: str | None = None) -> Path:
    path = tmp / name
    if raw is not None:
        path.write_text(raw, encoding="utf-8")
        return path
    data = yaml.safe_load(DEFAULT_CFG.read_text(encoding="utf-8"))
    if mutate:
        mutate(data)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def main() -> int:
    # Успешные расчёты (примеры из руководства пользователя)
    case("V-01", "экспресс 2.5 кг / 15 км", ["--weight", "2.5", "--distance", "15", "--express"], 0, "Стоимость: 520.00 ₽")
    case("V-02", "экспресс + страховка", ["--weight", "2.5", "--distance", "15", "--express", "--insurance"], 0, "Стоимость: 540.00 ₽")
    case("V-03", "без опций, в пределах включённого", ["--weight", "1", "--distance", "5"], 0, "Стоимость: 200.00 ₽")
    case("V-04", "дробные значения со страховкой", ["--weight", "3.3", "--distance", "12.5", "--insurance"], 0, "Стоимость: 430.50 ₽")
    case("V-05", "максимум со всеми опциями", ["--weight", "50", "--distance", "1000", "--express", "--insurance"], 0, "Стоимость: 30307.50 ₽")
    case("V-06", "нижняя граница веса и расстояния", ["--weight", "0.1", "--distance", "1"], 0, "Стоимость: 200.00 ₽")
    case("V-07", "1.01 кг / 10.01 км — «начатые» единицы", ["--weight", "1.01", "--distance", "10.01"], 0, "Стоимость: 270.00 ₽")

    # Код 1: ошибки ввода
    case("V-10", "вес ниже минимума", ["--weight", "0.05", "--distance", "15"], 1, err="Ошибка ввода: weight must be in 0.1..50")
    case("V-11", "расстояние выше максимума", ["--weight", "1", "--distance", "5000"], 1, err="Ошибка ввода: distance must be in 1..1000")
    case("V-12", "вес выше максимума", ["--weight", "50.5", "--distance", "5"], 1, err="weight must be in 0.1..50")
    case("V-13", "nan отклоняется валидацией", ["--weight", "nan", "--distance", "5"], 1, err="Ошибка ввода")
    case("V-14", "inf отклоняется валидацией", ["--weight", "inf", "--distance", "5"], 1, err="Ошибка ввода")

    # Код 2: argparse
    case("V-20", "нечисловой вес", ["--weight", "abc", "--distance", "5"], 2, err="invalid float value: 'abc'")
    case("V-21", "нет обязательного --weight", ["--distance", "5"], 2, err="the following arguments are required: --weight")
    case("V-22", "справка", ["--help"], 0, err=None)

    # Код 2: конфиг
    case("V-30", "конфиг не найден", ["--weight", "1", "--distance", "5"], 2, err="Config file not found", cfg=ROOT / "nope.yaml")
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        bad = make_cfg(tmp, "bad.yaml", raw="tariffs: [\n")
        lst = make_cfg(tmp, "list.yaml", raw="- a\n")
        empty = make_cfg(tmp, "empty.yaml", raw="")
        nolim = make_cfg(tmp, "nolim.yaml", mutate=lambda d: d.pop("limits"))
        notar = make_cfg(tmp, "notar.yaml", mutate=lambda d: d.pop("tariffs"))
        case("V-31", "невалидный YAML", ["--weight", "1", "--distance", "5"], 2, err="Invalid YAML in", cfg=bad)
        case("V-32", "корень не словарь", ["--weight", "1", "--distance", "5"], 2, err="Config root must be a mapping", cfg=lst)
        case("V-33", "пустой файл", ["--weight", "1", "--distance", "5"], 2, err="Config root must be a mapping", cfg=empty)
        case("V-34", "нет секции limits", ["--weight", "1", "--distance", "5"], 2, err="Missing required section: limits", cfg=nolim)
        case("V-35", "нет секции tariffs", ["--weight", "1", "--distance", "5"], 2, err="Missing required section: tariffs", cfg=notar)

        # Код 3 и известные ограничения
        notarkey = make_cfg(tmp, "notarkey.yaml", mutate=lambda d: d["tariffs"].pop("express_markup"))
        strtar = make_cfg(tmp, "strtar.yaml", mutate=lambda d: d["tariffs"].__setitem__("base_cost", "abc"))
        case("V-40", "нет ключа в tariffs → код 3", ["--weight", "1", "--distance", "5", "--express"], 3, err="Внутренняя ошибка: 'express_markup'", cfg=notarkey)
        case("V-41", "нечисловой тариф → код 3", ["--weight", "1", "--distance", "5"], 3, err="Внутренняя ошибка", cfg=strtar)
        nolimkey = make_cfg(tmp, "nolimkey.yaml", mutate=lambda d: d["limits"].pop("weight_min"))
        case("V-42", "нет ключа в limits → код 1 + трассировка", ["--weight", "1", "--distance", "5"], 1, err="KeyError: 'weight_min'", cfg=nolimkey)
        badlog = make_cfg(tmp, "badlog.yaml", mutate=lambda d: d["logging"].__setitem__("file", str(tmp / "no" / "dir" / "x.log")))
        case("V-43", "недоступный путь журнала → код 1 + трассировка", ["--weight", "1", "--distance", "5"], 1, err="FileNotFoundError", cfg=badlog)

        # Конфиг: изменение тарифа (пример из runbook) и параметры логирования
        exp40 = make_cfg(tmp, "exp40.yaml", mutate=lambda d: d["tariffs"].__setitem__("express_markup", 0.40))
        case("V-50", "express_markup=0.40 → 560.00", ["--weight", "2.5", "--distance", "15", "--express"], 0, "Стоимость: 560.00 ₽", cfg=exp40)
        badlvl = make_cfg(tmp, "badlvl.yaml", mutate=lambda d: d["logging"].__setitem__("level", "VERBOSE"))
        case("V-51", "неизвестный уровень журнала → INFO, код 0", ["--weight", "1", "--distance", "5"], 0, "Стоимость: 200.00 ₽", cfg=badlvl)
        nolog = make_cfg(tmp, "nolog.yaml", mutate=lambda d: d.pop("logging"))
        case("V-52", "секция logging необязательна", ["--weight", "1", "--distance", "5"], 0, "Стоимость: 200.00 ₽", cfg=nolog)

        # Журнал: записи INFO и ERROR появляются в файле
        logfile = tmp / "run.log"
        logcfg = make_cfg(tmp, "logcfg.yaml", mutate=lambda d: d["logging"].__setitem__("file", str(logfile)))
        run_cli(["--weight", "2.5", "--distance", "15", "--express", "--config", str(logcfg)], tmp)
        run_cli(["--weight", "0.05", "--distance", "15", "--config", str(logcfg)], tmp)
        text = logfile.read_text(encoding="utf-8") if logfile.exists() else ""
        check("V-60", "в журнале есть запись INFO о расчёте (total=520.00)", "[INFO] delivery: Calculated:" in text and "total=520.00" in text)
        check("V-61", "в журнале есть запись ERROR о валидации", "[ERROR] delivery: Validation failed: weight must be in 0.1..50" in text)

    # Согласованность документов
    cfg_data = yaml.safe_load(DEFAULT_CFG.read_text(encoding="utf-8"))
    docs = {p: (ROOT / p).read_text(encoding="utf-8") for p in ("docs/api.md", "docs/runbook.md")}
    keys = [k for section in ("tariffs", "limits", "logging") for k in cfg_data[section]]
    for path, text in docs.items():
        missing = [k for k in keys if k not in text]
        check("V-70", f"{path}: упомянуты все ключи конфига" + (f" (нет: {missing})" if missing else ""), not missing)
    same = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8") == (ROOT / "docs/changelog.md").read_text(encoding="utf-8")
    check("V-71", "docs/changelog.md совпадает с CHANGELOG.md", same)

    width = max(len(c) for c, _, _ in results)
    for case_id, ok, desc in results:
        print(f"{'OK  ' if ok else 'FAIL'} {case_id.ljust(width)} {desc}")
    failed = [r for r in results if not r[1]]
    if failed:
        print(f"\nFAIL: не пройдено проверок: {len(failed)} из {len(results)}")
        return 1
    print(f"\nOK: все проверки пройдены ({len(results)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

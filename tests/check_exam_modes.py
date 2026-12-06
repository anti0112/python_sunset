"""Проверка режимов тренажёра ЕГЭ: банк КЕГЭ + генератор.

Запуск:  python tests/check_exam_modes.py
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

import exam       # noqa: E402
import exam_bank  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FAILS = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        FAILS.append(name)


def main():
    rng = random.Random(20261205)
    numbers = exam.available_numbers("mixed")
    real_numbers = exam.available_numbers("real")
    generated_numbers = exam.available_numbers("generated")

    check("банк не пуст", exam_bank.count() > 500, exam_bank.count())
    check("есть реальные номера", len(real_numbers) >= 15, real_numbers)
    check("есть номера генератора", len(generated_numbers) >= 15, generated_numbers)
    check("общий список не пуст", len(numbers) >= 20, numbers)
    check("номера отсортированы", numbers == sorted(numbers), numbers)

    # Одно реальное задание по каждому доступному номеру.
    for n in real_numbers:
        tasks = exam.build_tasks("single", n, 1, "real", rng)
        check(f"single real №{n}: одна задача", len(tasks) == 1, len(tasks))
        t = tasks[0]
        check(f"single real №{n}: источник", t.get("source") == "real", t.get("source"))
        check(f"single real №{n}: ответ", bool(str(t.get("answer", "")).strip()), t.get("answer"))
        check(f"single real №{n}: условие", bool(t.get("prompt")), t.get("prompt"))

    # Серия одного номера.
    for n in (5, 13, 25):
        count = min(10, exam_bank.count(n))
        tasks = exam.build_tasks("drill", n, 10, "real", rng)
        check(f"drill real №{n}: {count} задач", len(tasks) == count, len(tasks))
        check(f"drill real №{n}: один номер", all(t["ege"] == n for t in tasks),
              [t["ege"] for t in tasks])
        check(f"drill real №{n}: ответы на месте", all(t.get("answer") for t in tasks))

    # Вариант из разных номеров.
    tasks = exam.build_tasks("variant", None, 10, "real", rng)
    check("variant real: 10 задач", len(tasks) == 10, len(tasks))
    eges = [t["ege"] for t in tasks]
    check("variant real: номера не повторяются", len(set(eges)) == len(eges), eges)

    tasks = exam.build_tasks("variant", None, 10, "mixed", rng)
    check("variant mixed: 10 задач", len(tasks) == 10, len(tasks))
    check("variant mixed: все решаемы", all(t.get("answer") for t in tasks))

    # Генератор.
    for n in generated_numbers[:6]:
        tasks = exam.build_tasks("single", n, 1, "generated", rng)
        check(f"single generated №{n}", len(tasks) == 1 and tasks[0]["source"] == "generated",
              (len(tasks), tasks[0].get("source") if tasks else None))

    # Недоступный номер и пустой источник.
    try:
        exam.build_tasks("single", 99, 1, "real", rng)
        check("неизвестный номер отклонён", False)
    except ValueError:
        check("неизвестный номер отклонён", True)

    # Сравнение многострочных ответов.
    check("многострочный ответ: реальный перевод строки",
          exam.answers_match("1\n2", "1 2"))
    check("многострочный ответ: литерал \\n",
          exam.answers_match("1\\n2", "1\n2"))
    check("разные ответы не совпадают", not exam.answers_match("1 2", "1 3"))

    print()
    if FAILS:
        print(f"Провалено: {len(FAILS)} — {FAILS}")
        return 1
    print("Все режимы тренажёра работают, ответы на месте.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

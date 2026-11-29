"""Проверка конструктора ЕГЭ: каждый тип генерирует решаемые задачи.

Для каждой задачи повторно вызывается независимый решатель — ответ должен
совпасть с эталоном. Дополнительно проверяем невырожденность условия и то,
что за 40 попыток генератор не падает.
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))

import exam  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SAMPLES = int(os.environ.get("EXAM_SAMPLES", "25"))


def main():
    rng = random.Random(20261126)
    fails = []
    total = 0
    for t in exam.TYPES:
        try:
            for i in range(SAMPLES):
                task = exam.generate_verified(t["id"], rng)
                total += 1
                solved = t["solve"](task["params"])
                if not exam.answers_match(task["answer"], solved):
                    fails.append(f"{t['id']}: решатель {solved} != эталон {task['answer']}")
                if not task["prompt"].strip():
                    fails.append(f"{t['id']}: пустое условие")
                if not str(task["answer"]).strip():
                    fails.append(f"{t['id']}: пустой ответ")
                if not task.get("checks"):
                    fails.append(f"{t['id']}: нет отчёта о проверке")
            print(f"  ✓ {t['id']:16} №{t['ege']:<2} {t['title']} — {SAMPLES} задач")
        except Exception as e:  # noqa: BLE001
            fails.append(f"{t['id']}: {type(e).__name__}: {e}")
            print(f"  ✗ {t['id']:16} {type(e).__name__}: {e}")

    print(f"\nВсего сгенерировано и проверено задач: {total}")
    if fails:
        print(f"Ошибок: {len(fails)}")
        for f in fails[:30]:
            print("  ✗", f)
        return 1
    print("Все задачи решаемы, ответы независимо подтверждены.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

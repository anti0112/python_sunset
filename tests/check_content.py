"""Проверка контента: все эталонные решения практик проходят автотесты,
все квизы принимают свой правильный ответ и отклоняют заведомо неверный."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

import db      # noqa: E402
import game    # noqa: E402
import runner  # noqa: E402
import scene   # noqa: E402


def correct_answer_for(block):
    t, d = block["type"], block["data"]
    if t in ("quiz_choice", "quiz_equivalent", "quiz_compare", "quiz_whatif", "quiz_fix"):
        return d["correctIdx"]
    if t == "quiz_extra":
        return d["extraIdx"]
    if t == "quiz_multi":
        return d["correctIdxs"]
    if t in ("quiz_fill", "quiz_input"):
        return d["answer"]
    if t == "quiz_match":
        return d["correctPairs"]
    if t == "quiz_parsons":
        return d["correctOrder"]
    if t == "quiz_assemble":
        return d["correctLines"]
    if t == "quiz_trace":
        return [row[1:] for row in d["rows"]]
    if t == "quiz_hotspot":
        return [i for i, p in enumerate(d["parts"]) if p["target"]]
    if t == "quiz_output":
        return d["correctOrder"]
    if t == "quiz_expr":
        return d["solutionOrder"]
    if t == "quiz_bugline":
        return d["answerLine"]
    if t == "quiz_blitz":
        return [bool(item.get("answer")) for item in d.get("items", [])]
    return None


def wrong_answer_for(block):
    t, d = block["type"], block["data"]
    good = correct_answer_for(block)
    if t == "quiz_bugline":
        return 0
    if t == "quiz_expr":
        return []
    if t == "quiz_blitz":
        return [not bool(item.get("answer")) for item in d.get("items", [])]
    if isinstance(good, int):
        return (good + 1) % max(2, len(d.get("options") or d.get("items") or [0, 1]))
    if isinstance(good, str):
        return good + "___нет"
    if isinstance(good, list):
        if good and isinstance(good[0], list):
            return [[str(x) + "9" for x in row] for row in good]
        return list(reversed(good)) + [99] if len(good) > 1 else [99]
    return None


def main():
    db.init()
    fails, quizzes, monsters, scenes = [], 0, 0, 0
    for l in db.q("SELECT * FROM lessons ORDER BY id"):
        blocks = game.lesson_blocks(l)
        for b in blocks:
            if game.is_quiz(b["type"]):
                quizzes += 1
                ok, _ = game.check_answer(b, correct_answer_for(b))
                if not ok:
                    fails.append(f"урок {l['id']} «{l['title']}» блок {b['id']} ({b['type']}): правильный ответ отклонён")
                bad, _ = game.check_answer(b, wrong_answer_for(b))
                if bad:
                    fails.append(f"урок {l['id']} блок {b['id']} ({b['type']}): неверный ответ принят")
            elif b["type"] == "monster":
                monsters += 1
                d = b["data"]
                sol = d.get("solution") or ""
                if not sol:
                    fails.append(f"урок {l['id']} блок {b['id']}: у практики «{d['name']}» нет эталонного решения")
                    continue
                res = runner.run_safe(sol, stdin=d.get("stdin", ""), tests=d.get("tests"),
                                      expected_output=d.get("expectedOutput"),
                                      required_pattern=d.get("requiredPattern"),
                                      forbidden_pattern=d.get("forbiddenPattern"))
                if not res.get("success"):
                    detail = res.get("error") or "; ".join(t["name"] + ": " + t["message"] for t in res.get("tests", []) if not t["ok"])
                    fails.append(f"урок {l['id']} «{l['title']}» практика «{d['name']}»: эталон не проходит → {detail}")
                # стартовый код не должен случайно проходить
                st = runner.run_safe(d.get("starterCode", ""), stdin=d.get("stdin", ""), tests=d.get("tests"),
                                     expected_output=d.get("expectedOutput"),
                                     required_pattern=d.get("requiredPattern"),
                                     forbidden_pattern=d.get("forbiddenPattern"))
                if st.get("success"):
                    fails.append(f"урок {l['id']} практика «{d['name']}»: стартовый код уже проходит проверку")
            elif b["type"] in ("canvas", "maze"):
                scenes += 1
                d = b["data"]
                label = "холст" if b["type"] == "canvas" else "лабиринт"
                sol = d.get("solution") or ""
                if not sol:
                    fails.append(f"урок {l['id']} блок {b['id']}: у сцены «{label}» нет эталонного решения")
                    continue
                check = scene.canvas_check if b["type"] == "canvas" else scene.maze_check
                res = check(d, sol)
                if not res.get("success"):
                    detail = res.get("error") or res.get("message") or ""
                    fails.append(f"урок {l['id']} «{l['title']}» {label}: эталон не проходит → {detail}")
                st = check(d, d.get("starterCode", ""))
                if st.get("success"):
                    fails.append(f"урок {l['id']} {label}: стартовый код уже проходит проверку")
    print(f"Проверено: {quizzes} квизов, {monsters} практик, {scenes} сцен")
    if fails:
        print("ПРОБЛЕМЫ:")
        for f in fails:
            print("  ✗", f)
        sys.exit(1)
    print("✓ Весь контент корректен")


if __name__ == "__main__":
    main()

"""Проекты и портфолио: автотесты, сдача, AI-ревью и ручная проверка."""
import json

import ai
import db
import runner
from projects_content import PROJECTS


def seed():
    for i, p in enumerate(PROJECTS):
        reward = p.get("reward") or {}
        db.ex("""INSERT INTO projects(slug,title,icon,level,description,skills,stages,rubric,
                 starter_code,tests,reward_xp,reward_gold,order_idx,published)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)
                 ON CONFLICT(slug) DO UPDATE SET title=?,icon=?,level=?,description=?,skills=?,
                 stages=?,rubric=?,starter_code=?,tests=?,reward_xp=?,reward_gold=?,order_idx=?""",
              (p["slug"], p["title"], p["icon"], p["level"], p["description"],
               json.dumps(p.get("skills") or [], ensure_ascii=False),
               json.dumps(p.get("stages") or [], ensure_ascii=False),
               json.dumps(p.get("rubric") or [], ensure_ascii=False),
               p.get("starter") or "", json.dumps(p.get("tests") or [], ensure_ascii=False),
               int(reward.get("xp") or 150), int(reward.get("gold") or 60), i,
               p["title"], p["icon"], p["level"], p["description"],
               json.dumps(p.get("skills") or [], ensure_ascii=False),
               json.dumps(p.get("stages") or [], ensure_ascii=False),
               json.dumps(p.get("rubric") or [], ensure_ascii=False),
               p.get("starter") or "", json.dumps(p.get("tests") or [], ensure_ascii=False),
               int(reward.get("xp") or 150), int(reward.get("gold") or 60), i))


def _row_payload(r, user_id=None):
    tests = db.jload(r["tests"], [])
    sub = None
    if user_id:
        s = db.one("""SELECT * FROM project_submissions WHERE user_id=? AND project_id=?
                      ORDER BY id DESC LIMIT 1""", (user_id, r["id"]))
        if s:
            sub = {"id": s["id"], "status": s["status"], "score": s["score"],
                   "feedback": s["feedback"], "repoUrl": s["repo_url"],
                   "checks": db.jload(s["checks"], []),
                   "createdAt": s["created_at"], "updatedAt": s["updated_at"]}
    return {
        "id": r["id"], "slug": r["slug"], "title": r["title"], "icon": r["icon"],
        "level": r["level"], "description": r["description"],
        "skills": db.jload(r["skills"], []), "stages": db.jload(r["stages"], []),
        "rubric": db.jload(r["rubric"], []), "starter": r["starter_code"],
        "testsCount": len(tests), "reward": {"xp": r["reward_xp"], "gold": r["reward_gold"]},
        "submission": sub, "accepted": bool(sub and sub["status"] == "accepted"),
    }


def list_projects(user_id=None):
    return [_row_payload(r, user_id) for r in db.q("SELECT * FROM projects WHERE published=1 ORDER BY order_idx, id")]


def get_project(slug, user_id=None):
    r = db.one("SELECT * FROM projects WHERE slug=? AND published=1", (slug,))
    return _row_payload(r, user_id) if r else None


def _public_checks(res):
    return [{"name": t.get("name"), "ok": bool(t.get("ok")), "message": t.get("message") or ""}
            for t in (res.get("tests") or [])]


def submit(user_id, slug, code, repo_url=""):
    p = db.one("SELECT * FROM projects WHERE slug=? AND published=1", (slug,))
    if not p:
        return None, "Проект не найден"
    code = str(code or "")
    if len(code.strip()) < 20:
        return None, "Код слишком короткий — добавь решение"
    if len(code) > 30000:
        return None, "Код слишком длинный (максимум 30 000 символов)"
    tests = db.jload(p["tests"], [])
    res = runner.run_safe(code, tests=tests)
    checks = _public_checks(res)
    passed = bool(res.get("success"))
    status = "accepted" if passed else "failed"
    score = 100 if passed else 0
    feedback = ""
    if not passed:
        bad = [c for c in checks if not c["ok"]]
        if res.get("error"):
            feedback = f"<b>Ошибка запуска:</b> {res['error']}"
        elif bad:
            feedback = "<b>Что не прошло:</b><br>" + "<br>".join(
                f"• {c['name']}: {c['message']}" for c in bad[:6])
        else:
            feedback = "<b>Тесты не пройдены.</b> Проверь условие и крайние случаи."
    # AI-ревью (или детерминированный фидбек, если ключа нет)
    try:
        review = ai.review_project(user_id, p, code, {"success": passed, "tests": checks})
        if review.get("text"):
            feedback = (feedback + "<hr>" if feedback else "") + review["text"]
    except Exception:
        pass

    cur = db.ex("""INSERT INTO project_submissions(user_id, project_id, code, repo_url, status,
                   score, feedback, checks, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (user_id, p["id"], code[:30000], str(repo_url or "")[:400], status, score,
                 feedback, json.dumps(checks, ensure_ascii=False), db.now(), db.now()))
    rewards, unlocked = {"xp": 0, "gold": 0}, []
    if passed:
        first = db.one("""SELECT COUNT(*) c FROM project_submissions
                          WHERE user_id=? AND project_id=? AND status='accepted' AND id<>?""",
                       (user_id, p["id"], cur.lastrowid))["c"] == 0
        if first:
            rewards = db.grant(user_id, xp=p["reward_xp"], gold=p["reward_gold"], tasks=1)
            db.bump(user_id, "projects", 1)
            unlocked = db.check_achievements(user_id)
    return {
        "ok": True, "status": status, "passed": passed, "score": score,
        "feedback": feedback, "checks": checks, "rewards": rewards, "unlocked": unlocked,
        "submission": {"id": cur.lastrowid, "status": status, "score": score},
    }, None


def my_submissions(user_id):
    rows = db.q("""SELECT s.*, p.title, p.icon, p.slug FROM project_submissions s
                   JOIN projects p ON p.id=s.project_id WHERE s.user_id=?
                   ORDER BY s.id DESC LIMIT 50""", (user_id,))
    return [{"id": r["id"], "projectId": r["project_id"], "slug": r["slug"],
             "title": r["title"], "icon": r["icon"], "status": r["status"], "score": r["score"],
             "feedback": r["feedback"], "repoUrl": r["repo_url"],
             "checks": db.jload(r["checks"], []), "createdAt": r["created_at"]} for r in rows]


def portfolio(user_id):
    rows = db.q("""SELECT DISTINCT p.* FROM projects p
                   JOIN project_submissions s ON s.project_id=p.id
                   WHERE s.user_id=? AND s.status='accepted'
                   ORDER BY p.order_idx""", (user_id,))
    return [{"slug": r["slug"], "title": r["title"], "icon": r["icon"],
             "description": r["description"], "skills": db.jload(r["skills"], [])} for r in rows]


def admin_submissions(status=None):
    sql = """SELECT s.*, p.title, p.icon, p.slug, u.nick, u.avatar
             FROM project_submissions s JOIN projects p ON p.id=s.project_id
             JOIN users u ON u.id=s.user_id"""
    args = ()
    if status:
        sql += " WHERE s.status=?"
        args = (status,)
    sql += " ORDER BY s.id DESC LIMIT 100"
    return [{"id": r["id"], "title": r["title"], "icon": r["icon"], "slug": r["slug"],
             "nick": r["nick"], "avatar": r["avatar"], "status": r["status"],
             "score": r["score"], "repoUrl": r["repo_url"], "code": r["code"],
             "feedback": r["feedback"], "checks": db.jload(r["checks"], []),
             "createdAt": r["created_at"]} for r in db.q(sql, args)]


def review_submission(sub_id, status, score=None, feedback=""):
    s = db.one("SELECT * FROM project_submissions WHERE id=?", (sub_id,))
    if not s:
        return None, "Работа не найдена"
    if status not in ("accepted", "review", "failed"):
        return None, "Неизвестный статус"
    score = int(score if score is not None else (100 if status == "accepted" else 0))
    db.ex("""UPDATE project_submissions SET status=?, score=?, feedback=?, updated_at=?
             WHERE id=?""", (status, max(0, min(100, score)), feedback, db.now(), sub_id))
    return {"ok": True}, None

"""Наполнение базы: каталог, курсы, уроки, админ, рейд-босс."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

import db          # noqa: E402
import auth        # noqa: E402
import orgs        # noqa: E402
from catalog import PRODUCTS, ACHIEVEMENTS, QUESTS   # noqa: E402
from visuals import visual_for                       # noqa: E402


def slugify(text, n):
    import re
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return s or f"item-{n}"


def seed_catalog():
    for i, p in enumerate(PRODUCTS):
        pid, name, icon, cat, rarity, price, effect, desc = p
        db.ex("""INSERT INTO products(id,name,icon,category,rarity,price,effect,description,order_idx)
                 VALUES(?,?,?,?,?,?,?,?,?)
                 ON CONFLICT(id) DO UPDATE SET name=?,icon=?,category=?,rarity=?,price=?,effect=?,description=?,order_idx=?""",
              (pid, name, icon, cat, rarity, price, json.dumps(effect), desc, i,
               name, icon, cat, rarity, price, json.dumps(effect), desc, i))
    valid = {p[0] for p in PRODUCTS}
    for row in db.q("SELECT id FROM products"):
        if row["id"] not in valid:
            db.ex("DELETE FROM inventory WHERE product_id=?", (row["id"],))
            db.ex("DELETE FROM products WHERE id=?", (row["id"],))
    for a in ACHIEVEMENTS:
        db.ex("""INSERT INTO achievements(code,name,icon,description,metric,target,reward_xp) VALUES(?,?,?,?,?,?,?)
                 ON CONFLICT(code) DO UPDATE SET name=?,icon=?,description=?,metric=?,target=?,reward_xp=?""",
              (*a, *a[1:]))
    for qq in QUESTS:
        db.ex("""INSERT INTO quests(code,title,icon,description,metric,target,reward_xp,reward_gold,reward_item,difficulty)
                 VALUES(?,?,?,?,?,?,?,?,?,?)
                 ON CONFLICT(code) DO UPDATE SET title=?,icon=?,description=?,metric=?,target=?,reward_xp=?,reward_gold=?,reward_item=?,difficulty=?""",
              (*qq, *qq[1:]))
    if not db.one("SELECT id FROM raid WHERE id=1"):
        db.ex("INSERT INTO raid(id,name,icon,hp_max,hp,generation,updated_at) VALUES(1,?,?,?,?,1,?)",
              (db.boss_name(1), "🐲", 10000, 10000, db.now()))


def seed_admin():
    if not db.one("SELECT id FROM users WHERE nick='admin'"):
        auth.create_user("admin", "admin123", avatar="👑", hero_class="Администратор", is_admin=1)
        u = db.one("SELECT id FROM users WHERE nick='admin'")
        db.ex("UPDATE users SET xp=2500, gold=5000, gems=20 WHERE id=?", (u["id"],))
    if not db.one("SELECT id FROM users WHERE nick='demo'"):
        auth.create_user("demo", "demo123", avatar="🐍", hero_class="Ученик")
        u = db.one("SELECT id FROM users WHERE nick='demo'")
        db.ex("UPDATE users SET xp=1200, gold=1240, gems=8 WHERE id=?", (u["id"],))


def load_courses():
    import course_basics, course_data, course_errors, course_oop, course_stdlib, course_algo, course_projects
    import course_git, course_sql, course_web
    return [course_basics.COURSE, course_data.COURSE, course_errors.COURSE, course_oop.COURSE,
            course_stdlib.COURSE, course_algo.COURSE, course_projects.COURSE,
            course_git.COURSE, course_sql.COURSE, course_web.COURSE]


def seed_courses(force=False):
    if force:
        db.ex("DELETE FROM lessons")
        db.ex("DELETE FROM courses")
    total = 0
    order = db.one("SELECT COALESCE(MAX(order_idx),-1)+1 n FROM courses")["n"]
    for ci, c in enumerate(load_courses()):
        if not force and db.one("SELECT id FROM courses WHERE title=?", (c["title"],)):
            continue
        cur = db.ex("""INSERT INTO courses(slug,title,icon,description,difficulty,required_level,order_idx,published,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,1,?,?)""",
                    (slugify(c["title"], ci), c["title"], c["icon"], c["description"], c["difficulty"],
                     c["requiredLevel"], order, db.now(), db.now()))
        order += 1
        cid = cur.lastrowid
        for li, ls in enumerate(c["lessons"]):
            raw = list(ls["blocks"])
            vis = visual_for(c["title"], ls["title"])
            if vis:
                at = next((i for i, b in enumerate(raw) if b["type"] == "text"), len(raw) - 1)
                raw.insert(at + 1, {"type": "text", "data": {
                    "content": vis, "visual": True, "title": "Визуальная шпаргалка"}})
            blocks = []
            for bi, b in enumerate(raw):
                blocks.append({"id": f"b{bi + 1}", "type": b["type"], "data": b["data"]})
            db.ex("""INSERT INTO lessons(course_id,slug,title,icon,description,difficulty,order_idx,blocks,published,created_at,updated_at)
                     VALUES(?,?,?,?,?,?,?,?,1,?,?)""",
                  (cid, f"{cid}-{li + 1}", ls["title"], ls["icon"], ls["description"], ls["difficulty"],
                   li, json.dumps(blocks, ensure_ascii=False), db.now(), db.now()))
            total += 1
    return total


def seed_tracks():
    import tracks
    tracks.seed()


def seed_projects():
    import projects
    projects.seed()


def run(force_content=False):
    db.init()
    db.ex("UPDATE users SET streak=1 WHERE streak=0 AND last_active IS NOT NULL")
    seed_catalog()
    seed_admin()
    n = seed_courses(force=force_content)
    seed_tracks()
    seed_projects()
    orgs.backfill()
    return n


if __name__ == "__main__":
    added = run(force_content="--reseed-content" in sys.argv)
    print(f"[seed] готово: уроков добавлено {added}, "
          f"курсов {db.one('SELECT COUNT(*) c FROM courses')['c']}, "
          f"пользователей {db.one('SELECT COUNT(*) c FROM users')['c']}")

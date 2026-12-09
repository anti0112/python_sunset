"""SQLite слой Python Quest: схема, подключение, игровая логика героя."""
import json
import os
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta

import progression

DB_PATH = os.environ.get("PQ_DB", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db"))
_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nick TEXT UNIQUE NOT NULL,
  pass_hash TEXT NOT NULL,
  salt TEXT NOT NULL,
  avatar TEXT DEFAULT '🧙',
  hero_class TEXT DEFAULT 'Питонист',
  is_admin INTEGER DEFAULT 0,
  is_guest INTEGER DEFAULT 0,
  xp INTEGER DEFAULT 0,
  gold INTEGER DEFAULT 300,
  gems INTEGER DEFAULT 5,
  hp INTEGER DEFAULT 100,
  mp INTEGER DEFAULT 60,
  streak INTEGER DEFAULT 0,
  last_active TEXT,
  created_at TEXT,
  counters TEXT DEFAULT '{}',
  boosters TEXT DEFAULT '{}',
  equipped TEXT DEFAULT '{}',
  pet_xp TEXT DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS sessions(
  token TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL,
  created_at TEXT,
  expires_at REAL
);
CREATE TABLE IF NOT EXISTS courses(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE,
  title TEXT NOT NULL,
  icon TEXT DEFAULT '📚',
  description TEXT DEFAULT '',
  difficulty TEXT DEFAULT 'EASY',
  required_level INTEGER DEFAULT 1,
  order_idx INTEGER DEFAULT 0,
  published INTEGER DEFAULT 1,
  org_id INTEGER,
  owner_id INTEGER,
  visibility TEXT DEFAULT 'public',
  source_course_id INTEGER,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS lessons(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  course_id INTEGER,
  slug TEXT,
  title TEXT NOT NULL,
  icon TEXT DEFAULT '📖',
  description TEXT DEFAULT '',
  difficulty TEXT DEFAULT 'EASY',
  order_idx INTEGER DEFAULT 0,
  blocks TEXT DEFAULT '[]',
  published INTEGER DEFAULT 1,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS progress(
  user_id INTEGER NOT NULL,
  lesson_id INTEGER NOT NULL,
  solved TEXT DEFAULT '[]',
  defeated TEXT DEFAULT '[]',
  drafts TEXT DEFAULT '{}',
  completed INTEGER DEFAULT 0,
  hints TEXT DEFAULT '[]',
  seconds INTEGER DEFAULT 0,
  updated_at TEXT,
  PRIMARY KEY(user_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER, lesson_id INTEGER, block_id TEXT,
  kind TEXT, correct INTEGER, created_at TEXT
);
CREATE TABLE IF NOT EXISTS activity(
  user_id INTEGER NOT NULL,
  day TEXT NOT NULL,
  xp INTEGER DEFAULT 0,
  tasks INTEGER DEFAULT 0,
  minutes INTEGER DEFAULT 0,
  lessons INTEGER DEFAULT 0,
  PRIMARY KEY(user_id, day)
);
CREATE TABLE IF NOT EXISTS products(
  id TEXT PRIMARY KEY,
  name TEXT, icon TEXT, category TEXT, rarity TEXT,
  price INTEGER, effect TEXT, description TEXT, order_idx INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS inventory(
  user_id INTEGER NOT NULL,
  product_id TEXT NOT NULL,
  qty INTEGER DEFAULT 1,
  acquired_at TEXT,
  PRIMARY KEY(user_id, product_id)
);
CREATE TABLE IF NOT EXISTS achievements(
  code TEXT PRIMARY KEY,
  name TEXT, icon TEXT, description TEXT, metric TEXT, target INTEGER, reward_xp INTEGER DEFAULT 50
);
CREATE TABLE IF NOT EXISTS user_achievements(
  user_id INTEGER, code TEXT, unlocked_at TEXT,
  PRIMARY KEY(user_id, code)
);
CREATE TABLE IF NOT EXISTS quests(
  code TEXT PRIMARY KEY,
  title TEXT, icon TEXT, description TEXT, metric TEXT, target INTEGER,
  reward_xp INTEGER, reward_gold INTEGER, reward_item TEXT, difficulty TEXT
);
CREATE TABLE IF NOT EXISTS user_quests(
  user_id INTEGER, code TEXT, progress INTEGER DEFAULT 0, claimed INTEGER DEFAULT 0,
  PRIMARY KEY(user_id, code)
);
CREATE TABLE IF NOT EXISTS dailies(
  user_id INTEGER, day TEXT, data TEXT,
  PRIMARY KEY(user_id, day)
);
CREATE TABLE IF NOT EXISTS raid(
  id INTEGER PRIMARY KEY CHECK(id=1),
  name TEXT, icon TEXT, hp_max INTEGER, hp INTEGER, generation INTEGER DEFAULT 1, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS raid_hits(
  user_id INTEGER, damage INTEGER DEFAULT 0, kills INTEGER DEFAULT 0,
  PRIMARY KEY(user_id)
);
CREATE TABLE IF NOT EXISTS snippets(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER, title TEXT, code TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS exam_attempts(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  ege INTEGER, task_key TEXT, source TEXT, session_id TEXT,
  answer TEXT, correct INTEGER, seconds INTEGER DEFAULT 0,
  hint_used INTEGER DEFAULT 0, created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_exam_attempts_user ON exam_attempts(user_id, created_at);
CREATE TABLE IF NOT EXISTS review_items(
  user_id INTEGER NOT NULL,
  item_key TEXT NOT NULL,
  ege INTEGER, topic TEXT, source TEXT, task_json TEXT NOT NULL,
  interval_days INTEGER DEFAULT 1, ease REAL DEFAULT 2.5,
  reps INTEGER DEFAULT 0, lapses INTEGER DEFAULT 0,
  due_at TEXT, last_result INTEGER, created_at TEXT, updated_at TEXT,
  PRIMARY KEY(user_id, item_key)
);
CREATE INDEX IF NOT EXISTS idx_review_due ON review_items(user_id, due_at);
CREATE TABLE IF NOT EXISTS user_skills(
  user_id INTEGER NOT NULL,
  skill TEXT NOT NULL,
  attempts INTEGER DEFAULT 0,
  correct INTEGER DEFAULT 0,
  seconds INTEGER DEFAULT 0,
  updated_at TEXT,
  PRIMARY KEY(user_id, skill)
);
CREATE TABLE IF NOT EXISTS ai_requests(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER, kind TEXT, model TEXT, ok INTEGER DEFAULT 1,
  cache_key TEXT, prompt_tokens INTEGER DEFAULT 0, reply_tokens INTEGER DEFAULT 0,
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS ai_cache(
  cache_key TEXT PRIMARY KEY,
  response TEXT NOT NULL,
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS tracks(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,
  title TEXT, icon TEXT, goal TEXT, description TEXT,
  level TEXT, hours INTEGER DEFAULT 0, order_idx INTEGER DEFAULT 0, published INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS track_items(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  track_id INTEGER NOT NULL,
  kind TEXT NOT NULL,
  ref TEXT,
  title TEXT, note TEXT, order_idx INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS track_enrollments(
  user_id INTEGER NOT NULL,
  track_id INTEGER NOT NULL,
  deadline TEXT, created_at TEXT,
  PRIMARY KEY(user_id, track_id)
);
CREATE TABLE IF NOT EXISTS projects(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,
  title TEXT, icon TEXT, level TEXT, description TEXT,
  skills TEXT DEFAULT '[]', stages TEXT DEFAULT '[]', rubric TEXT DEFAULT '[]',
  starter_code TEXT DEFAULT '', tests TEXT DEFAULT '[]', reward_xp INTEGER DEFAULT 120,
  reward_gold INTEGER DEFAULT 40, order_idx INTEGER DEFAULT 0, published INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS project_submissions(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  project_id INTEGER NOT NULL,
  code TEXT DEFAULT '', repo_url TEXT DEFAULT '',
  status TEXT DEFAULT 'pending',
  score INTEGER DEFAULT 0, feedback TEXT DEFAULT '',
  checks TEXT DEFAULT '[]',
  created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS comments(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  target_kind TEXT NOT NULL,
  target_id TEXT NOT NULL,
  parent_id INTEGER,
  body TEXT NOT NULL,
  hidden INTEGER DEFAULT 0,
  score INTEGER DEFAULT 0,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_comments_target ON comments(target_kind, target_id, created_at);
CREATE TABLE IF NOT EXISTS comment_votes(
  comment_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  value INTEGER DEFAULT 1,
  PRIMARY KEY(comment_id, user_id)
);
CREATE TABLE IF NOT EXISTS notifications(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  kind TEXT, title TEXT, body TEXT, link TEXT,
  read INTEGER DEFAULT 0, created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, read, created_at);
CREATE TABLE IF NOT EXISTS reports(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  target_kind TEXT, target_id TEXT,
  reason TEXT, status TEXT DEFAULT 'open', created_at TEXT
);
CREATE TABLE IF NOT EXISTS organizations(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  slug TEXT UNIQUE,
  owner_id INTEGER NOT NULL,
  plan TEXT DEFAULT 'pilot',
  is_personal INTEGER DEFAULT 1,
  status TEXT DEFAULT 'active',
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_organizations_owner ON organizations(owner_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_organizations_personal ON organizations(owner_id) WHERE is_personal=1;
CREATE TABLE IF NOT EXISTS org_members(
  org_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  role TEXT NOT NULL DEFAULT 'teacher',
  status TEXT DEFAULT 'active',
  created_at TEXT,
  PRIMARY KEY(org_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_org_members_user ON org_members(user_id);
CREATE TABLE IF NOT EXISTS classrooms(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  org_id INTEGER,
  owner_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  subject TEXT DEFAULT 'python',
  description TEXT DEFAULT '',
  code TEXT UNIQUE NOT NULL,
  archived INTEGER DEFAULT 0,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_classrooms_owner ON classrooms(owner_id);
CREATE TABLE IF NOT EXISTS classroom_members(
  classroom_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  joined_at TEXT,
  PRIMARY KEY(classroom_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_classroom_members_user ON classroom_members(user_id);
CREATE TABLE IF NOT EXISTS classroom_assignments(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  classroom_id INTEGER NOT NULL,
  kind TEXT NOT NULL,
  ref TEXT NOT NULL,
  title TEXT DEFAULT '',
  note TEXT DEFAULT '',
  target INTEGER DEFAULT 1,
  due_at TEXT,
  created_by INTEGER,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_classroom_assignments ON classroom_assignments(classroom_id, id);
"""


def conn():
    c = getattr(_local, "c", None)
    if c is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        c = sqlite3.connect(DB_PATH, timeout=15)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA foreign_keys=ON")
        _local.c = c
    return c


def init():
    conn().executescript(SCHEMA)
    conn().commit()
    cols = {r["name"] for r in q("PRAGMA table_info(users)")}
    if "pet_xp" not in cols:
        ex("ALTER TABLE users ADD COLUMN pet_xp TEXT DEFAULT '{}'")
    class_cols = {r["name"] for r in q("PRAGMA table_info(classrooms)")}
    if "org_id" not in class_cols:
        ex("ALTER TABLE classrooms ADD COLUMN org_id INTEGER")
    ex("CREATE INDEX IF NOT EXISTS idx_classrooms_org ON classrooms(org_id)")
    course_cols = {r["name"] for r in q("PRAGMA table_info(courses)")}
    if "org_id" not in course_cols:
        ex("ALTER TABLE courses ADD COLUMN org_id INTEGER")
    if "owner_id" not in course_cols:
        ex("ALTER TABLE courses ADD COLUMN owner_id INTEGER")
    if "visibility" not in course_cols:
        ex("ALTER TABLE courses ADD COLUMN visibility TEXT DEFAULT 'public'")
    if "source_course_id" not in course_cols:
        ex("ALTER TABLE courses ADD COLUMN source_course_id INTEGER")
    ex("CREATE INDEX IF NOT EXISTS idx_courses_org ON courses(org_id)")


def q(sql, args=()):
    return conn().execute(sql, args).fetchall()


def one(sql, args=()):
    return conn().execute(sql, args).fetchone()


def ex(sql, args=()):
    cur = conn().execute(sql, args)
    conn().commit()
    return cur


def now():
    return datetime.utcnow().isoformat(timespec="seconds")


def today():
    return date.today().isoformat()


def jload(s, default):
    try:
        v = json.loads(s) if s else default
        return default if v is None else v
    except Exception:
        return default


def row2dict(r):
    return {k: r[k] for k in r.keys()} if r is not None else None


# ---------------------------------------------------------------- уровни
def level_info(xp):
    """Уровень героя: каждый следующий требует чуть больше опыта."""
    level, need, acc = 1, 200, 0
    while xp >= acc + need and level < 99:
        acc += need
        level += 1
        need = 200 + (level - 1) * 120
    return {
        "level": level,
        "xp": xp,
        "intoLevel": xp - acc,
        "needForNext": need,
        "toNext": max(0, acc + need - xp),
        "pct": round((xp - acc) / need * 100, 1),
        "nextLevelXp": acc + need,
    }


COUNTER_KEYS = ("quizzes", "monsters", "lessons", "runs", "hints", "correct_streak", "best_streak", "bugs", "perfect_lessons")


def counters(user):
    c = jload(user["counters"], {})
    for k in COUNTER_KEYS:
        c.setdefault(k, 0)
    return c


def bump(user_id, key, amount=1):
    u = one("SELECT counters FROM users WHERE id=?", (user_id,))
    c = jload(u["counters"], {})
    c[key] = c.get(key, 0) + amount
    ex("UPDATE users SET counters=? WHERE id=?", (json.dumps(c), user_id))
    return c[key]


def public_user(u, extra=True):
    """Профиль героя для фронтенда."""
    li = level_info(u["xp"])
    d = {
        "id": u["id"], "nick": u["nick"], "avatar": u["avatar"], "heroClass": u["hero_class"],
        "isAdmin": bool(u["is_admin"]), "isGuest": bool(u["is_guest"]),
        "xp": u["xp"], "gold": u["gold"], "gems": u["gems"], "hp": u["hp"], "mp": u["mp"],
        "hpMax": 100, "mpMax": 60, "streak": u["streak"], "lastActive": u["last_active"],
        "createdAt": u["created_at"], "counters": counters(u),
        "equipped": jload(u["equipped"], {}), "boosters": active_boosters(u),
        "petXp": jload(u["pet_xp"], {}),
        **li,
    }
    if extra:
        d["achievements"] = [r["code"] for r in q("SELECT code FROM user_achievements WHERE user_id=?", (u["id"],))]
        d["inventory"] = [row2dict(r) for r in q("SELECT product_id, qty FROM inventory WHERE user_id=?", (u["id"],))]
    return d


def active_boosters(u):
    b = jload(u["boosters"], {})
    t = time.time()
    return {k: v for k, v in b.items() if v > t}


def booster_mult(u, kind):
    return 2.0 if active_boosters(u).get(kind, 0) > time.time() else 1.0


# ---------------------------------------------------------------- опыт и активность
def touch_activity(user_id, xp=0, tasks=0, minutes=0, lessons=0):
    d = today()
    ex("""INSERT INTO activity(user_id, day, xp, tasks, minutes, lessons) VALUES(?,?,?,?,?,?)
          ON CONFLICT(user_id, day) DO UPDATE SET xp=xp+?, tasks=tasks+?, minutes=minutes+?, lessons=lessons+?""",
       (user_id, d, xp, tasks, minutes, lessons, xp, tasks, minutes, lessons))
    u = one("SELECT * FROM users WHERE id=?", (user_id,))
    last = u["last_active"]
    if last != d:
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        streak = u["streak"] + 1 if last == yesterday else 1
        # новый день — мана восстановлена
        ex("UPDATE users SET last_active=?, streak=?, mp=60 WHERE id=?", (d, streak, user_id))


def equipped_effects(user):
    """Экипировка героя и эффекты предметов одним словарём."""
    eq = jload(user["equipped"], {})
    ids = [pid for pid in set(eq.values()) if isinstance(pid, str)]
    products = {}
    if ids:
        marks = ",".join("?" * len(ids))
        for r in q(f"SELECT id,effect FROM products WHERE id IN ({marks})", tuple(ids)):
            products[r["id"]] = jload(r["effect"], {})
    return eq, products


def grant(user_id, xp=0, gold=0, gems=0, hp=0, mp=0, tasks=0):
    """Начисление наград с учётом бустеров, снаряжения и питомца."""
    u = one("SELECT * FROM users WHERE id=?", (user_id,))
    if not u:
        return {"xp": 0, "gold": 0, "gems": 0, "hp": 0, "mp": 0}
    eq, products = equipped_effects(u)
    pet_xp = jload(u["pet_xp"], {})
    gear = progression.compute(eq, products, pet_xp)
    pet_level_up = None

    pet_id = eq.get("pet")
    if tasks > 0 and pet_id in progression.PETS:
        before = int(pet_xp.get(pet_id, 0) or 0)
        after = before + tasks
        pet_xp[pet_id] = after
        info = progression.pet_info(pet_id, after)
        prev = progression.pet_info(pet_id, before)
        if info and prev and info["level"] > prev["level"]:
            pet_level_up = info
        if info and info["perk"] == "gemEvery":
            every = max(1, int(info["value"]))
            gems += after // every - before // every
        ex("UPDATE users SET pet_xp=? WHERE id=?", (json.dumps(pet_xp), user_id))

    if xp > 0:
        xp = int(round(xp * booster_mult(u, "xp") * (1 + gear["xpBonus"])))
    if gold > 0:
        gold = int(round(gold * booster_mult(u, "gold") * (1 + gear["goldBonus"])))
    ex("""UPDATE users SET xp=MAX(0,xp+?), gold=MAX(0,gold+?), gems=MAX(0,gems+?),
          hp=MIN(100,MAX(0,hp+?)), mp=MIN(60,MAX(0,mp+?)) WHERE id=?""",
       (xp, gold, gems, hp, mp, user_id))
    if xp or tasks:
        touch_activity(user_id, xp=max(0, xp), tasks=tasks)
    return {"xp": xp, "gold": gold, "gems": gems, "hp": hp, "mp": mp,
            "petLevelUp": pet_level_up}


def raid_damage(user_id, damage):
    r = one("SELECT * FROM raid WHERE id=1")
    if not r:
        return None
    hp = r["hp"] - damage
    gen = r["generation"]
    killed = False
    if hp <= 0:
        killed = True
        gen += 1
        hp_max = int(r["hp_max"] * 1.35)
        ex("UPDATE raid SET hp=?, hp_max=?, generation=?, name=?, updated_at=? WHERE id=1",
           (hp_max, hp_max, gen, boss_name(gen), now()))
        ex("UPDATE users SET gems=gems+3 WHERE id IN (SELECT user_id FROM raid_hits WHERE damage>0)")
        ex("DELETE FROM raid_hits")
    else:
        ex("UPDATE raid SET hp=?, updated_at=? WHERE id=1", (hp, now()))
    ex("""INSERT INTO raid_hits(user_id, damage, kills) VALUES(?,?,?)
          ON CONFLICT(user_id) DO UPDATE SET damage=damage+?, kills=kills+?""",
       (user_id, damage, 1 if killed else 0, damage, 1 if killed else 0))
    return {"killed": killed, "generation": gen}


def boss_name(gen):
    names = ["ДРАКОНИД БАГОВ", "ЛИЧ РЕКУРСИИ", "ГОЛЕМ УТЕЧЕК ПАМЯТИ", "ГИДРА ДЕДЛОКОВ",
             "КРАКЕН СИНТАКСИСА", "ФЕНИКС ЛЕГАСИ-КОДА", "ТИТАН ОТСТУПОВ"]
    return names[(gen - 1) % len(names)]


# ---------------------------------------------------------------- достижения
def check_achievements(user_id):
    """Проверяет все достижения, возвращает список новых."""
    u = one("SELECT * FROM users WHERE id=?", (user_id,))
    c = counters(u)
    have = {r["code"] for r in q("SELECT code FROM user_achievements WHERE user_id=?", (user_id,))}
    hits = q("SELECT damage FROM raid_hits WHERE user_id=?", (user_id,))
    metrics = {
        "quizzes": c["quizzes"], "monsters": c["monsters"], "lessons": c["lessons"],
        "runs": c["runs"], "streak": u["streak"], "level": level_info(u["xp"])["level"],
        "gold": u["gold"], "xp": u["xp"], "raid": hits[0]["damage"] if hits else 0,
        "perfect": c["perfect_lessons"],
    }
    unlocked = []
    for a in q("SELECT * FROM achievements"):
        if a["code"] in have:
            continue
        if metrics.get(a["metric"], 0) >= a["target"]:
            ex("INSERT OR IGNORE INTO user_achievements(user_id, code, unlocked_at) VALUES(?,?,?)",
               (user_id, a["code"], now()))
            grant(user_id, xp=a["reward_xp"])
            unlocked.append({"code": a["code"], "name": a["name"], "icon": a["icon"], "xp": a["reward_xp"]})
    return unlocked


# ---------------------------------------------------------------- квесты
DAILY_POOL = [
    {"code": "d_quiz", "title": "Реши {t} заданий", "metric": "quizzes", "target": 5, "xp": 60, "gold": 25},
    {"code": "d_monster", "title": "Выполни {t} практики", "metric": "monsters", "target": 2, "xp": 80, "gold": 40},
    {"code": "d_xp", "title": "Заработай {t} XP за день", "metric": "xp", "target": 150, "xp": 50, "gold": 20},
    {"code": "d_lesson", "title": "Пройди {t} урок до конца", "metric": "lessons", "target": 1, "xp": 100, "gold": 50},
    {"code": "d_run", "title": "Запусти код {t} раза в редакторе", "metric": "runs", "target": 3, "xp": 40, "gold": 15},
]


def daily_quests(user_id):
    """Задания дня: детерминированный набор из 5 задач, прогресс считается из activity+counters."""
    d = today()
    row = one("SELECT data FROM dailies WHERE user_id=? AND day=?", (user_id, d))
    if not row:
        base = {k: 0 for k in ("quizzes", "monsters", "runs", "lessons", "xp")}
        ex("INSERT INTO dailies(user_id, day, data) VALUES(?,?,?)", (user_id, d, json.dumps({"base": base})))
        base_row = one("SELECT counters FROM users WHERE id=?", (user_id,))
        c = counters(base_row)
        act = one("SELECT * FROM activity WHERE user_id=? AND day=?", (user_id, d))
        base = {"quizzes": c["quizzes"], "monsters": c["monsters"], "runs": c["runs"],
                "lessons": c["lessons"], "xp": act["xp"] if act else 0}
        ex("UPDATE dailies SET data=? WHERE user_id=? AND day=?", (json.dumps({"base": base}), user_id, d))
        row = one("SELECT data FROM dailies WHERE user_id=? AND day=?", (user_id, d))
    data = jload(row["data"], {"base": {}})
    base = data.get("base", {})
    claimed = data.get("claimed", [])
    u = one("SELECT * FROM users WHERE id=?", (user_id,))
    c = counters(u)
    act = one("SELECT * FROM activity WHERE user_id=? AND day=?", (user_id, d))
    cur = {"quizzes": c["quizzes"], "monsters": c["monsters"], "runs": c["runs"], "lessons": c["lessons"],
           "xp": act["xp"] if act else 0}
    out = []
    for t in DAILY_POOL:
        prog = max(0, min(t["target"], cur.get(t["metric"], 0) - base.get(t["metric"], 0)))
        out.append({
            "code": t["code"], "title": t["title"].format(t=t["target"]), "metric": t["metric"],
            "target": t["target"], "progress": prog, "done": prog >= t["target"],
            "claimed": t["code"] in claimed, "reward": {"xp": t["xp"], "gold": t["gold"]},
        })
    return out


DAILY_CHEST_REWARD = {"xp": 150, "gold": 100, "gems": 2}


def daily_chest(user_id):
    """Сундук дня открывается, когда собраны награды за все задания дня."""
    d = today()
    row = one("SELECT data FROM dailies WHERE user_id=? AND day=?", (user_id, d))
    data = jload(row["data"], {}) if row else {}
    quests = daily_quests(user_id)
    total = len(quests)
    claimed = sum(1 for q in quests if q["claimed"])
    return {
        "total": total,
        "claimed": claimed,
        "ready": total > 0 and claimed >= total,
        "claimedToday": bool(data.get("chest")),
        "reward": dict(DAILY_CHEST_REWARD),
    }


def claim_daily_chest(user_id):
    st = daily_chest(user_id)
    if st["claimedToday"]:
        return None, "Сундук дня уже открыт"
    if not st["ready"]:
        left = max(0, st["total"] - st["claimed"])
        return None, f"Сначала забери награды за задания дня: осталось {left}"
    d = today()
    row = one("SELECT data FROM dailies WHERE user_id=? AND day=?", (user_id, d))
    data = jload(row["data"], {})
    data["chest"] = True
    ex("UPDATE dailies SET data=? WHERE user_id=? AND day=?", (json.dumps(data), user_id, d))
    return grant(user_id, **DAILY_CHEST_REWARD), None


def claim_daily(user_id, code):
    t = next((x for x in DAILY_POOL if x["code"] == code), None)
    if not t:
        return None, "Нет такого задания"
    quests = daily_quests(user_id)
    item = next((x for x in quests if x["code"] == code), None)
    if not item or not item["done"]:
        return None, "Задание ещё не выполнено"
    if item["claimed"]:
        return None, "Награда уже получена"
    d = today()
    row = one("SELECT data FROM dailies WHERE user_id=? AND day=?", (user_id, d))
    data = jload(row["data"], {})
    data.setdefault("claimed", []).append(code)
    ex("UPDATE dailies SET data=? WHERE user_id=? AND day=?", (json.dumps(data), user_id, d))
    return grant(user_id, xp=t["xp"], gold=t["gold"]), None


def campaign_quests(user_id):
    u = one("SELECT * FROM users WHERE id=?", (user_id,))
    c = counters(u)
    act_total = one("SELECT COALESCE(SUM(xp),0) x FROM activity WHERE user_id=?", (user_id,))
    hits = one("SELECT damage FROM raid_hits WHERE user_id=?", (user_id,))
    metrics = {"quizzes": c["quizzes"], "monsters": c["monsters"], "lessons": c["lessons"], "runs": c["runs"],
               "streak": u["streak"], "level": level_info(u["xp"])["level"], "xp": act_total["x"],
               "raid": hits["damage"] if hits else 0, "bugs": c["bugs"]}
    out = []
    for qq in q("SELECT * FROM quests ORDER BY target"):
        st = one("SELECT * FROM user_quests WHERE user_id=? AND code=?", (user_id, qq["code"]))
        prog = min(qq["target"], metrics.get(qq["metric"], 0))
        if st is None:
            ex("INSERT INTO user_quests(user_id, code, progress) VALUES(?,?,?)", (user_id, qq["code"], prog))
            claimed = 0
        else:
            claimed = st["claimed"]
            ex("UPDATE user_quests SET progress=? WHERE user_id=? AND code=?", (prog, user_id, qq["code"]))
        out.append({"code": qq["code"], "title": qq["title"], "icon": qq["icon"], "description": qq["description"],
                    "metric": qq["metric"], "target": qq["target"], "progress": prog,
                    "done": prog >= qq["target"], "claimed": bool(claimed), "difficulty": qq["difficulty"],
                    "reward": {"xp": qq["reward_xp"], "gold": qq["reward_gold"], "item": qq["reward_item"]}})
    return out


def claim_quest(user_id, code):
    qq = one("SELECT * FROM quests WHERE code=?", (code,))
    if not qq:
        return None, "Квест не найден"
    item = next((x for x in campaign_quests(user_id) if x["code"] == code), None)
    if not item["done"]:
        return None, "Квест ещё не выполнен"
    if item["claimed"]:
        return None, "Награда уже получена"
    ex("UPDATE user_quests SET claimed=1 WHERE user_id=? AND code=?", (user_id, code))
    if qq["reward_item"]:
        ex("""INSERT INTO inventory(user_id, product_id, qty, acquired_at) VALUES(?,?,1,?)
              ON CONFLICT(user_id, product_id) DO UPDATE SET qty=qty+1""", (user_id, qq["reward_item"], now()))
    return grant(user_id, xp=qq["reward_xp"], gold=qq["reward_gold"]), None


def week_plan(user_id):
    """План недели считается из реальной активности за 7 дней."""
    days = [(date.today() - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    rows = {r["day"]: row2dict(r) for r in q(
        "SELECT * FROM activity WHERE user_id=? AND day>=?", (user_id, days[0]))}
    lessons = sum(rows.get(d, {}).get("lessons", 0) for d in days)
    tasks = sum(rows.get(d, {}).get("tasks", 0) for d in days)
    xp = sum(rows.get(d, {}).get("xp", 0) for d in days)
    active = sum(1 for d in days if rows.get(d, {}).get("xp", 0) > 0)
    plan = [
        {"title": "Пройти 3 урока", "progress": min(lessons, 3), "target": 3},
        {"title": "Решить 10 задач", "progress": min(tasks, 10), "target": 10},
        {"title": "Заработать 500 XP", "progress": min(xp, 500), "target": 500},
        {"title": "Учиться 5 дней", "progress": min(active, 5), "target": 5},
    ]
    for p in plan:
        p["done"] = p["progress"] >= p["target"]
    return plan


def streak_calendar(user_id):
    rows = {r["day"]: row2dict(r) for r in q(
        "SELECT * FROM activity WHERE user_id=? AND day>=?",
        (user_id, (date.today() - timedelta(days=27)).isoformat()))}
    names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    out = []
    for i in range(6, -1, -1):
        d = date.today() - timedelta(days=i)
        key = d.isoformat()
        out.append({"day": key, "label": names[d.weekday()], "xp": rows.get(key, {}).get("xp", 0),
                    "active": rows.get(key, {}).get("xp", 0) > 0, "today": i == 0})
    return out


def heatmap(user_id, weeks=12):
    start = (date.today() - timedelta(days=weeks * 7 - 1)).isoformat()
    rows = {r["day"]: row2dict(r) for r in q("SELECT * FROM activity WHERE user_id=? AND day>=?", (user_id, start))}
    out = []
    for i in range(weeks * 7 - 1, -1, -1):
        d = date.today() - timedelta(days=i)
        key = d.isoformat()
        r = rows.get(key, {})
        out.append({"day": key, "xp": r.get("xp", 0), "tasks": r.get("tasks", 0), "minutes": r.get("minutes", 0)})
    return out

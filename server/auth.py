"""Аккаунты героя: регистрация, вход, сессии. Только стандартная библиотека."""
import hashlib
import hmac
import os
import secrets
import time

import db

SESSION_TTL = 60 * 60 * 24 * 30  # 30 дней


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 120_000)
    return dk.hex(), salt


def create_user(nick, password, avatar="🧙", hero_class="Питонист", is_admin=0, is_guest=0):
    ph, salt = hash_password(password)
    cur = db.ex("""INSERT INTO users(nick, pass_hash, salt, avatar, hero_class, is_admin, is_guest, created_at, last_active)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (nick, ph, salt, avatar, hero_class, is_admin, is_guest, db.now(), None))
    uid = cur.lastrowid
    db.touch_activity(uid)
    return uid


def issue_token(user_id):
    token = secrets.token_urlsafe(32)
    db.ex("INSERT INTO sessions(token, user_id, created_at, expires_at) VALUES(?,?,?,?)",
          (token, user_id, db.now(), time.time() + SESSION_TTL))
    return token


def user_by_token(token):
    if not token:
        return None
    r = db.one("SELECT * FROM sessions WHERE token=?", (token,))
    if not r:
        return None
    if r["expires_at"] < time.time():
        db.ex("DELETE FROM sessions WHERE token=?", (token,))
        return None
    return db.one("SELECT * FROM users WHERE id=?", (r["user_id"],))


def drop_token(token):
    if token:
        db.ex("DELETE FROM sessions WHERE token=?", (token,))


def register(nick, password, avatar="🧙"):
    nick = (nick or "").strip()
    if len(nick) < 3 or len(nick) > 20:
        return None, "Ник должен быть от 3 до 20 символов"
    if not all(ch.isalnum() or ch in "_- " for ch in nick):
        return None, "В нике допустимы буквы, цифры, _ и -"
    if len(password or "") < 4:
        return None, "Пароль минимум 4 символа"
    if db.one("SELECT id FROM users WHERE nick=? COLLATE NOCASE", (nick,)):
<<<<<<< HEAD
        return None, "Такой герой уже существует"
=======
        return None, "Такое имя уже занято"
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    uid = create_user(nick, password, avatar=avatar)
    return {"token": issue_token(uid), "user": db.public_user(db.one("SELECT * FROM users WHERE id=?", (uid,)))}, None


def login(nick, password):
    u = db.one("SELECT * FROM users WHERE nick=? COLLATE NOCASE", ((nick or "").strip(),))
    if not u:
        return None, "Герой с таким ником не найден"
    ph, _ = hash_password(password or "", u["salt"])
    if not hmac.compare_digest(ph, u["pass_hash"]):
        return None, "Неверный пароль"
    db.touch_activity(u["id"])
    u = db.one("SELECT * FROM users WHERE id=?", (u["id"],))
    return {"token": issue_token(u["id"]), "user": db.public_user(u)}, None


def guest():
    nick = "Гость_" + secrets.token_hex(2).upper()
    while db.one("SELECT id FROM users WHERE nick=?", (nick,)):
        nick = "Гость_" + secrets.token_hex(2).upper()
    uid = create_user(nick, secrets.token_urlsafe(12), avatar="🐣", hero_class="Новичок", is_guest=1)
    return {"token": issue_token(uid), "user": db.public_user(db.one("SELECT * FROM users WHERE id=?", (uid,)))}

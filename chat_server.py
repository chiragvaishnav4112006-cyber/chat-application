"""Advanced chat server: accounts, rooms and message history (SQLite).

Run this first:   python chat_server.py
Then start one or more clients:   python chat_gui.py
"""

import hashlib
import json
import re
import secrets
import socket
import sqlite3
import threading
from datetime import datetime

HOST = "127.0.0.1"
PORT = 5556
DB_FILE = "chat.db"
HISTORY_LIMIT = 50
DEFAULT_ROOMS = ["General", "Python", "Random"]

EMOJI = {
    ":smile:": "😊", ":laugh:": "😂", ":heart:": "❤️", ":thumbsup:": "👍",
    ":fire:": "🔥", ":sad:": "😢", ":wave:": "👋", ":party:": "🎉",
}

lock = threading.Lock()
clients = {}                 # connection -> {"name": str, "room": str or None}
rooms = list(DEFAULT_ROOMS)


# ---------- Database ----------
def run(sql, args=(), fetch=False):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.execute(sql, args)
        rows = cursor.fetchall() if fetch else None
        conn.commit()
        return rows
    finally:
        conn.close()


def init_db():
    run("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY COLLATE NOCASE, "
        "salt BLOB NOT NULL, pw_hash BLOB NOT NULL)")
    run("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "room TEXT NOT NULL, sender TEXT NOT NULL, text TEXT NOT NULL, ts TEXT NOT NULL)")


def hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)


def register_user(user, password):
    """Returns an error message, or None on success."""
    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", user):
        return "Username must be 3-20 letters, numbers or underscores."
    if len(password) < 4:
        return "Password must be at least 4 characters."
    salt = secrets.token_bytes(16)
    try:
        run("INSERT INTO users VALUES (?, ?, ?)", (user, salt, hash_pw(password, salt)))
    except sqlite3.IntegrityError:
        return "That username is already taken."
    return None


def check_login(user, password):
    rows = run("SELECT username, salt, pw_hash FROM users WHERE username = ?", (user,), True)
    if not rows:
        return None
    name, salt, stored = rows[0]
    return name if secrets.compare_digest(stored, hash_pw(password, salt)) else None


# ---------- Sending helpers ----------
def send(conn, obj):
    try:
        conn.sendall((json.dumps(obj) + "\n").encode("utf-8"))
    except OSError:
        pass


def send_to(targets, obj):
    for c in targets:
        send(c, obj)


def in_room(room):
    with lock:
        return [c for c, i in clients.items() if i["room"] == room]


def push_users(room):
    with lock:
        names = sorted(i["name"] for i in clients.values() if i["room"] == room)
    send_to(in_room(room), {"type": "users", "room": room, "users": names})


def broadcast_rooms():
    with lock:
        targets, names = list(clients), list(rooms)
    send_to(targets, {"type": "rooms", "rooms": names})


# ---------- Chat actions ----------
def join_room(conn, room):
    room = re.sub(r"\s+", " ", room).strip()[:20]
    if not re.fullmatch(r"[A-Za-z0-9 _-]+", room):
        send(conn, {"type": "system", "text": "Room names can use letters, numbers, space, _ and -."})
        return
    new_room = False
    with lock:
        room = next((r for r in rooms if r.lower() == room.lower()), room)
        info = clients[conn]
        old, name = info["room"], info["name"]
        if old == room:
            return
        if room not in rooms:
            rooms.append(room)
            new_room = True
        info["room"] = room
    if old:
        send_to(in_room(old), {"type": "system", "text": f"{name} left the room."})
        push_users(old)
    try:
        rows = run("SELECT sender, text, ts FROM messages WHERE room = ? ORDER BY id DESC LIMIT ?",
                   (room, HISTORY_LIMIT), True)
    except sqlite3.Error as e:
        print("Database read error:", e)
        rows = []
    history = [{"sender": s, "text": t, "ts": ts} for s, t, ts in reversed(rows)]
    send(conn, {"type": "history", "room": room, "messages": history})
    send_to(in_room(room), {"type": "system", "text": f"{name} joined the room."})
    push_users(room)
    if new_room:
        broadcast_rooms()


def handle_message(conn, text):
    text = text.strip()[:500]
    if not text:
        return
    for code, symbol in EMOJI.items():
        text = text.replace(code, symbol)
    with lock:
        room, name = clients[conn]["room"], clients[conn]["name"]
    if not room:
        return
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        run("INSERT INTO messages (room, sender, text, ts) VALUES (?, ?, ?, ?)",
            (room, name, text, ts))
    except sqlite3.Error as e:
        print("Database write error:", e)
        send(conn, {"type": "system", "text": "Warning: your message could not be saved to history."})
    send_to(in_room(room), {"type": "msg", "room": room, "sender": name, "text": text, "ts": ts})
    with lock:
        others = [c for c, i in clients.items() if i["room"] != room]
    send_to(others, {"type": "notify", "room": room, "sender": name})


def authenticate(conn, kind, m):
    user = str(m.get("username", "")).strip()
    password = str(m.get("password", ""))
    if kind == "register":
        error = register_user(user, password)
        if error:
            send(conn, {"type": "auth", "ok": False, "error": error})
            return None
    elif kind != "login":
        return None
    name = check_login(user, password)
    if not name:
        send(conn, {"type": "auth", "ok": False, "error": "Wrong username or password."})
        return None
    with lock:
        if any(i["name"].lower() == name.lower() for i in clients.values()):
            send(conn, {"type": "auth", "ok": False, "error": "This user is already logged in."})
            return None
        clients[conn] = {"name": name, "room": None}
        names = list(rooms)
    send(conn, {"type": "auth", "ok": True, "name": name})
    send(conn, {"type": "rooms", "rooms": names})
    join_room(conn, "General")
    return name


def handle(conn):
    me = None
    try:
        for line in conn.makefile("r", encoding="utf-8"):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            kind = m.get("type")
            if me is None:
                try:
                    me = authenticate(conn, kind, m)
                except sqlite3.Error as e:
                    print("Database error:", e)
                    send(conn, {"type": "auth", "ok": False, "error": "Server database error."})
            elif kind == "msg":
                handle_message(conn, str(m.get("text", "")))
            elif kind == "join":
                join_room(conn, str(m.get("room", "")))
    except OSError:
        pass
    finally:
        with lock:
            info = clients.pop(conn, None)
        if info and info["room"]:
            send_to(in_room(info["room"]), {"type": "system", "text": f"{info['name']} disconnected."})
            push_users(info["room"])
        conn.close()


def main():
    try:
        init_db()
    except sqlite3.Error as e:
        print("Could not open the database:", e)
        return
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind((HOST, PORT))
    except OSError as e:
        print(f"Could not start server on port {PORT}: {e}")
        return
    srv.listen()
    print(f"Chat server running on {HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=handle, args=(conn,), daemon=True).start()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        srv.close()


if __name__ == "__main__":
    main()

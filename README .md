# Chat Application (Python)

A chat application built with Python sockets and threading, in two versions.

| Version | Files | What it is |
|---|---|---|
| Beginner | `server.py`, `client.py` | Two-user command-line chat on localhost |
| Advanced | `chat_server.py`, `chat_gui.py` | Multi-user tkinter GUI with accounts, rooms and saved history |

No extra packages are needed (Python 3.8+ with tkinter, which comes with the standard Windows installer).

## Beginner version

Features: two-user chat over TCP sockets, threading so sending and receiving work together, names, timestamps, and a notice when the other user disconnects.

```bash
python server.py      # terminal 1
python client.py      # terminal 2
```
Type `exit` to leave.

## Advanced version

Features:
- tkinter GUI (login screen, chat screen)
- Registration and login, stored in an SQLite database (`chat.db`)
- Chat rooms: General, Python and Random by default, or create your own with **+ New room**
- Message history: the last 50 messages of a room load when you join it
- Notifications: unread counter next to rooms, a sound for new messages, and a title change when the window is in the background
- Emoji shortcodes: `:smile:` `:laugh:` `:heart:` `:thumbsup:` `:fire:` `:sad:` `:wave:` `:party:`
- Online users list for each room
- Error handling for database failures and lost connections

```bash
python chat_server.py     # terminal 1, keep it running
python chat_gui.py        # terminal 2
python chat_gui.py        # terminal 3, a second user
```
Register two different usernames, then chat between the two windows.

## How data is stored and protected (transparency)

- **Passwords** are never stored as text. Each one is salted and hashed with PBKDF2-SHA256 before it goes into `chat.db`.
- **Messages** are stored as plain text in `chat.db` (table `messages`) so history can be shown. Anyone with access to that file can read them.
- **Network traffic is not encrypted.** Messages and passwords travel as plain JSON over TCP. This is fine for learning on localhost, but this version should not be used over the internet. Adding TLS would be the next step.
- `chat.db` is created next to `chat_server.py` and is excluded from Git by `.gitignore`.

## Tech stack

Python 3, `socket`, `threading`, `tkinter`, `sqlite3`, `hashlib`

## Author

Chirag Vaishnav - BCA student, Rawal Institute of Management (MDU)

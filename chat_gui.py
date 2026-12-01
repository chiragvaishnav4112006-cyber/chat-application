"""Advanced chat client (tkinter GUI).  Start chat_server.py first.

Run:   python chat_gui.py      (open it twice to chat with yourself)
"""

import json
import queue
import socket
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

HOST = "127.0.0.1"
PORT = 5556


class ChatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.geometry("820x520")
        self.minsize(640, 420)
        self.sock = None
        self.inbox = queue.Queue()      # messages from the network thread
        self.name = None
        self.room = None
        self.rooms = []
        self.unread = {}
        self.frame = None
        self.show_login()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<FocusIn>", lambda e: self.title(f"Chat - {self.name}") if self.name else None)
        self.after(100, self.poll)

    # ---------- Login screen ----------
    def show_login(self):
        if self.frame:
            self.frame.destroy()
        self.title("Chat - Login")
        self.frame = f = ttk.Frame(self, padding=30)
        f.pack(expand=True)
        ttk.Label(f, text="Chat Application", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 16))
        self.user_var, self.pass_var = tk.StringVar(), tk.StringVar()
        ttk.Label(f, text="Username").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(f, textvariable=self.user_var, width=24).grid(row=1, column=1)
        ttk.Label(f, text="Password").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        pw = ttk.Entry(f, textvariable=self.pass_var, show="*", width=24)
        pw.grid(row=2, column=1)
        pw.bind("<Return>", lambda e: self.auth("login"))
        btns = ttk.Frame(f)
        btns.grid(row=3, column=0, columnspan=2, pady=12)
        ttk.Button(btns, text="Login", command=lambda: self.auth("login")).pack(side="left", padx=4)
        ttk.Button(btns, text="Register", command=lambda: self.auth("register")).pack(side="left", padx=4)
        self.status = ttk.Label(f, text="", foreground="#c62828", wraplength=300)
        self.status.grid(row=4, column=0, columnspan=2)

    def auth(self, kind):
        user, password = self.user_var.get().strip(), self.pass_var.get()
        if not user or not password:
            self.status.config(text="Enter a username and password.")
            return
        if self.connect():
            self.send({"type": kind, "username": user, "password": password})

    # ---------- Networking ----------
    def connect(self):
        if self.sock:
            return True
        try:
            self.sock = socket.create_connection((HOST, PORT), timeout=5)
            self.sock.settimeout(None)
        except OSError:
            self.sock = None
            messagebox.showerror("Cannot connect", "Could not reach the server.\n"
                                 "Start chat_server.py first, then try again.")
            return False
        threading.Thread(target=self.reader, args=(self.sock,), daemon=True).start()
        return True

    def reader(self, sock):
        try:
            for line in sock.makefile("r", encoding="utf-8"):
                try:
                    self.inbox.put(json.loads(line))
                except ValueError:
                    pass
        except OSError:
            pass
        self.inbox.put({"type": "closed", "sock": sock})

    def send(self, obj):
        try:
            self.sock.sendall((json.dumps(obj) + "\n").encode("utf-8"))
        except (OSError, AttributeError):
            self.lost_connection()

    def poll(self):
        try:
            while True:
                self.handle(self.inbox.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def lost_connection(self):
        if self.sock is None:
            return
        self.sock = None
        self.name = self.room = None
        messagebox.showwarning("Disconnected", "The connection to the server was lost.")
        self.show_login()

    # ---------- Handling messages from the server ----------
    def handle(self, m):
        kind = m.get("type")
        if kind == "closed":
            if m.get("sock") is self.sock:
                self.lost_connection()
        elif kind == "auth":
            if m.get("ok"):
                self.name = m["name"]
                self.show_chat()
            else:
                self.status.config(text=m.get("error", "Login failed."))
        elif self.name is None:
            return
        elif kind == "rooms":
            self.rooms = m["rooms"]
            self.refresh_rooms()
        elif kind == "history":
            self.room = m["room"]
            self.unread[self.room] = 0
            self.room_label.config(text="# " + self.room)
            self.text.config(state="normal")
            self.text.delete("1.0", "end")
            self.text.config(state="disabled")
            for old in m["messages"]:
                self.add_message(old["sender"], old["text"], old["ts"])
            self.refresh_rooms()
        elif kind == "msg":
            if m["room"] == self.room:
                self.add_message(m["sender"], m["text"], m["ts"])
                if m["sender"] != self.name:
                    self.alert()
        elif kind == "notify":
            self.unread[m["room"]] = self.unread.get(m["room"], 0) + 1
            self.refresh_rooms()
            self.bell()
        elif kind == "users":
            if m["room"] == self.room:
                self.user_list.delete(0, "end")
                for u in m["users"]:
                    self.user_list.insert("end", u)
        elif kind == "system":
            self.add(("* " + m["text"], "sys"))

    def alert(self):
        """Sound and title change when a message arrives while the window is in the background."""
        if self.focus_displayof() is None:
            self.bell()
            self.title(f"(new message) Chat - {self.name}")

    # ---------- Chat screen ----------
    def show_chat(self):
        self.frame.destroy()
        self.title(f"Chat - {self.name}")
        self.frame = f = ttk.Frame(self)
        f.pack(fill="both", expand=True)

        side = ttk.Frame(f, padding=8)
        side.pack(side="left", fill="y")
        ttk.Label(side, text="Rooms", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.room_list = tk.Listbox(side, width=20, height=8, exportselection=False)
        self.room_list.pack(fill="x")
        self.room_list.bind("<<ListboxSelect>>", self.pick_room)
        ttk.Button(side, text="+ New room", command=self.new_room).pack(fill="x", pady=4)
        ttk.Label(side, text="Online in this room", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 0))
        self.user_list = tk.Listbox(side, width=20)
        self.user_list.pack(fill="both", expand=True)

        main = ttk.Frame(f, padding=8)
        main.pack(side="left", fill="both", expand=True)
        self.room_label = ttk.Label(main, text="", font=("Segoe UI", 12, "bold"))
        self.room_label.pack(anchor="w")
        box = ttk.Frame(main)
        box.pack(fill="both", expand=True)
        self.text = tk.Text(box, state="disabled", wrap="word", font=("Segoe UI", 11), padx=8, pady=6)
        sb = ttk.Scrollbar(box, command=self.text.yview)
        self.text.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_config("time", foreground="gray")
        self.text.tag_config("me", foreground="#1565c0", font=("Segoe UI", 11, "bold"))
        self.text.tag_config("other", foreground="#2e7d32", font=("Segoe UI", 11, "bold"))
        self.text.tag_config("sys", foreground="gray", font=("Segoe UI", 10, "italic"))

        bottom = ttk.Frame(main)
        bottom.pack(fill="x", pady=(8, 0))
        self.msg_var = tk.StringVar()
        entry = ttk.Entry(bottom, textvariable=self.msg_var)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda e: self.send_msg())
        entry.focus()
        ttk.Button(bottom, text="Send", command=self.send_msg).pack(side="left", padx=(6, 0))
        ttk.Label(main, foreground="gray",
                  text="Emoji: :smile: :laugh: :heart: :thumbsup: :fire: :sad: :wave: :party:").pack(anchor="w", pady=(4, 0))

    def refresh_rooms(self):
        self.room_list.delete(0, "end")
        for r in self.rooms:
            n = self.unread.get(r, 0)
            self.room_list.insert("end", f"{r}  ({n} new)" if n else r)
            if r == self.room:
                self.room_list.selection_set("end")

    def pick_room(self, _event):
        sel = self.room_list.curselection()
        if sel and self.rooms[sel[0]] != self.room:
            self.send({"type": "join", "room": self.rooms[sel[0]]})

    def new_room(self):
        name = simpledialog.askstring("New room", "Room name:", parent=self)
        if name and name.strip():
            self.send({"type": "join", "room": name.strip()})

    def send_msg(self):
        text = self.msg_var.get().strip()
        if text:
            self.send({"type": "msg", "text": text})
            self.msg_var.set("")

    def add(self, *parts):
        self.text.config(state="normal")
        for chunk, tag in parts:
            self.text.insert("end", chunk, tag)
        self.text.insert("end", "\n")
        self.text.config(state="disabled")
        self.text.see("end")

    def add_message(self, sender, text, ts):
        who = "me" if sender == self.name else "other"
        self.add((f"[{ts[11:16]}] ", "time"), (sender + ": ", who), (text, ()))

    def on_close(self):
        sock, self.sock = self.sock, None
        if sock:
            try:
                sock.close()
            except OSError:
                pass
        self.destroy()


if __name__ == "__main__":
    ChatApp().mainloop()

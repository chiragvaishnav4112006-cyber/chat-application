"""Chat server - run this first. Two-user chat over sockets (localhost)."""

import os
import socket
import threading
from datetime import datetime

HOST = "127.0.0.1"   # localhost: both programs on the same computer
PORT = 5555


def now():
    return datetime.now().strftime("%H:%M:%S")


def receive_messages(conn, peer_name):
    """Runs in a separate thread: prints everything the client sends."""
    while True:
        try:
            data = conn.recv(1024)
        except OSError:
            data = b""
        if not data:
            print(f"\n[{now()}] *** {peer_name} has disconnected. Chat ended. ***")
            conn.close()
            os._exit(0)
        print(f"\r[{now()}] {peer_name}: {data.decode('utf-8')}\nYou: ", end="", flush=True)


def main():
    name = input("Enter your name: ").strip() or "Server"

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((HOST, PORT))
    except OSError as e:
        print(f"Could not start server on port {PORT}: {e}")
        return
    server.listen(1)
    print(f"Waiting for a client on {HOST}:{PORT} ...")

    conn, addr = server.accept()
    conn.sendall(name.encode("utf-8"))                 # tell the client our name
    peer_name = conn.recv(1024).decode("utf-8") or "Client"
    print(f"[{now()}] *** {peer_name} connected. Type 'exit' to leave. ***")

    threading.Thread(target=receive_messages, args=(conn, peer_name), daemon=True).start()

    try:
        while True:
            msg = input("You: ")
            if msg.strip().lower() == "exit":
                break
            if msg.strip():
                conn.sendall(msg.encode("utf-8"))
    except (KeyboardInterrupt, EOFError, OSError):
        pass
    finally:
        print(f"[{now()}] *** You left the chat. ***")
        conn.close()
        server.close()


if __name__ == "__main__":
    main()

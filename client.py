"""Chat client - run this after server.py is running."""

import os
import socket
import threading
from datetime import datetime

HOST = "127.0.0.1"
PORT = 5555


def now():
    return datetime.now().strftime("%H:%M:%S")


def receive_messages(sock, peer_name):
    """Runs in a separate thread: prints everything the server sends."""
    while True:
        try:
            data = sock.recv(1024)
        except OSError:
            data = b""
        if not data:
            print(f"\n[{now()}] *** {peer_name} has disconnected. Chat ended. ***")
            sock.close()
            os._exit(0)
        print(f"\r[{now()}] {peer_name}: {data.decode('utf-8')}\nYou: ", end="", flush=True)


def main():
    name = input("Enter your name: ").strip() or "Client"

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((HOST, PORT))
    except (ConnectionRefusedError, OSError):
        print("Could not connect. Start server.py first, then run this again.")
        return

    peer_name = sock.recv(1024).decode("utf-8") or "Server"   # server sends its name first
    sock.sendall(name.encode("utf-8"))
    print(f"[{now()}] *** Connected to {peer_name}. Type 'exit' to leave. ***")

    threading.Thread(target=receive_messages, args=(sock, peer_name), daemon=True).start()

    try:
        while True:
            msg = input("You: ")
            if msg.strip().lower() == "exit":
                break
            if msg.strip():
                sock.sendall(msg.encode("utf-8"))
    except (KeyboardInterrupt, EOFError, OSError):
        pass
    finally:
        print(f"[{now()}] *** You left the chat. ***")
        sock.close()


if __name__ == "__main__":
    main()

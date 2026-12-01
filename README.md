# Chat Application (Python)

A simple two-user chat application built with Python sockets and threading. One person runs the server, another connects as a client, and both can send messages at the same time.

## Features

- Client-server chat over TCP sockets on localhost
- Threading, so sending and receiving work at the same time
- Each user enters a name, shown next to their messages
- Timestamps on messages
- Notice when the other user disconnects

## Requirements

- Python 3.8 or newer (no extra packages needed)

## How to run

1. Clone the project:
   ```bash
   git clone https://github.com/chiragvaishnav4112006-cyber/chat-application.git
   cd chat-application
   ```
2. Start the server in one terminal:
   ```bash
   python server.py
   ```
3. Start the client in a second terminal:
   ```bash
   python client.py
   ```
4. Type a message in either window and press Enter. Type `exit` (or press Ctrl+C) to leave the chat.

## Files

| File | Purpose |
|---|---|
| `server.py` | Waits for a client, then relays messages |
| `client.py` | Connects to the server and chats |

## Notes

- This version works on one computer (localhost, port 5555) only. Start `server.py` before `client.py`.
- Messages are sent as plain text and are not encrypted.

## Tech stack

Python 3, `socket`, `threading`

## Author

Chirag Vaishnav - BCA student, Rawal Institute of Management (MDU)

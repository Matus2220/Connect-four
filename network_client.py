"""Spolocna TCP logika pre Connect Four klientov."""

import socket
import threading
from typing import Callable

from protocol import PREFERRED_ANY, decode_messages, encode_message

CONNECT_TIMEOUT = 10
MessageHandler = Callable[[dict], None]


class NetworkClient:
    def __init__(
        self,
        host: str,
        port: int,
        on_message: MessageHandler,
        preferred_color: str = PREFERRED_ANY,
    ):
        self.host = host
        self.port = port
        self.on_message = on_message
        self.preferred_color = preferred_color
        self.sock: socket.socket | None = None
        self.buffer = b""
        self.player: str | None = None
        self.turn: str | None = None
        self.board: list[list[str]] | None = None
        self.game_over = False
        self.winner: str | None = None
        self.lock = threading.Lock()
        self.running = True

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(CONNECT_TIMEOUT)
        try:
            self.sock.connect((self.host, self.port))
        finally:
            self.sock.settimeout(None)
    def send(self, msg: dict) -> None:
        if self.sock:
            self.sock.sendall(encode_message(msg))

    def send_ack(self, msg_id: int) -> None:
        self.send({"type": "ACK", "msg_id": msg_id})

    def send_move(self, col: int) -> None:
        self.send({"type": "MOVE", "col": col})

    def send_rematch(self) -> None:
        self.send({"type": "REMATCH"})

    def can_move(self) -> bool:
        return (
            self.running
            and not self.game_over
            and self.player is not None
            and self.turn == self.player
        )

    def _handle_message(self, msg: dict) -> None:
        msg_type = msg.get("type")

        if msg_type in ("WELCOME", "STATE") and "msg_id" in msg:
            self.send_ack(msg["msg_id"])

        if msg_type == "WELCOME":
            self.player = msg.get("player")

        if msg_type == "STATE":
            self.turn = msg.get("turn")
            self.board = msg.get("board")
            self.game_over = msg.get("game_over", False)
            self.winner = msg.get("winner")

        self.on_message(msg)

    def receiver_loop(self) -> None:
        assert self.sock is not None
        try:
            while self.running:
                data = self.sock.recv(4096)
                if not data:
                    self.running = False
                    self.on_message({"type": "DISCONNECT"})
                    break
                self.buffer += data
                messages, self.buffer = decode_messages(self.buffer)
                for msg in messages:
                    with self.lock:
                        self._handle_message(msg)
        except ConnectionResetError:
            self.running = False
            self.on_message({"type": "DISCONNECT"})

    def start(self) -> None:
        self.connect()
        self.send({"type": "JOIN", "preferred_color": self.preferred_color})
        threading.Thread(target=self.receiver_loop, daemon=True).start()

    def close(self) -> None:
        self.running = False
        if self.sock:
            self.sock.close()

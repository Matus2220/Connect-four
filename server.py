"""TCP server pre Connect Four s potvrdzovanim sprav (ACK)."""

import argparse
import socket
import sys
import threading
import time
from typing import Any

from game import (
    board_to_display,
    check_winner,
    drop_disc,
    empty_board,
    is_board_full,
    is_valid_move,
    opponent,
)
from protocol import (
    PLAYER_RED,
    PLAYER_YELLOW,
    PLAYER_GREEN,
    PLAYER_PURPLE,
    PLAYER_BLUE,
    PLAYER_ORANGE,
    PLAYER_CYAN,
    PREFERRED_ANY,
    decode_messages,
    encode_message,
)


def get_local_ip() -> str | None:
    """Vrati lokalnu IP v sieti (pre pripojenie z ineho PC)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return None


PLAYER_LABELS = {
    PLAYER_RED: "Cerveny (R)",
    PLAYER_YELLOW: "Zlty (Y)",
    PLAYER_GREEN: "Zeleny (G)",
    PLAYER_PURPLE: "Fialovy (P)",
    PLAYER_BLUE: "Modry (B)",
    PLAYER_ORANGE: "Oranzovy (O)",
    PLAYER_CYAN: "Azurovy (C)",
}

JOIN_TIMEOUT = 30


def read_join_message(sock: socket.socket) -> str:
    """Precita JOIN spravu od klienta hned po TCP pripojeni."""
    buffer = b""
    sock.settimeout(JOIN_TIMEOUT)
    try:
        while True:
            messages, buffer = decode_messages(buffer)
            for msg in messages:
                if msg.get("type") == "JOIN":
                    preferred = msg.get("preferred_color", PREFERRED_ANY)
                    valid_colors = {PLAYER_RED, PLAYER_YELLOW, PLAYER_GREEN, PLAYER_PURPLE, PLAYER_BLUE, PLAYER_ORANGE, PLAYER_CYAN, PREFERRED_ANY}
                    if preferred in valid_colors:
                        return preferred
                    return PREFERRED_ANY
            data = sock.recv(4096)
            if not data:
                raise ConnectionError("Klient sa odpojil pred odoslanim JOIN.")
            buffer += data
    finally:
        sock.settimeout(None)


def assign_player_color(preferred: str, taken: set[str]) -> str:
    """Priradi farbu podla preferencie a uz obsadenych farieb."""
    all_colors = {PLAYER_RED, PLAYER_YELLOW, PLAYER_GREEN, PLAYER_PURPLE, PLAYER_BLUE, PLAYER_ORANGE, PLAYER_CYAN}
    available = all_colors - taken
    if preferred in available:
        return preferred
    if preferred == PREFERRED_ANY or preferred not in all_colors:
        # Vrat prvú dostupnú farbu
        return next(iter(available)) if available else PLAYER_RED
    # Ak požadovaná farba nie je dostupná, vrat inú
    return next(iter(available)) if available else PLAYER_RED


class ClientConnection:
    def __init__(self, sock: socket.socket, addr: tuple[str, int], player: str):
        self.sock = sock
        self.addr = addr
        self.player = player
        self.buffer = b""
        self.lock = threading.Lock()
        self.pending_acks: dict[int, dict[str, Any]] = {}

    def send(self, msg: dict[str, Any]) -> None:
        with self.lock:
            self.sock.sendall(encode_message(msg))

    def track_pending(self, msg_id: int, payload: dict[str, Any]) -> None:
        self.pending_acks[msg_id] = payload


class GameServer:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.board = empty_board()
        # Start with no fixed starting color; will pick from connected players
        self.turn: str | None = None
        self.clients: dict[str, ClientConnection] = {}
        self.msg_id = 0
        self.game_over = False
        self.winner: str | None = None
        self.scores: dict[str, int] = {}
        self.rematch_votes: set[str] = set()
        self.lock = threading.Lock()

    def next_msg_id(self) -> int:
        self.msg_id += 1
        return self.msg_id

    def broadcast_state(self, extra: dict[str, Any] | None = None) -> None:
        """Posle STATE obom hracom a caka na ACK od kazdeho."""
        msg_id = self.next_msg_id()
        payload: dict[str, Any] = {
            "type": "STATE",
            "msg_id": msg_id,
            "board": self.board,
            "turn": self.turn,
            "game_over": self.game_over,
            "winner": self.winner,
            "scores": self.scores,
        }
        if extra:
            payload.update(extra)

        for client in self.clients.values():
            client.track_pending(msg_id, payload)
            client.send(payload)

        self._wait_for_acks(msg_id)

    def send_to_player(self, player: str, msg: dict[str, Any], require_ack: bool = False) -> None:
        client = self.clients[player]
        if require_ack and "msg_id" in msg:
            client.track_pending(msg["msg_id"], msg)
        client.send(msg)
        if require_ack and "msg_id" in msg:
            self._wait_for_acks(msg["msg_id"], players=[player])

    def _wait_for_acks(self, msg_id: int, players: list[str] | None = None) -> None:
        targets = players or list(self.clients.keys())
        for player in targets:
            client = self.clients[player]
            while msg_id in client.pending_acks:
                time.sleep(0.02)

    def handle_ack(self, player: str, ack_msg_id: int) -> None:
        client = self.clients.get(player)
        if client and ack_msg_id in client.pending_acks:
            del client.pending_acks[ack_msg_id]
            print(f"[ACK] Hrac {player} potvrdil spravu #{ack_msg_id}")

    def handle_move(self, player: str, col: int) -> None:
        with self.lock:
            if self.game_over:
                self.send_to_player(
                    player,
                    {"type": "ERROR", "message": "Hra uz skoncila."},
                )
                return

            if player != self.turn:
                self.send_to_player(
                    player,
                    {"type": "MOVE_INVALID", "message": "Nie si na rade."},
                )
                return

            if not is_valid_move(self.board, col):
                self.send_to_player(
                    player,
                    {"type": "MOVE_INVALID", "message": f"Stlpec {col} je plny alebo neplatny."},
                )
                return

            row = drop_disc(self.board, col, player)
            print(f"[MOVE] Hrac {player} -> stlpec {col}, riadok {row}")

            if check_winner(self.board, player):
                self.game_over = True
                self.winner = player
                # Zvys skore vitaza
                self.scores[player] = self.scores.get(player, 0) + 1
            elif is_board_full(self.board):
                self.game_over = True
                self.winner = None
            else:
                self.turn = opponent(player)

            self.broadcast_state({"last_move": {"player": player, "col": col, "row": row}})

    def reset_game(self) -> None:
        self.board = empty_board()
        # Vyber prveho hraca (poradie pripojenia) ako toho, kto zacne
        if self.clients:
            self.turn = next(iter(self.clients.keys()))
        else:
            self.turn = PLAYER_RED
        self.game_over = False
        self.winner = None
        self.rematch_votes.clear()
        print("[SERVER] Nova hra zacina!")
        starter_label = PLAYER_LABELS.get(self.turn, "Hrac")
        self.broadcast_state({"message": f"Nova hra! {starter_label} zacina."})

    def _broadcast_rematch_status(self) -> None:
        msg = {
            "type": "REMATCH_STATUS",
            "votes": len(self.rematch_votes),
            "needed": 2,
        }
        for client in self.clients.values():
            client.send(msg)

    def handle_rematch(self, player: str) -> None:
        with self.lock:
            if not self.game_over:
                self.send_to_player(
                    player,
                    {"type": "ERROR", "message": "Hra este neskoncila."},
                )
                return

            self.rematch_votes.add(player)
            print(f"[REMATCH] Hrac {player} chce hrat znova ({len(self.rematch_votes)}/2)")

            if len(self.rematch_votes) >= 2:
                self.reset_game()
            else:
                self._broadcast_rematch_status()

    def on_client_message(self, player: str, msg: dict[str, Any]) -> None:
        msg_type = msg.get("type")

        if msg_type == "ACK":
            self.handle_ack(player, msg.get("msg_id"))
            return

        if msg_type == "MOVE":
            col = msg.get("col")
            if not isinstance(col, int):
                self.send_to_player(
                    player,
                    {"type": "MOVE_INVALID", "message": "Stlpec musi byt cele cislo 0-6."},
                )
                return
            # Tah spracuj mimo client_loop — inak vlakno caka na ACK
            # a nemoze precitat ACK od toho isteho hraca (deadlock).
            threading.Thread(
                target=self.handle_move, args=(player, col), daemon=True
            ).start()
            return

        if msg_type == "REMATCH":
            threading.Thread(
                target=self.handle_rematch, args=(player,), daemon=True
            ).start()
            return

        if msg_type == "JOIN":
            self.send_to_player(
                player,
                {"type": "ERROR", "message": "JOIN sa posiela len pri pripojeni."},
            )
            return

        self.send_to_player(
            player,
            {"type": "ERROR", "message": f"Neznama sprava: {msg_type}"},
        )

    def client_loop(self, client: ClientConnection) -> None:
        player = client.player
        try:
            while True:
                data = client.sock.recv(4096)
                if not data:
                    break
                client.buffer += data
                messages, client.buffer = decode_messages(client.buffer)
                for msg in messages:
                    self.on_client_message(player, msg)
        except ConnectionResetError:
            pass
        finally:
            print(f"[DISCONNECT] Hrac {player} ({client.addr})")
            client.sock.close()

    def run(self) -> None:
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            server_sock.bind((self.host, self.port))
        except OSError:
            print(f"[CHYBA] Port {self.port} je obsadeny.")
            print("Ukonci stary server (Ctrl+C v terminali) alebo spusti: python server.py --port 5556")
            sys.exit(1)

        server_sock.listen(2)

        local_ip = get_local_ip()
        print(f"[SERVER] Connect Four bezi na porte {self.port}")
        print("[SERVER] Pripojenie z toho isteho PC: 127.0.0.1")
        if local_ip:
            print(f"[SERVER] Pripojenie z ineho PC v sieti: {local_ip}")
        print("[SERVER] Cakam na 2 hracov...")
        print("[SERVER] Tip: ak sa druhy PC nepripoji, povol port vo Windows Firewall")

        taken: set[str] = set()

        while len(self.clients) < 2:
            conn, addr = server_sock.accept()
            try:
                preferred = read_join_message(conn)
            except (ConnectionError, OSError, TimeoutError) as exc:
                print(f"[CHYBA] Klient z {addr} sa neprihlasil: {exc}")
                conn.close()
                continue

            player = assign_player_color(preferred, taken)
            taken.add(player)
            label = PLAYER_LABELS[player]
            client = ClientConnection(conn, addr, player)
            self.clients[player] = client

            if preferred not in (PREFERRED_ANY, player):
                wanted = PLAYER_LABELS.get(preferred, preferred)
                welcome_msg = f"Farba {wanted} je obsadena. Hras ako {label}."
            else:
                welcome_msg = f"Vitaj! Hras ako {label}."

            welcome_id = self.next_msg_id()
            welcome = {
                "type": "WELCOME",
                "msg_id": welcome_id,
                "player": player,
                "label": label,
                "message": welcome_msg,
            }
            client.track_pending(welcome_id, welcome)
            client.send(welcome)
            threading.Thread(
                target=self.client_loop, args=(client,), daemon=True
            ).start()
            print(f"[CONNECT] {label} pripojeny z {addr}")

        if len(self.clients) < 2:
            print("[CHYBA] Nepodarilo sa pripojit oboch hracov.")
            server_sock.close()
            for client in self.clients.values():
                client.sock.close()
            sys.exit(1)

        # Pockame na ACK welcome sprav
        for client in self.clients.values():
            while client.pending_acks:
                time.sleep(0.05)

        print("[SERVER] Oba hraci pripojeni. Hra zacina!")
        print(board_to_display(self.board))
        # Inicializuj skore pre pripojene farby a vyber hraca, ktory zacne
        for p in self.clients.keys():
            self.scores.setdefault(p, 0)
        if self.turn is None:
            self.turn = next(iter(self.clients.keys()))
        starter_label = PLAYER_LABELS.get(self.turn, "Hrac")
        self.broadcast_state({"message": f"Hra zacala. {starter_label} zacina."})

        try:
            while True:
                time.sleep(0.2)
        except KeyboardInterrupt:
            print("\n[SERVER] Ukoncujem...")
        finally:
            server_sock.close()
            for client in self.clients.values():
                client.sock.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect Four TCP server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind adresa")
    parser.add_argument("--port", type=int, default=5555, help="TCP port")
    args = parser.parse_args()

    GameServer(args.host, args.port).run()


if __name__ == "__main__":
    main()

"""Spolocny protokol pre Connect Four TCP hru."""

import json
from typing import Any

ROWS = 6
COLS = 7
WIN_LENGTH = 4

PLAYER_RED = "R"
PLAYER_YELLOW = "Y"
PLAYER_GREEN = "G"
PLAYER_PURPLE = "P"
PLAYER_BLUE = "B"
PLAYER_ORANGE = "O"
PLAYER_CYAN = "C"
PREFERRED_ANY = "any"
EMPTY = " "

# Mapovanie farieb na ich protihráčov
OPPONENT_MAP = {
    PLAYER_RED: PLAYER_YELLOW,
    PLAYER_YELLOW: PLAYER_RED,
    PLAYER_GREEN: PLAYER_PURPLE,
    PLAYER_PURPLE: PLAYER_GREEN,
    PLAYER_BLUE: PLAYER_ORANGE,
    PLAYER_ORANGE: PLAYER_BLUE,
    PLAYER_CYAN: PLAYER_RED,
}


def encode_message(msg: dict[str, Any]) -> bytes:
    return (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")


def decode_messages(buffer: bytes) -> tuple[list[dict[str, Any]], bytes]:
    """Rozparsuje kompletne prijate JSON spravy z buffera (newline-delimited)."""
    messages: list[dict[str, Any]] = []
    while b"\n" in buffer:
        line, buffer = buffer.split(b"\n", 1)
        if not line.strip():
            continue
        messages.append(json.loads(line.decode("utf-8")))
    return messages, buffer

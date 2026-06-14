"""Spolocny protokol pre Connect Four TCP hru."""

import json
from dataclasses import dataclass
from typing import Any

ROWS = 6
COLS = 7
WIN_LENGTH = 4

PLAYER_RED = "R"
PLAYER_YELLOW = "Y"
EMPTY = " "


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


@dataclass
class PendingMessage:
    msg_id: int
    payload: dict[str, Any]
    recipient: Any  # socket wrapper

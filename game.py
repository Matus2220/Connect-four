"""Herna logika Connect Four (4 v rade)."""

from protocol import COLS, EMPTY, PLAYER_RED, PLAYER_YELLOW, ROWS, WIN_LENGTH


def empty_board() -> list[list[str]]:
    return [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]


def board_from_lists(rows: list[list[str]]) -> list[list[str]]:
    return [list(row) for row in rows]


def drop_disc(board: list[list[str]], col: int, player: str) -> int | None:
    """Pusti disk do stlpca. Vrati riadok kam padol, alebo None ak je plny."""
    if col < 0 or col >= COLS:
        return None
    for row in range(ROWS):
        if board[row][col] == EMPTY:
            board[row][col] = player
            return row
    return None


def is_valid_move(board: list[list[str]], col: int) -> bool:
    if col < 0 or col >= COLS:
        return False
    return board[ROWS - 1][col] == EMPTY


def check_winner(board: list[list[str]], player: str) -> bool:
    directions = [(0, 1), (1, 0), (1, 1), (1, -1)]
    for row in range(ROWS):
        for col in range(COLS):
            if board[row][col] != player:
                continue
            for dr, dc in directions:
                count = 1
                for step in range(1, WIN_LENGTH):
                    nr, nc = row + dr * step, col + dc * step
                    if (
                        0 <= nr < ROWS
                        and 0 <= nc < COLS
                        and board[nr][nc] == player
                    ):
                        count += 1
                    else:
                        break
                if count >= WIN_LENGTH:
                    return True
    return False


def is_board_full(board: list[list[str]]) -> bool:
    return all(board[ROWS - 1][col] != EMPTY for col in range(COLS))


def opponent(player: str) -> str:
    return PLAYER_YELLOW if player == PLAYER_RED else PLAYER_RED


def board_to_display(board: list[list[str]]) -> str:
    """Vykresli dosku s hornym riadkom ako indexy stlpcov."""
    lines = ["  " + " ".join(str(c) for c in range(COLS))]
    for row in reversed(range(ROWS)):
        cells = []
        for col in range(COLS):
            cell = board[row][col]
            symbol = "." if cell == EMPTY else cell
            cells.append(symbol)
        lines.append(f"{row} " + " ".join(cells))
    return "\n".join(lines)

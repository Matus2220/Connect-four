"""Connect Four klient s Tkinter grafikou."""

import argparse
import sys
import tkinter as tk
from tkinter import messagebox

from network_client import NetworkClient
from protocol import COLS, EMPTY, PLAYER_RED, PLAYER_YELLOW, ROWS

CELL = 64
PADDING = 16
HOLE = 52

COLOR_BOARD = "#1B4F8A"
COLOR_BOARD_DARK = "#153E6E"
COLOR_RED = "#E74C3C"
COLOR_RED_DARK = "#C0392B"
COLOR_YELLOW = "#F1C40F"
COLOR_YELLOW_DARK = "#D4AC0D"
COLOR_EMPTY = "#0D2B4E"
COLOR_TEXT = "#FFFFFF"
COLOR_PANEL = "#F4F6F8"


class ConnectFourGUI:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.network = NetworkClient(host, port, self.on_network_message)

        self.root = tk.Tk()
        self.root.title("Connect Four — 4 v rade")
        self.root.configure(bg=COLOR_PANEL)
        self.root.resizable(False, False)

        self.status_var = tk.StringVar(value="Pripajam sa na server...")
        self.player_var = tk.StringVar(value="")
        self.cells: list[list[int]] = []

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=COLOR_PANEL, padx=PADDING, pady=12)
        header.pack(fill="x")

        tk.Label(
            header,
            text="Connect Four",
            font=("Segoe UI", 20, "bold"),
            bg=COLOR_PANEL,
            fg="#1B2838",
        ).pack(anchor="w")

        tk.Label(
            header,
            textvariable=self.player_var,
            font=("Segoe UI", 11),
            bg=COLOR_PANEL,
            fg="#5C6B7A",
        ).pack(anchor="w", pady=(4, 0))

        board_w = COLS * CELL + PADDING * 2
        board_h = ROWS * CELL + PADDING * 2 + 36
        self.canvas = tk.Canvas(
            self.root,
            width=board_w,
            height=board_h,
            bg=COLOR_BOARD,
            highlightthickness=0,
        )
        self.canvas.pack(padx=PADDING, pady=(0, 8))
        self.canvas.bind("<Button-1>", self.on_click)

        for col in range(COLS):
            x = PADDING + col * CELL + CELL // 2
            self.canvas.create_text(
                x,
                PADDING // 2 + 8,
                text=str(col),
                fill=COLOR_TEXT,
                font=("Segoe UI", 10, "bold"),
            )

        self._draw_empty_board()

        footer = tk.Frame(self.root, bg=COLOR_PANEL, padx=PADDING, pady=12)
        footer.pack(fill="x")

        self.status_label = tk.Label(
            footer,
            textvariable=self.status_var,
            font=("Segoe UI", 11, "bold"),
            bg=COLOR_PANEL,
            fg="#1B2838",
            wraplength=board_w,
            justify="left",
        )
        self.status_label.pack(anchor="w")

        tk.Label(
            footer,
            text=f"Server: {self.host}:{self.port}  |  Klikni na stlpec",
            font=("Segoe UI", 9),
            bg=COLOR_PANEL,
            fg="#7B8A99",
        ).pack(anchor="w", pady=(6, 0))

    def _cell_center(self, row: int, col: int) -> tuple[int, int]:
        x = PADDING + col * CELL + CELL // 2
        y = PADDING + 28 + (ROWS - 1 - row) * CELL + CELL // 2
        return x, y

    def _draw_empty_board(self) -> None:
        self.canvas.delete("disc")
        self.cells = []
        for row in range(ROWS):
            row_ids = []
            for col in range(COLS):
                x, y = self._cell_center(row, col)
                hole = self.canvas.create_oval(
                    x - HOLE // 2,
                    y - HOLE // 2,
                    x + HOLE // 2,
                    y + HOLE // 2,
                    fill=COLOR_EMPTY,
                    outline=COLOR_BOARD_DARK,
                    width=2,
                    tags=("disc", f"cell-{row}-{col}"),
                )
                row_ids.append(hole)
            self.cells.append(row_ids)

    def _disc_color(self, player: str) -> tuple[str, str]:
        if player == PLAYER_RED:
            return COLOR_RED, COLOR_RED_DARK
        return COLOR_YELLOW, COLOR_YELLOW_DARK

    def _render_board(self, board: list[list[str]]) -> None:
        for row in range(ROWS):
            for col in range(COLS):
                cell = board[row][col]
                x, y = self._cell_center(row, col)
                fill = COLOR_EMPTY
                outline = COLOR_BOARD_DARK
                if cell != EMPTY:
                    fill, outline = self._disc_color(cell)
                self.canvas.itemconfigure(self.cells[row][col], fill=fill, outline=outline)

    def _column_from_x(self, x: float) -> int | None:
        if x < PADDING or x > PADDING + COLS * CELL:
            return None
        return int((x - PADDING) // CELL)

    def on_click(self, event: tk.Event) -> None:
        if not self.network.can_move():
            return
        col = self._column_from_x(event.x)
        if col is None or col < 0 or col >= COLS:
            return
        self.network.send_move(col)
        self.status_var.set(f"Odosielam tah do stlpca {col}...")

    def on_network_message(self, msg: dict) -> None:
        self.root.after(0, lambda: self._handle_message(msg))

    def _handle_message(self, msg: dict) -> None:
        msg_type = msg.get("type")

        if msg_type == "DISCONNECT":
            self.status_var.set("Spojenie so serverom bolo ukoncene.")
            messagebox.showwarning("Odpojenie", "Server ukoncil spojenie.")
            self.root.after(500, self.on_close)
            return

        if msg_type == "WELCOME":
            player = msg.get("player")
            label = "Cerveny" if player == PLAYER_RED else "Zlty"
            self.player_var.set(f"Hras ako {label} ({player})")
            self.status_var.set(msg.get("message", "Pripojeny."))
            return

        if msg_type == "STATE":
            if msg.get("board"):
                self._render_board(msg["board"])

            if msg.get("game_over"):
                winner = msg.get("winner")
                if winner:
                    if winner == self.network.player:
                        self.status_var.set("Vyhral si!")
                        messagebox.showinfo("Koniec hry", "Vyhral si!")
                    else:
                        name = "Cerveny" if winner == PLAYER_RED else "Zlty"
                        self.status_var.set(f"Prehral si. Vyhral {name}.")
                        messagebox.showinfo("Koniec hry", f"Vyhral hrac {name}.")
                else:
                    self.status_var.set("Remiza!")
                    messagebox.showinfo("Koniec hry", "Remiza!")
            elif self.network.turn == self.network.player:
                self.status_var.set("Si na rade — klikni na stlpec.")
            else:
                name = "Cerveny" if self.network.turn == PLAYER_RED else "Zlty"
                self.status_var.set(f"Caka sa na hraca {name}...")
            return

        if msg_type == "MOVE_INVALID":
            self.status_var.set(msg.get("message", "Neplatny tah."))
            return

        if msg_type == "ERROR":
            self.status_var.set(msg.get("message", "Chyba."))
            return

    def on_close(self) -> None:
        self.network.close()
        self.root.destroy()

    def run(self) -> None:
        try:
            self.network.start()
        except ConnectionRefusedError:
            messagebox.showerror(
                "Chyba pripojenia",
                f"Nepodarilo sa pripojit na {self.host}:{self.port}.\n"
                "Spusti najprv server: python server.py",
            )
            self.root.destroy()
            sys.exit(1)

        self.root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect Four GUI klient")
    parser.add_argument("--host", default="127.0.0.1", help="Adresa servera")
    parser.add_argument("--port", type=int, default=5555, help="TCP port")
    args = parser.parse_args()

    ConnectFourGUI(args.host, args.port).run()


if __name__ == "__main__":
    main()

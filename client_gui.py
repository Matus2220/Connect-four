"""Connect Four klient s Tkinter grafikou."""

import argparse
import socket
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from network_client import NetworkClient
from protocol import COLS, EMPTY, PLAYER_RED, PLAYER_YELLOW, PLAYER_GREEN, PLAYER_PURPLE, PLAYER_BLUE, PLAYER_ORANGE, PLAYER_CYAN, PREFERRED_ANY, ROWS

CELL = 64
PADDING = 16
HOLE = 52
DEFAULT_PORT = 5555

COLOR_NAMES = {
    PLAYER_RED: "Cerveny",
    PLAYER_YELLOW: "Zlty",
    PLAYER_GREEN: "Zeleny",
    PLAYER_PURPLE: "Fialovy",
    PLAYER_BLUE: "Modry",
    PLAYER_ORANGE: "Oranzovy",
    PLAYER_CYAN: "Azurovy",
}

COLOR_BOARD = "#1B4F8A"
COLOR_BOARD_DARK = "#153E6E"
COLOR_RED = "#E74C3C"
COLOR_RED_DARK = "#C0392B"
COLOR_YELLOW = "#F1C40F"
COLOR_YELLOW_DARK = "#D4AC0D"
COLOR_GREEN = "#27AE60"
COLOR_GREEN_DARK = "#1E8449"
COLOR_PURPLE = "#8E44AD"
COLOR_PURPLE_DARK = "#6C3483"
COLOR_BLUE = "#3498DB"
COLOR_BLUE_DARK = "#2874A6"
COLOR_ORANGE = "#E67E22"
COLOR_ORANGE_DARK = "#CA6F1E"
COLOR_CYAN = "#1ABC9C"
COLOR_CYAN_DARK = "#16A085"
COLOR_EMPTY = "#0D2B4E"
COLOR_TEXT = "#FFFFFF"
COLOR_PANEL = "#F4F6F8"


def ask_server_address(
    default_host: str = "127.0.0.1", default_port: int = DEFAULT_PORT
) -> tuple[str, int, str] | None:
    """Zobrazi dialog na zadanie IP, portu a preferovanej farby."""
    root = tk.Tk()
    root.title("Pripojenie na server")
    root.configure(bg=COLOR_PANEL)
    root.resizable(False, False)

    host_var = tk.StringVar(value=default_host)
    port_var = tk.StringVar(value=str(default_port))
    color_var = tk.StringVar(value=PLAYER_RED)
    result: list[tuple[str, int, str]] = []

    frame = tk.Frame(root, bg=COLOR_PANEL, padx=24, pady=20)
    frame.pack()

    tk.Label(
        frame,
        text="Connect Four",
        font=("Segoe UI", 16, "bold"),
        bg=COLOR_PANEL,
        fg="#1B2838",
    ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

    tk.Label(
        frame,
        text="Zadaj IP adresu servera a vyber farbu",
        font=("Segoe UI", 10),
        bg=COLOR_PANEL,
        fg="#5C6B7A",
    ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))

    tk.Label(frame, text="IP servera:", bg=COLOR_PANEL, font=("Segoe UI", 10)).grid(
        row=2, column=0, sticky="w", pady=4
    )
    host_entry = ttk.Entry(frame, textvariable=host_var, width=22, font=("Segoe UI", 10))
    host_entry.grid(row=2, column=1, sticky="w", pady=4, padx=(8, 0))

    tk.Label(frame, text="Port:", bg=COLOR_PANEL, font=("Segoe UI", 10)).grid(
        row=3, column=0, sticky="w", pady=4
    )
    port_entry = ttk.Entry(frame, textvariable=port_var, width=22, font=("Segoe UI", 10))
    port_entry.grid(row=3, column=1, sticky="w", pady=4, padx=(8, 0))

    tk.Label(frame, text="Tvoja farba:", bg=COLOR_PANEL, font=("Segoe UI", 10)).grid(
        row=4, column=0, sticky="nw", pady=(8, 4)
    )

    color_frame = tk.Frame(frame, bg=COLOR_PANEL)
    color_frame.grid(row=4, column=1, sticky="w", pady=(8, 4), padx=(8, 0))

    color_options = [
        (PLAYER_RED, "Cervena", COLOR_RED, COLOR_RED_DARK),
        (PLAYER_YELLOW, "Zlta", COLOR_YELLOW, COLOR_YELLOW_DARK),
        (PLAYER_GREEN, "Zelena", COLOR_GREEN, COLOR_GREEN_DARK),
        (PLAYER_PURPLE, "Fialova", COLOR_PURPLE, COLOR_PURPLE_DARK),
        (PLAYER_BLUE, "Modra", COLOR_BLUE, COLOR_BLUE_DARK),
        (PLAYER_ORANGE, "Oranzova", COLOR_ORANGE, COLOR_ORANGE_DARK),
        (PLAYER_CYAN, "Azurova", COLOR_CYAN, COLOR_CYAN_DARK),
        (PREFERRED_ANY, "Prva volna", "#BDC3C7", "#95A5A6"),
    ]

    swatch_size = 28
    swatch_widgets: list[tk.Canvas] = []

    def update_selection(*_args: object) -> None:
        selected = color_var.get()
        for swatch, (value, _label, _fill, _outline) in zip(swatch_widgets, color_options):
            swatch.delete("ring")
            if selected == value:
                swatch.create_oval(
                    1,
                    1,
                    swatch_size - 1,
                    swatch_size - 1,
                    outline="#1B2838",
                    width=2,
                    tags="ring",
                )

    for idx, (value, label, fill, outline) in enumerate(color_options):
        option = tk.Frame(color_frame, bg=COLOR_PANEL)
        row = idx // 4
        col = idx % 4
        option.grid(row=row, column=col, padx=(0, 12 if col < 3 else 0), pady=(4 if row > 0 else 0, 0))

        swatch = tk.Canvas(
            option,
            width=swatch_size,
            height=swatch_size,
            bg=COLOR_PANEL,
            highlightthickness=0,
            cursor="hand2",
        )
        swatch.pack()
        swatch_widgets.append(swatch)
        pad = 3
        disc = swatch.create_oval(
            pad,
            pad,
            swatch_size - pad,
            swatch_size - pad,
            fill=fill,
            outline=outline,
            width=2,
        )

        def on_swatch_click(_event: tk.Event, v: str = value) -> None:
            color_var.set(v)

        swatch.bind("<Button-1>", on_swatch_click)
        swatch.tag_bind(disc, "<Button-1>", on_swatch_click)

        tk.Radiobutton(
            option,
            text=label,
            variable=color_var,
            value=value,
            bg=COLOR_PANEL,
            font=("Segoe UI", 9),
            activebackground=COLOR_PANEL,
        ).pack(pady=(2, 0))

    color_var.trace_add("write", update_selection)

    tk.Label(
        frame,
        text="Lokalne: 127.0.0.1  |  Iny PC: IP servera (napr. 192.168.1.50)",
        font=("Segoe UI", 8),
        bg=COLOR_PANEL,
        fg="#7B8A99",
    ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 16))

    btn_frame = tk.Frame(frame, bg=COLOR_PANEL)
    btn_frame.grid(row=6, column=0, columnspan=2, sticky="e")

    def on_connect() -> None:
        host = host_var.get().strip()
        port_str = port_var.get().strip()
        if not host:
            messagebox.showwarning("Chyba", "Zadaj IP adresu servera.", parent=root)
            return
        try:
            port = int(port_str)
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            messagebox.showwarning("Chyba", "Port musi byt cele cislo 1-65535.", parent=root)
            return
        result.append((host, port, color_var.get()))
        root.destroy()

    def on_cancel() -> None:
        root.destroy()

    ttk.Button(btn_frame, text="Zrusit", command=on_cancel).pack(side="left", padx=(0, 8))
    ttk.Button(btn_frame, text="Pripojit", command=on_connect).pack(side="left")

    root.protocol("WM_DELETE_WINDOW", on_cancel)
    host_entry.focus_set()
    root.bind("<Return>", lambda _: on_connect())
    root.update_idletasks()
    update_selection()
    root.geometry(f"+{(root.winfo_screenwidth() - root.winfo_reqwidth()) // 2}+{(root.winfo_screenheight() - root.winfo_reqheight()) // 2}")
    root.mainloop()

    return result[0] if result else None


class ConnectFourGUI:
    def __init__(self, host: str, port: int, preferred_color: str = PREFERRED_ANY):
        self.host = host
        self.port = port
        self.network = NetworkClient(
            host, port, self.on_network_message, preferred_color=preferred_color
        )

        self.root = tk.Tk()
        self.root.title("Connect Four — 4 v rade")
        self.root.configure(bg=COLOR_PANEL)
        self.root.resizable(False, False)

        self.status_var = tk.StringVar(value="Pripajam sa na server...")
        self.player_var = tk.StringVar(value="")
        self.score_var = tk.StringVar(value="")
        self.cells: list[list[int]] = []
        self.rematch_requested = False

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

        tk.Label(
            header,
            textvariable=self.score_var,
            font=("Segoe UI", 10),
            bg=COLOR_PANEL,
            fg="#5C6B7A",
        ).pack(anchor="w", pady=(2, 0))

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

        self.replay_btn = ttk.Button(
            footer,
            text="Hraj znova",
            command=self.on_replay,
            state="disabled",
        )
        self.replay_btn.pack(anchor="w", pady=(8, 0))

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
        color_map = {
            PLAYER_RED: (COLOR_RED, COLOR_RED_DARK),
            PLAYER_YELLOW: (COLOR_YELLOW, COLOR_YELLOW_DARK),
            PLAYER_GREEN: (COLOR_GREEN, COLOR_GREEN_DARK),
            PLAYER_PURPLE: (COLOR_PURPLE, COLOR_PURPLE_DARK),
            PLAYER_BLUE: (COLOR_BLUE, COLOR_BLUE_DARK),
            PLAYER_ORANGE: (COLOR_ORANGE, COLOR_ORANGE_DARK),
            PLAYER_CYAN: (COLOR_CYAN, COLOR_CYAN_DARK),
        }
        return color_map.get(player, (COLOR_RED, COLOR_RED_DARK))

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

    def _update_scores(self, scores: dict) -> None:
        # scores is a mapping player->int (e.g. {'R': 1, 'Y': 0})
        parts: list[str] = []
        for p, val in scores.items():
            name = COLOR_NAMES.get(p, p)
            parts.append(f"{name}: {val}")
        self.score_var.set("  |  ".join(parts))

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

    def on_replay(self) -> None:
        if self.rematch_requested:
            return
        self.rematch_requested = True
        self.replay_btn.config(state="disabled")
        self.network.send_rematch()
        self.status_var.set("Cakam na suhlas druheho hraca...")

    def _show_game_over(self, winner: str | None) -> None:
        if winner:
            if winner == self.network.player:
                self.status_var.set("Vyhral si!")
            else:
                name = COLOR_NAMES.get(winner, "Neznama farba")
                self.status_var.set(f"Prehral si. Vyhral {name}.")
        else:
            self.status_var.set("Remiza!")
        self.replay_btn.config(state="normal")
        self.rematch_requested = False

    def _start_new_game(self) -> None:
        self.rematch_requested = False
        self.replay_btn.config(state="disabled")
        if self.network.turn == self.network.player:
            self.status_var.set("Nova hra! Si na rade — klikni na stlpec.")
        else:
            name = COLOR_NAMES.get(self.network.turn, "Neznama farba")
            self.status_var.set(f"Nova hra! Caka sa na hraca {name}...")

    def on_network_message(self, msg: dict) -> None:
        self.root.after(0, lambda m=msg: self._handle_message(m))

    def _handle_message(self, msg: dict) -> None:
        msg_type = msg.get("type")

        if msg_type == "DISCONNECT":
            self.status_var.set("Spojenie so serverom bolo ukoncene.")
            messagebox.showwarning("Odpojenie", "Server ukoncil spojenie.")
            self.root.after(500, self.on_close)
            return

        if msg_type == "WELCOME":
            player = msg.get("player")
            label = COLOR_NAMES.get(player, "Neznama farba")
            self.player_var.set(f"Hras ako {label} ({player})")
            self.status_var.set(
                f"{msg.get('message', 'Pripojeny.')} Caka sa na druheho hraca..."
            )
            return

        if msg_type == "STATE":
            if msg.get("board"):
                self._render_board(msg["board"])

            if msg.get("scores"):
                try:
                    self._update_scores(msg.get("scores", {}))
                except Exception:
                    pass

            if msg.get("game_over"):
                self._show_game_over(msg.get("winner"))
            elif "Nova hra" in msg.get("message", ""):
                self._start_new_game()
            elif self.network.turn == self.network.player:
                self.rematch_requested = False
                self.replay_btn.config(state="disabled")
                self.status_var.set("Si na rade — klikni na stlpec.")
            else:
                self.rematch_requested = False
                self.replay_btn.config(state="disabled")
                name = COLOR_NAMES.get(self.network.turn, "Neznama farba")
                self.status_var.set(f"Caka sa na hraca {name}...")
            return

        if msg_type == "REMATCH_STATUS":
            votes = msg.get("votes", 0)
            needed = msg.get("needed", 2)
            if not self.rematch_requested:
                self.replay_btn.config(state="normal")
            self.status_var.set(
                f"Hra skoncila. {votes}/{needed} hracov chce hrat znova — klikni 'Hraj znova'."
            )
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
                f"Server na {self.host}:{self.port} nebezi alebo odmieta spojenie.\n\n"
                "Skontroluj:\n"
                "1. Ci bezi python server.py\n"
                "2. Ci mas spravnu IP (127.0.0.1 = rovnaky PC)\n"
                "3. Ci port nie je obsadeny starym serverom",
            )
            self.root.destroy()
            sys.exit(1)
        except socket.timeout:
            messagebox.showerror(
                "Chyba pripojenia",
                f"Server {self.host}:{self.port} neodpoveda (timeout).\n\n"
                "Skontroluj IP adresu, firewall a ci server bezi.",
            )
            self.root.destroy()
            sys.exit(1)
        except OSError as exc:
            messagebox.showerror(
                "Chyba pripojenia",
                f"Nepodarilo sa pripojit na {self.host}:{self.port}.\n\n{exc}",
            )
            self.root.destroy()
            sys.exit(1)

        self.root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Connect Four GUI klient")
    parser.add_argument("--host", default="127.0.0.1", help="Predvolena IP servera")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Predvoleny port")
    args = parser.parse_args()

    address = ask_server_address(args.host, args.port)
    if address is None:
        sys.exit(0)

    host, port, preferred_color = address
    ConnectFourGUI(host, port, preferred_color).run()


if __name__ == "__main__":
    main()

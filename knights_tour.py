#!/usr/bin/env python3
"""
Tugas Praktikum - The Knight's Tour (Python 3)
Mendukung Open Tour, Closed Tour, papan N x N fleksibel,
GUI interaktif (Tkinter), menu CLI interaktif, serta ekspor SVG/HTML/TXT.
100% Python Standard Library (tanpa dependensi eksternal).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

DR: tuple[int, ...] = (-2, -1, 1, 2, 2, 1, -1, -2)
DC: tuple[int, ...] = (1, 2, 2, 1, -1, -2, -2, -1)


class TourType(Enum):
    OPEN = "Open Tour"
    CLOSED = "Closed Tour"


@dataclass
class TourResult:
    found: bool = False
    tour_type: TourType = TourType.OPEN
    board_size: int = 8
    start: tuple[int, int] = (0, 0)
    board: list[list[int]] = field(default_factory=list)
    path: list[tuple[int, int]] = field(default_factory=list)
    backtracks: int = 0
    nodes_visited: int = 0
    elapsed_ms: float = 0.0
    message: str = ""


def to_chess_notation(pos: tuple[int, int], n: int) -> str:
    """Konversi koordinat (baris, kolom) 0-based ke notasi catur (mis. a1..h8)."""
    r, c = pos
    if n <= 26 and 0 <= r < n and 0 <= c < n:
        file_char = chr(ord("a") + c)
        rank_num = n - r
        return f"{file_char}{rank_num}"
    return f"({r},{c})"


def parse_position(text: str, n: int) -> Optional[tuple[int, int]]:
    """
    Parse input posisi:
    - Notasi catur: 'a1', 'e4', 'h8' (case-insensitive)
    - Koordinat 0-based: 'r c' atau 'r,c'
    """
    s = text.strip()
    if not s or n <= 0:
        return None

    # Notasi catur (kolom huruf + baris angka 1..N)
    if n <= 26 and s[0].isalpha():
        col = ord(s[0].lower()) - ord("a")
        if col < 0 or col >= n:
            return None
        num_part = s[1:].strip()
        if not num_part.isdigit():
            return None
        rank = int(num_part)
        if 1 <= rank <= n:
            return (n - rank, col)
        return None

    # Format "r c" atau "r,c"
    parts = s.replace(",", " ").split()
    if len(parts) == 2:
        try:
            r = int(parts[0])
            c = int(parts[1])
            if 0 <= r < n and 0 <= c < n:
                return (r, c)
        except ValueError:
            return None
    return None


class KnightTourSolver:
    """
    Solver Knight's Tour menggunakan algoritma hibrida:
    Warnsdorff's Rule + Tie-Breaking Adaptif + Dead-End Lookahead Pruning
    + Closed-Tour Pruning + Backtracking.
    """

    @staticmethod
    def in_bounds(r: int, c: int, n: int) -> bool:
        return 0 <= r < n and 0 <= c < n

    @staticmethod
    def is_knight_move(a: tuple[int, int], b: tuple[int, int]) -> bool:
        dr = abs(a[0] - b[0])
        dc = abs(a[1] - b[1])
        return (dr == 1 and dc == 2) or (dr == 2 and dc == 1)

    @classmethod
    def verify_tour(cls, res: TourResult) -> tuple[bool, str]:
        """Memverifikasi secara independen kebenaran seluruh lintasan tour."""
        n = res.board_size
        if n <= 0:
            return False, "Ukuran papan tidak valid."
        total = n * n
        if len(res.path) != total:
            return False, "Panjang rute tidak sama dengan N*N."
        if len(res.board) != n:
            return False, "Dimensi baris papan tidak sesuai."
        if res.path[0] != res.start:
            return False, "Kotak awal rute tidak sesuai posisi start."

        seen = [[False] * n for _ in range(n)]
        for i, pos in enumerate(res.path):
            r, c = pos
            if not cls.in_bounds(r, c, n):
                return False, "Terdapat koordinat di luar papan."
            if seen[r][c]:
                return False, "Terdapat kotak yang dikunjungi lebih dari satu kali."
            seen[r][c] = True
            if len(res.board[r]) != n or res.board[r][c] != i:
                return False, "Matriks papan tidak sinkron dengan urutan rute."
            if i > 0 and not cls.is_knight_move(res.path[i - 1], pos):
                return False, "Ditemukan langkah yang bukan gerakan huruf L kuda."

        if res.tour_type == TourType.CLOSED and total > 1:
            if not cls.is_knight_move(res.path[-1], res.path[0]):
                return False, "Closed Tour tidak valid: kotak akhir bukan attacking square dari start."

        suffix = ", kembali ke awal valid)." if res.tour_type == TourType.CLOSED else ")."
        return True, f"VALID (semua {total} kotak dikunjungi tepat 1 kali{suffix}"

    def solve(self, n: int, start: tuple[int, int], tour_type: TourType) -> TourResult:
        res = TourResult(tour_type=tour_type, board_size=n, start=start)
        t0 = time.perf_counter()

        if n < 1:
            res.message = "Ukuran papan harus minimal 1x1."
            return res
        if not self.in_bounds(start[0], start[1], n):
            res.message = "Posisi awal berada di luar batas papan."
            return res

        if n == 1:
            if tour_type == TourType.OPEN:
                res.found = True
                res.board = [[0]]
                res.path = [start]
                res.message = "Solusi Open Tour pada papan 1x1 ditemukan."
            else:
                res.found = False
                res.message = "Closed Tour mustahil pada papan 1x1 karena tidak ada langkah kembali."
            res.elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return res

        if n in (2, 3, 4):
            res.found = False
            res.message = (
                f"Secara matematis (Teorema Schwenk), papan {n}x{n} tidak memiliki "
                f"solusi Open maupun Closed Knight's Tour."
            )
            res.elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return res

        if tour_type == TourType.CLOSED and n % 2 == 1:
            res.found = False
            res.message = (
                f"Secara matematis, Closed Tour MUSTAHIL pada papan ganjil ({n}x{n}). "
                f"Setiap langkah kuda mengubah warna kotak (hitam <-> putih), "
                f"sehingga siklus tertutup memerlukan jumlah kotak genap."
            )
            res.elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return res

        needed_limit = max(2000, n * n + 200)
        if sys.getrecursionlimit() < needed_limit:
            sys.setrecursionlimit(needed_limit)

        tie_modes = (0, 1, 2, 3)
        node_budgets = (100_000, 250_000, 250_000, 250_000)

        total_backtracks = 0
        total_nodes = 0

        for tie_mode, budget in zip(tie_modes, node_budgets):
            self._init_state(n, start, tour_type)
            if self._dfs(0, start[0], start[1], tie_mode, budget):
                total_backtracks += self._backtracks
                total_nodes += self._nodes_visited

                res.found = True
                res.board = [row[:] for row in self._board]
                res.path = list(self._path)
                res.backtracks = total_backtracks
                res.nodes_visited = total_nodes
                res.elapsed_ms = (time.perf_counter() - t0) * 1000.0

                ok, verify_msg = self.verify_tour(res)
                if ok:
                    res.message = f"Rute {tour_type.value} berhasil ditemukan dan terverifikasi."
                else:
                    res.found = False
                    res.message = f"Kesalahan verifikasi internal: {verify_msg}"
                return res

            total_backtracks += self._backtracks
            total_nodes += self._nodes_visited

        res.found = False
        res.backtracks = total_backtracks
        res.nodes_visited = total_nodes
        res.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        res.message = "Batas pencarian tercapai sebelum rute ditemukan untuk posisi awal ini."
        return res

    def _init_state(self, n: int, start: tuple[int, int], tour_type: TourType) -> None:
        self._n = n
        self._total = n * n
        self._start = start
        self._tour_type = tour_type
        self._board = [[-1] * n for _ in range(n)]
        self._deg = [[0] * n for _ in range(n)]
        self._path = [(0, 0)] * self._total
        self._backtracks = 0
        self._nodes_visited = 0

        for r in range(n):
            for c in range(n):
                cnt = 0
                for k in range(8):
                    nr = r + DR[k]
                    nc = c + DC[k]
                    if 0 <= nr < n and 0 <= nc < n:
                        cnt += 1
                self._deg[r][c] = cnt

        self._start_unvisited_neighbors = self._deg[start[0]][start[1]]
        self._visit(start[0], start[1], 0)

    def _visit(self, r: int, c: int, step: int) -> None:
        n = self._n
        self._board[r][c] = step
        self._path[step] = (r, c)
        for k in range(8):
            nr = r + DR[k]
            nc = c + DC[k]
            if 0 <= nr < n and 0 <= nc < n:
                self._deg[nr][nc] -= 1
        if self.is_knight_move((r, c), self._start):
            self._start_unvisited_neighbors -= 1

    def _unvisit(self, r: int, c: int) -> None:
        n = self._n
        self._board[r][c] = -1
        for k in range(8):
            nr = r + DR[k]
            nc = c + DC[k]
            if 0 <= nr < n and 0 <= nc < n:
                self._deg[nr][nc] += 1
        if self.is_knight_move((r, c), self._start):
            self._start_unvisited_neighbors += 1

    def _has_forced_dead_end(self, r: int, c: int, next_step: int) -> bool:
        if next_step >= self._total - 2:
            return False
        n = self._n
        board = self._board
        deg = self._deg
        for k in range(8):
            nr = r + DR[k]
            nc = c + DC[k]
            if 0 <= nr < n and 0 <= nc < n and board[nr][nc] == -1:
                if deg[nr][nc] == 0:
                    return True
        return False

    def _tie_score(self, r: int, c: int, tie_mode: int) -> float:
        center = (self._n - 1) / 2.0
        d_center = (r - center) ** 2 + (c - center) ** 2
        if tie_mode == 1:
            sr, sc = self._start
            return -float((r - sr) ** 2 + (c - sc) ** 2)
        if tie_mode == 2:
            return d_center
        return -d_center

    def _dfs(self, step: int, curr_r: int, curr_c: int, tie_mode: int, node_limit: int) -> bool:
        self._nodes_visited += 1
        total = self._total
        if step == total - 1:
            if self._tour_type == TourType.OPEN:
                return True
            return self.is_knight_move((curr_r, curr_c), self._start)

        if self._nodes_visited > node_limit:
            return False

        if self._tour_type == TourType.CLOSED and self._start_unvisited_neighbors == 0:
            return False

        n = self._n
        board = self._board
        deg = self._deg
        cands: list[tuple[int, float, int, int, int]] = []

        for k in range(8):
            nr = curr_r + DR[k]
            nc = curr_c + DC[k]
            if not (0 <= nr < n and 0 <= nc < n) or board[nr][nc] != -1:
                continue
            if step < total - 2 and deg[nr][nc] == 0:
                continue
            if (
                self._tour_type == TourType.CLOSED
                and step < total - 2
                and self._start_unvisited_neighbors == 1
                and self.is_knight_move((nr, nc), self._start)
            ):
                continue

            move_key = -k if tie_mode == 3 else k
            cands.append((deg[nr][nc], self._tie_score(nr, nc, tie_mode), move_key, nr, nc))

        if not cands:
            return False

        cands.sort(key=lambda item: (item[0], item[1], item[2]))

        for _, _, _, nr, nc in cands:
            self._visit(nr, nc, step + 1)
            if not self._has_forced_dead_end(nr, nc, step + 1):
                if self._dfs(step + 1, nr, nc, tie_mode, node_limit):
                    return True
            self._unvisit(nr, nc)
            self._backtracks += 1

        return False


def format_board_terminal(res: TourResult) -> str:
    n = res.board_size
    max_num = n * n
    digits = len(str(max_num))
    cell_width = max(3, digits + 1)

    lines: list[str] = [
        f"\nMatriks Nomor Langkah (01 = Awal {to_chess_notation(res.start, n)}, "
        f"{max_num:0{digits}d} = Akhir {to_chess_notation(res.path[-1], n)}):"
    ]

    if n <= 26:
        header = ["    "]
        for c in range(n):
            ch = chr(ord("a") + c)
            left_pad = (cell_width - 1) // 2 + 1
            right_pad = cell_width - left_pad + 1
            header.append((" " * left_pad) + ch + (" " * right_pad))
        header_line = "".join(header)
        lines.append(header_line)
    else:
        header_line = ""

    border = "   +" + ("-" * (cell_width + 1) + "+") * n
    lines.append(border)
    for r in range(n):
        rank = n - r
        row_cells = [f"{rank:2d} |"]
        for c in range(n):
            val = res.board[r][c] + 1
            row_cells.append(f"{val:0{cell_width}d} |")
        row_cells.append(f" {rank}")
        lines.append("".join(row_cells))
        lines.append(border)

    if header_line:
        lines.append(header_line)
    return "\n".join(lines)


def format_route_list(res: TourResult) -> str:
    n = res.board_size
    parts: list[str] = ["\nUrutan Rute Perjalanan:"]
    line_items: list[str] = []
    for idx, pos in enumerate(res.path):
        token = f"{idx + 1:02d}:{to_chess_notation(pos, n)}"
        line_items.append(token)
        if len(line_items) == 8 or idx == len(res.path) - 1:
            sep = " -> "
            joined = sep.join(line_items)
            if idx < len(res.path) - 1:
                joined += " ->"
            elif res.tour_type == TourType.CLOSED and res.path:
                joined += f" -> [Kembali ke 01:{to_chess_notation(res.path[0], n)}]"
            parts.append(joined)
            line_items.clear()
    return "\n".join(parts)


def format_summary_stats(res: TourResult) -> str:
    ok, verify_msg = KnightTourSolver.verify_tour(res)
    n = res.board_size
    lines = [
        "\n--- Ringkasan Eksekusi ---",
        f"Mode         : {res.tour_type.value}",
        f"Ukuran Papan : {n} x {n}",
        f"Kotak Awal   : {to_chess_notation(res.start, n)} (baris={res.start[0]}, kolom={res.start[1]})",
    ]
    if res.path:
        end_p = res.path[-1]
        is_atk = KnightTourSolver.is_knight_move(end_p, res.start)
        lines.append(f"Kotak Akhir  : {to_chess_notation(end_p, n)} (baris={end_p[0]}, kolom={end_p[1]})")
        lines.append(f"Attacking Sq : {'Ya (1 langkah kuda ke start)' if is_atk else 'Tidak'}")
    lines.extend(
        [
            f"Verifikasi   : {verify_msg if ok else 'GAGAL - ' + verify_msg}",
            f"Backtrack    : {res.backtracks}",
            f"Node Dicek   : {res.nodes_visited}",
            f"Waktu Proses : {res.elapsed_ms:.3f} ms",
        ]
    )
    return "\n".join(lines)


def build_svg_content(res: TourResult) -> str:
    n = res.board_size
    cell = 64.0
    pad_left, pad_top, pad_right, pad_bottom = 56.0, 76.0, 36.0, 68.0
    board_px = n * cell
    width = pad_left + board_px + pad_right
    height = pad_top + board_px + pad_bottom

    def cx(p: tuple[int, int]) -> float:
        return pad_left + (p[1] + 0.5) * cell

    def cy(p: tuple[int, int]) -> float:
        return pad_top + (p[0] + 0.5) * cell

    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.2f} {height:.2f}" '
        f'width="{int(width)}" height="{int(height)}">',
        "  <defs>",
        '    <marker id="arrowEnd" markerWidth="10" markerHeight="10" refX="8" refY="3.5" '
        'orient="auto" markerUnits="strokeWidth">',
        '      <polygon points="0 0, 9 3.5, 0 7" fill="#111827" />',
        "    </marker>",
        '    <marker id="arrowReturn" markerWidth="10" markerHeight="10" refX="8" refY="3.5" '
        'orient="auto" markerUnits="strokeWidth">',
        '      <polygon points="0 0, 9 3.5, 0 7" fill="#dc2626" />',
        "    </marker>",
        "  </defs>",
        '  <rect width="100%" height="100%" fill="#ffffff" />',
        f'  <text x="{width / 2.0:.2f}" y="30" text-anchor="middle" '
        f'font-family="Segoe UI, Arial, sans-serif" font-size="18" font-weight="700" fill="#111827">'
        f"The Knight's Tour ({n}x{n}) - {res.tour_type.value}</text>",
        f'  <text x="{width / 2.0:.2f}" y="52" text-anchor="middle" '
        f'font-family="Segoe UI, Arial, sans-serif" font-size="12.5" fill="#4b5563">'
        f"Awal: {to_chess_notation(res.start, n)}  |  "
        f"Akhir: {to_chess_notation(res.path[-1], n)}  |  "
        f"Total Langkah: {len(res.path)}</text>",
    ]

    for r in range(n):
        for c in range(n):
            fill = "#f8fafc" if (r + c) % 2 == 1 else "#ffffff"
            svg.append(
                f'  <rect x="{pad_left + c * cell:.2f}" y="{pad_top + r * cell:.2f}" '
                f'width="{cell:.2f}" height="{cell:.2f}" fill="{fill}" stroke="#cbd5e1" stroke-width="1" />'
            )

    svg.append(
        f'  <rect x="{pad_left:.2f}" y="{pad_top:.2f}" width="{board_px:.2f}" '
        f'height="{board_px:.2f}" fill="none" stroke="#64748b" stroke-width="2" />'
    )

    if n <= 26:
        for c in range(n):
            svg.append(
                f'  <text x="{pad_left + (c + 0.5) * cell:.2f}" y="{pad_top + board_px + 18:.2f}" '
                f'text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" '
                f'fill="#475569">{chr(ord("a") + c)}</text>'
            )
        for r in range(n):
            svg.append(
                f'  <text x="{pad_left - 14:.2f}" y="{pad_top + (r + 0.5) * cell + 4:.2f}" '
                f'text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="12" '
                f'fill="#475569">{n - r}</text>'
            )

    if len(res.path) >= 2:
        pts = " ".join(f"{cx(p):.2f},{cy(p):.2f}" for p in res.path[:-1])
        svg.append(
            f'  <polyline fill="none" stroke="#111827" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round" points="{pts}" />'
        )
        p1, p2 = res.path[-2], res.path[-1]
        x1, y1, x2, y2 = cx(p1), cy(p1), cx(p2), cy(p2)
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        tx = x2 - ((x2 - x1) / length) * 6.0
        ty = y2 - ((y2 - y1) / length) * 6.0
        svg.append(
            f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{tx:.2f}" y2="{ty:.2f}" '
            f'stroke="#111827" stroke-width="2.2" marker-end="url(#arrowEnd)" />'
        )

    if res.tour_type == TourType.CLOSED and len(res.path) >= 2:
        p1, p2 = res.path[-1], res.path[0]
        x1, y1, x2, y2 = cx(p1), cy(p1), cx(p2), cy(p2)
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        tx = x2 - ((x2 - x1) / length) * 9.0
        ty = y2 - ((y2 - y1) / length) * 9.0
        svg.append(
            f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{tx:.2f}" y2="{ty:.2f}" '
            f'stroke="#dc2626" stroke-width="2.0" stroke-dasharray="6,4" '
            f'marker-end="url(#arrowReturn)" />'
        )

    if res.path:
        svg.append(
            f'  <circle cx="{cx(res.path[0]):.2f}" cy="{cy(res.path[0]):.2f}" r="5.5" fill="#111827" />'
        )

    leg_y = height - 18.0
    svg.append(f'  <circle cx="{pad_left:.2f}" cy="{leg_y - 4:.2f}" r="4.5" fill="#111827" />')
    svg.append(
        f'  <text x="{pad_left + 10:.2f}" y="{leg_y:.2f}" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="11.5" fill="#334155">Titik Awal ({to_chess_notation(res.start, n)})</text>'
    )
    svg.append(
        f'  <text x="{pad_left + 145:.2f}" y="{leg_y:.2f}" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="11.5" fill="#334155">Panah Hitam: Akhir Rute ({to_chess_notation(res.path[-1], n)})</text>'
    )
    if res.tour_type == TourType.CLOSED:
        svg.append(
            f'  <text x="{pad_left + 345:.2f}" y="{leg_y:.2f}" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="11.5" fill="#dc2626">Putus-putus Merah: Kembali ke Awal</text>'
        )

    svg.append("</svg>")
    return "\n".join(svg) + "\n"


def export_svg(res: TourResult, filepath: str | Path) -> bool:
    if not res.found or not res.path:
        return False
    Path(filepath).write_text(build_svg_content(res), encoding="utf-8")
    return True


def export_text_report(res: TourResult, filepath: str | Path) -> bool:
    if not res.found or not res.path:
        return False
    content = "\n".join(
        [
            "====================================================",
            f"  TUGAS PRAKTIKUM - THE KNIGHT'S TOUR ({res.tour_type.value})",
            "====================================================",
            format_summary_stats(res),
            format_board_terminal(res),
            format_route_list(res),
            "",
        ]
    )
    Path(filepath).write_text(content, encoding="utf-8")
    return True


def export_html(res: TourResult, filepath: str | Path) -> bool:
    if not res.found or not res.path:
        return False
    n = res.board_size
    path_data = [{"r": r, "c": c, "sq": to_chess_notation((r, c), n)} for r, c in res.path]
    path_json = json.dumps(path_data)
    _, verify_msg = KnightTourSolver.verify_tour(res)
    is_closed_js = "true" if res.tour_type == TourType.CLOSED else "false"

    html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Knight's Tour - Visualisasi Interaktif (Python)</title>
<style>
  :root {{
    --bg: #f1f5f9;
    --card: #ffffff;
    --ink: #0f172a;
    --muted: #475569;
    --accent: #2563eb;
    --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 24px;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--ink);
  }}
  .container {{
    max-width: 1120px;
    margin: 0 auto;
    display: grid;
    grid-template-columns: minmax(340px, 1.2fr) minmax(300px, 0.9fr);
    gap: 20px;
    align-items: start;
  }}
  @media (max-width: 860px) {{
    .container {{ grid-template-columns: 1fr; }}
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 20px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
  }}
  h1 {{ margin: 0 0 6px; font-size: 1.35rem; }}
  .subtitle {{ margin: 0 0 16px; color: var(--muted); font-size: 0.92rem; }}
  .controls {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
    align-items: center;
  }}
  button {{
    border: 1px solid var(--border);
    background: #fff;
    color: var(--ink);
    padding: 7px 12px;
    border-radius: 8px;
    cursor: pointer;
    font-weight: 600;
    font-size: 0.85rem;
  }}
  button:hover {{ background: #f8fafc; }}
  button.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  button.primary:hover {{ background: #1d4ed8; }}
  button.active-tab {{ background: #0f172a; color: #fff; border-color: #0f172a; }}
  .slider-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 14px;
    font-size: 0.88rem;
    color: var(--muted);
  }}
  .slider-row input[type="range"] {{ flex: 1; }}
  svg {{ width: 100%; height: auto; display: block; border-radius: 8px; }}
  .stat-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-bottom: 16px;
  }}
  .stat {{
    background: #f8fafc;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
  }}
  .stat-label {{ font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
  .stat-value {{ font-size: 1rem; font-weight: 700; margin-top: 2px; }}
  .badge-ok {{
    display: inline-block;
    padding: 4px 10px;
    border-radius: 999px;
    background: #dcfce7;
    color: #166534;
    font-size: 0.82rem;
    font-weight: 600;
    margin-bottom: 12px;
  }}
  .route-box {{
    max-height: 300px;
    overflow-y: auto;
    background: #f8fafc;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    font-family: Consolas, monospace;
    font-size: 0.84rem;
    line-height: 1.55;
  }}
  .step-chip {{
    display: inline-block;
    padding: 1px 6px;
    margin: 2px;
    border-radius: 5px;
    cursor: pointer;
    border: 1px solid transparent;
  }}
  .step-chip:hover {{ background: #e2e8f0; }}
  .step-chip.current {{
    background: #dbeafe;
    border-color: #2563eb;
    color: #1e40af;
    font-weight: 700;
  }}
</style>
</head>
<body>
<div class="container">
  <div class="card">
    <h1>Visualisasi Rute Knight's Tour</h1>
    <p class="subtitle">Mode: <strong>{res.tour_type.value}</strong> &middot; Papan <strong>{n}x{n}</strong> &middot; Awal <strong>{to_chess_notation(res.start, n)}</strong></p>

    <div class="controls">
      <button id="btnDiagram" class="active-tab" onclick="setStyle('diagram')">Gaya Diagram Soal (Garis)</button>
      <button id="btnChess" onclick="setStyle('chess')">Papan Catur + Angka</button>
      <button onclick="downloadSVG()">Unduh SVG</button>
    </div>

    <div class="controls">
      <button class="primary" id="btnPlay" onclick="togglePlay()">Play</button>
      <button onclick="stepTo(currentStep - 1)">Prev</button>
      <button onclick="stepTo(currentStep + 1)">Next</button>
      <button onclick="stepTo(1)">Awal</button>
      <button onclick="stepTo(PATH.length)">Semua</button>
      <label style="font-size:0.84rem;color:#475569;margin-left:auto;">
        Kecepatan
        <select id="speedSelect" onchange="updateSpeed()">
          <option value="350">Lambat</option>
          <option value="140" selected>Sedang</option>
          <option value="45">Cepat</option>
        </select>
      </label>
    </div>

    <div class="slider-row">
      <span>Langkah: <strong id="stepLabel">{len(res.path)} / {len(res.path)}</strong></span>
      <input type="range" id="stepSlider" min="1" max="{len(res.path)}" value="{len(res.path)}" oninput="stepTo(parseInt(this.value,10))">
    </div>

    <svg id="tourSvg" xmlns="http://www.w3.org/2000/svg"></svg>
  </div>

  <div class="card">
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Statistik &amp; Verifikasi</h2>
    <div class="badge-ok">{verify_msg}</div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-label">Mode Tour</div><div class="stat-value">{res.tour_type.value}</div></div>
      <div class="stat"><div class="stat-label">Ukuran Papan</div><div class="stat-value">{n} x {n}</div></div>
      <div class="stat"><div class="stat-label">Kotak Awal</div><div class="stat-value">{to_chess_notation(res.start, n)}</div></div>
      <div class="stat"><div class="stat-label">Kotak Akhir</div><div class="stat-value">{to_chess_notation(res.path[-1], n)}</div></div>
      <div class="stat"><div class="stat-label">Backtrack</div><div class="stat-value">{res.backtracks}</div></div>
      <div class="stat"><div class="stat-label">Waktu Proses</div><div class="stat-value">{res.elapsed_ms:.3f} ms</div></div>
    </div>
    <h3 style="margin:0 0 8px;font-size:0.95rem;">Urutan Langkah (Klik untuk lompat)</h3>
    <div class="route-box" id="routeBox"></div>
  </div>
</div>

<script>
const N = {n};
const IS_CLOSED = {is_closed_js};
const PATH = {path_json};

let currentStep = PATH.length;
let viewStyle = 'diagram';
let timer = null;
let delayMs = 140;

function setStyle(style) {{
  viewStyle = style;
  document.getElementById('btnDiagram').classList.toggle('active-tab', style === 'diagram');
  document.getElementById('btnChess').classList.toggle('active-tab', style === 'chess');
  render();
}}

function updateSpeed() {{
  delayMs = parseInt(document.getElementById('speedSelect').value, 10);
  if (timer) {{
    clearInterval(timer);
    timer = setInterval(tick, delayMs);
  }}
}}

function tick() {{
  if (currentStep >= PATH.length) {{
    togglePlay();
    return;
  }}
  stepTo(currentStep + 1);
}}

function togglePlay() {{
  const btn = document.getElementById('btnPlay');
  if (timer) {{
    clearInterval(timer);
    timer = null;
    btn.textContent = 'Play';
  }} else {{
    if (currentStep >= PATH.length) currentStep = 1;
    btn.textContent = 'Pause';
    timer = setInterval(tick, delayMs);
    render();
  }}
}}

function stepTo(s) {{
  currentStep = Math.max(1, Math.min(PATH.length, s));
  document.getElementById('stepSlider').value = currentStep;
  document.getElementById('stepLabel').textContent = currentStep + ' / ' + PATH.length;
  render();
}}

function buildRouteChips() {{
  const box = document.getElementById('routeBox');
  box.innerHTML = PATH.map((p, idx) =>
    `<span class="step-chip" id="chip-${{idx + 1}}" onclick="stepTo(${{idx + 1}})">${{String(idx + 1).padStart(2, '0')}}:${{p.sq}}</span>`
  ).join(' ') + (IS_CLOSED ? ` <span class="step-chip" style="color:#dc2626;font-weight:700;">&rarr; ${{PATH[0].sq}}</span>` : '');
}}

function render() {{
  const svg = document.getElementById('tourSvg');
  const cell = 64;
  const padL = 42, padT = 26, padR = 24, padB = 34;
  const boardPx = N * cell;
  const W = padL + boardPx + padR;
  const H = padT + boardPx + padB;
  svg.setAttribute('viewBox', `0 0 ${{W}} ${{H}}`);

  const cx = p => padL + (p.c + 0.5) * cell;
  const cy = p => padT + (p.r + 0.5) * cell;

  let out = [];
  out.push(`<defs>
    <marker id="arrEnd" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto" markerUnits="strokeWidth">
      <polygon points="0 0, 9 3.5, 0 7" fill="#111827" />
    </marker>
    <marker id="arrRet" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto" markerUnits="strokeWidth">
      <polygon points="0 0, 9 3.5, 0 7" fill="#dc2626" />
    </marker>
  </defs>`);
  out.push(`<rect width="${{W}}" height="${{H}}" fill="#ffffff" />`);

  const visitedMap = Array.from({{length: N}}, () => Array(N).fill(0));
  for (let i = 0; i < currentStep; i++) {{
    visitedMap[PATH[i].r][PATH[i].c] = i + 1;
  }}

  for (let r = 0; r < N; r++) {{
    for (let c = 0; c < N; c++) {{
      const isDark = (r + c) % 2 === 1;
      const fill = (viewStyle === 'diagram')
        ? (isDark ? '#f8fafc' : '#ffffff')
        : (isDark ? '#b58863' : '#f0d9b5');
      const x = padL + c * cell;
      const y = padT + r * cell;
      out.push(`<rect x="${{x}}" y="${{y}}" width="${{cell}}" height="${{cell}}" fill="${{fill}}" stroke="#cbd5e1" stroke-width="1" />`);

      if (viewStyle === 'chess' && visitedMap[r][c] > 0) {{
        const num = visitedMap[r][c];
        const isStart = (num === 1);
        const isCurr = (num === currentStep);
        const badgeFill = isCurr ? 'rgba(37,99,235,0.88)' : (isStart ? 'rgba(22,163,74,0.85)' : 'rgba(15,23,42,0.55)');
        out.push(`<circle cx="${{x + cell/2}}" cy="${{y + cell/2}}" r="16" fill="${{badgeFill}}" />`);
        out.push(`<text x="${{x + cell/2}}" y="${{y + cell/2 + 5}}" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="13" font-weight="700" fill="#fff">${{num}}</text>`);
      }}
    }}
  }}

  out.push(`<rect x="${{padL}}" y="${{padT}}" width="${{boardPx}}" height="${{boardPx}}" fill="none" stroke="#64748b" stroke-width="2" />`);

  if (N <= 26) {{
    for (let c = 0; c < N; c++) {{
      out.push(`<text x="${{padL + (c + 0.5)*cell}}" y="${{padT + boardPx + 20}}" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="12" fill="#475569">${{String.fromCharCode(97 + c)}}</text>`);
    }}
    for (let r = 0; r < N; r++) {{
      out.push(`<text x="${{padL - 12}}" y="${{padT + (r + 0.5)*cell + 4}}" text-anchor="end" font-family="Segoe UI, sans-serif" font-size="12" fill="#475569">${{N - r}}</text>`);
    }}
  }}

  const lineOpacity = (viewStyle === 'chess') ? '0.45' : '1.0';
  if (currentStep >= 2) {{
    let pts = [];
    for (let i = 0; i < currentStep - 1; i++) {{
      pts.push(`${{cx(PATH[i])}},${{cy(PATH[i])}}`);
    }}
    if (pts.length >= 2) {{
      out.push(`<polyline fill="none" stroke="#111827" stroke-opacity="${{lineOpacity}}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" points="${{pts.join(' ')}}" />`);
    }}
    const p1 = PATH[currentStep - 2];
    const p2 = PATH[currentStep - 1];
    const x1 = cx(p1), y1 = cy(p1), x2 = cx(p2), y2 = cy(p2);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const tx = x2 - ((x2 - x1) / len) * 6;
    const ty = y2 - ((y2 - y1) / len) * 6;
    out.push(`<line x1="${{x1}}" y1="${{y1}}" x2="${{tx}}" y2="${{ty}}" stroke="#111827" stroke-opacity="${{lineOpacity}}" stroke-width="2.2" marker-end="url(#arrEnd)" />`);
  }}

  if (IS_CLOSED && currentStep === PATH.length && PATH.length >= 2) {{
    const p1 = PATH[PATH.length - 1], p2 = PATH[0];
    const x1 = cx(p1), y1 = cy(p1), x2 = cx(p2), y2 = cy(p2);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const tx = x2 - ((x2 - x1) / len) * 9;
    const ty = y2 - ((y2 - y1) / len) * 9;
    out.push(`<line x1="${{x1}}" y1="${{y1}}" x2="${{tx}}" y2="${{ty}}" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="6,4" marker-end="url(#arrRet)" />`);
  }}

  out.push(`<circle cx="${{cx(PATH[0])}}" cy="${{cy(PATH[0])}}" r="5.5" fill="#111827" />`);

  if (currentStep < PATH.length) {{
    const curr = PATH[currentStep - 1];
    out.push(`<text x="${{cx(curr)}}" y="${{cy(curr) + 8}}" text-anchor="middle" font-size="24" fill="#2563eb">&#9822;</text>`);
  }}

  svg.innerHTML = out.join('\\n');

  document.querySelectorAll('.step-chip.current').forEach(el => el.classList.remove('current'));
  const activeChip = document.getElementById(`chip-${{currentStep}}`);
  if (activeChip) activeChip.classList.add('current');
}}

function downloadSVG() {{
  const svgEl = document.getElementById('tourSvg');
  const serializer = new XMLSerializer();
  const src = serializer.serializeToString(svgEl);
  const blob = new Blob([src], {{type: 'image/svg+xml;charset=utf-8'}});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `knights_tour_${{N}}x${{N}}.svg`;
  a.click();
  URL.revokeObjectURL(url);
}}

buildRouteChips();
render();
</script>
</body>
</html>
"""
    Path(filepath).write_text(html, encoding="utf-8")
    return True


def make_default_prefix(res: TourResult) -> str:
    mode_str = "open" if res.tour_type == TourType.OPEN else "closed"
    return f"rute_{mode_str}_{res.board_size}x{res.board_size}_{to_chess_notation(res.start, res.board_size)}"


def export_all_formats(res: TourResult, prefix: str) -> tuple[bool, bool, bool]:
    svg_file = f"{prefix}.svg"
    html_file = f"{prefix}.html"
    txt_file = f"{prefix}.txt"
    ok_svg = export_svg(res, svg_file)
    ok_html = export_html(res, html_file)
    ok_txt = export_text_report(res, txt_file)
    print("\nHasil Ekspor File:")
    print(f"  - Diagram Rute (SVG)       : {svg_file if ok_svg else 'GAGAL'}")
    print(f"  - Visual Interaktif (HTML) : {html_file if ok_html else 'GAGAL'}")
    print(f"  - Laporan Teks (TXT)       : {txt_file if ok_txt else 'GAGAL'}")
    return ok_svg, ok_html, ok_txt


@dataclass
class BenchmarkStats:
    total_squares: int = 0
    solvable_expected: int = 0
    passed: int = 0
    min_ms: float = 0.0
    avg_ms: float = 0.0
    max_ms: float = 0.0
    max_backtracks: int = 0


def run_benchmark_for_type(n: int, tour_type: TourType) -> BenchmarkStats:
    solver = KnightTourSolver()
    total_sq = n * n
    expect_solvable = not ((2 <= n <= 4) or (tour_type == TourType.CLOSED and n % 2 == 1) or (n == 1 and tour_type == TourType.CLOSED))
    stats = BenchmarkStats(
        total_squares=total_sq,
        solvable_expected=total_sq if expect_solvable else 0,
        min_ms=float("inf"),
    )

    sum_ms = 0.0
    for r in range(n):
        for c in range(n):
            res = solver.solve(n, (r, c), tour_type)
            ok, _ = KnightTourSolver.verify_tour(res) if res.found else (False, "")
            if ok:
                stats.passed += 1
            stats.min_ms = min(stats.min_ms, res.elapsed_ms)
            stats.max_ms = max(stats.max_ms, res.elapsed_ms)
            sum_ms += res.elapsed_ms
            stats.max_backtracks = max(stats.max_backtracks, res.backtracks)

    if total_sq > 0:
        stats.avg_ms = sum_ms / total_sq
    else:
        stats.min_ms = 0.0
    return stats


def format_benchmark_table(n: int) -> tuple[str, BenchmarkStats, BenchmarkStats]:
    open_s = run_benchmark_for_type(n, TourType.OPEN)
    closed_s = run_benchmark_for_type(n, TourType.CLOSED)

    def fmt_row(label: str, s: BenchmarkStats) -> str:
        return (
            f"{label:<13} | Valid: {s.passed:3d}/{s.total_squares:<3d} "
            f"(Target: {s.solvable_expected:3d}) | Min: {s.min_ms:6.3f} ms | "
            f"Avg: {s.avg_ms:6.3f} ms | Max: {s.max_ms:6.3f} ms | "
            f"Max Backtrack: {s.max_backtracks}"
        )

    lines = [
        "\n" + "=" * 78,
        f"  BENCHMARK OTOMATIS SEMUA KOTAK AWAL ({n} x {n} = {n * n} posisi)",
        "=" * 78,
        fmt_row("Open Tour", open_s),
        fmt_row("Closed Tour", closed_s),
        "=" * 78,
    ]
    return "\n".join(lines), open_s, closed_s


def run_benchmark(n: int) -> tuple[BenchmarkStats, BenchmarkStats]:
    table, open_s, closed_s = format_benchmark_table(n)
    print(table)
    return open_s, closed_s


# ==============================================================================
# GUI INTERAKTIF (TKINTER)
# ==============================================================================


def launch_gui() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class KnightTourGUI:
        def __init__(self, root: tk.Tk) -> None:
            self.root = root
            self.root.title("Tugas Praktikum - The Knight's Tour (Python 3)")
            self.root.geometry("1120x720")
            self.root.minsize(940, 640)

            self.solver = KnightTourSolver()
            self.result: Optional[TourResult] = None
            self.current_step: int = 0
            self.playing: bool = False
            self.after_id: Optional[str] = None
            self.board_size_var = tk.IntVar(value=8)
            self.mode_var = tk.StringVar(value=TourType.OPEN.name)
            self.start_var = tk.StringVar(value="a1")
            self.style_var = tk.StringVar(value="diagram")
            self.speed_var = tk.StringVar(value="Sedang")
            self.step_var = tk.IntVar(value=1)

            self.canvas_pad = 36
            self.cell_px = 60

            self._build_ui()
            self.solve_and_render()

        def _build_ui(self) -> None:
            main_frame = ttk.Frame(self.root, padding=14)
            main_frame.pack(fill=tk.BOTH, expand=True)

            # Panel kiri: Canvas Papan
            left_frame = ttk.Frame(main_frame)
            left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 14))

            header_lbl = ttk.Label(
                left_frame,
                text="Visualisasi Rute Perjalanan Kuda (Klik kotak pada papan untuk memilih posisi awal)",
                font=("Segoe UI", 10, "bold"),
            )
            header_lbl.pack(anchor="w", pady=(0, 6))

            self.canvas = tk.Canvas(left_frame, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1")
            self.canvas.pack(fill=tk.BOTH, expand=True)
            self.canvas.bind("<Button-1>", self.on_canvas_click)
            self.canvas.bind("<Configure>", lambda _e: self.draw_board())

            # Panel kontrol animasi di bawah canvas
            anim_frame = ttk.Frame(left_frame)
            anim_frame.pack(fill=tk.X, pady=(8, 0))

            self.btn_play = ttk.Button(anim_frame, text="Play", width=8, command=self.toggle_play)
            self.btn_play.pack(side=tk.LEFT, padx=(0, 4))
            ttk.Button(anim_frame, text="Prev", width=6, command=lambda: self.step_to(self.current_step - 1)).pack(side=tk.LEFT, padx=2)
            ttk.Button(anim_frame, text="Next", width=6, command=lambda: self.step_to(self.current_step + 1)).pack(side=tk.LEFT, padx=2)
            ttk.Button(anim_frame, text="Awal", width=6, command=lambda: self.step_to(1)).pack(side=tk.LEFT, padx=2)
            ttk.Button(anim_frame, text="Semua", width=7, command=self.jump_to_end).pack(side=tk.LEFT, padx=2)

            ttk.Label(anim_frame, text="Kecepatan:").pack(side=tk.LEFT, padx=(12, 4))
            speed_cb = ttk.Combobox(
                anim_frame,
                textvariable=self.speed_var,
                values=("Lambat", "Sedang", "Cepat"),
                state="readonly",
                width=8,
            )
            speed_cb.pack(side=tk.LEFT)

            self.step_label = ttk.Label(anim_frame, text="Langkah: 0 / 0", font=("Segoe UI", 9, "bold"))
            self.step_label.pack(side=tk.RIGHT)

            self.slider = ttk.Scale(left_frame, from_=1, to=64, orient=tk.HORIZONTAL, command=self.on_slider_move)
            self.slider.pack(fill=tk.X, pady=(6, 0))

            # Panel kanan: Pengaturan, Statistik & Rute
            right_frame = ttk.Frame(main_frame, width=370)
            right_frame.pack(side=tk.RIGHT, fill=tk.Y)
            right_frame.pack_propagate(False)

            cfg = ttk.LabelFrame(right_frame, text="Pengaturan Tour", padding=10)
            cfg.pack(fill=tk.X, pady=(0, 10))

            ttk.Label(cfg, text="Mode Tour:").grid(row=0, column=0, sticky="w", pady=3)
            mode_box = ttk.Frame(cfg)
            mode_box.grid(row=0, column=1, sticky="w", pady=3)
            ttk.Radiobutton(mode_box, text="Open Tour", variable=self.mode_var, value="OPEN", command=self.solve_and_render).pack(side=tk.LEFT, padx=(0, 8))
            ttk.Radiobutton(mode_box, text="Closed Tour", variable=self.mode_var, value="CLOSED", command=self.solve_and_render).pack(side=tk.LEFT)

            ttk.Label(cfg, text="Ukuran Papan:").grid(row=1, column=0, sticky="w", pady=3)
            size_cb = ttk.Combobox(
                cfg,
                textvariable=self.board_size_var,
                values=(4, 5, 6, 8, 10, 12),
                state="readonly",
                width=10,
            )
            size_cb.grid(row=1, column=1, sticky="w", pady=3)
            size_cb.bind("<<ComboboxSelected>>", lambda _e: self.solve_and_render())

            ttk.Label(cfg, text="Kotak Awal:").grid(row=2, column=0, sticky="w", pady=3)
            start_row = ttk.Frame(cfg)
            start_row.grid(row=2, column=1, sticky="we", pady=3)
            start_entry = ttk.Entry(start_row, textvariable=self.start_var, width=12)
            start_entry.pack(side=tk.LEFT, padx=(0, 6))
            start_entry.bind("<Return>", lambda _e: self.solve_and_render())
            ttk.Button(start_row, text="Acak", width=7, command=self.pick_random_start).pack(side=tk.LEFT)

            ttk.Label(cfg, text="Gaya Tampilan:").grid(row=3, column=0, sticky="w", pady=3)
            style_box = ttk.Frame(cfg)
            style_box.grid(row=3, column=1, sticky="w", pady=3)
            ttk.Radiobutton(style_box, text="Diagram Soal", variable=self.style_var, value="diagram", command=self.draw_board).pack(side=tk.LEFT, padx=(0, 6))
            ttk.Radiobutton(style_box, text="Papan Catur", variable=self.style_var, value="chess", command=self.draw_board).pack(side=tk.LEFT)

            btn_grid = ttk.Frame(cfg)
            btn_grid.grid(row=4, column=0, columnspan=2, sticky="we", pady=(8, 2))
            ttk.Button(btn_grid, text="Cari Rute", command=self.solve_and_render).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4))
            ttk.Button(btn_grid, text="Benchmark N*N", command=self.run_gui_benchmark).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
            ttk.Button(btn_grid, text="Ekspor File", command=self.export_gui_files).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(4, 0))

            # Status & Statistik
            stat_frame = ttk.LabelFrame(right_frame, text="Status & Statistik", padding=10)
            stat_frame.pack(fill=tk.X, pady=(0, 10))
            self.status_lbl = ttk.Label(stat_frame, text="-", wraplength=330, font=("Segoe UI", 9, "bold"))
            self.status_lbl.pack(anchor="w", pady=(0, 6))
            self.stats_lbl = ttk.Label(stat_frame, text="-", wraplength=330, justify=tk.LEFT, font=("Consolas", 9))
            self.stats_lbl.pack(anchor="w")

            # Urutan Langkah
            route_frame = ttk.LabelFrame(right_frame, text="Urutan Rute Perjalanan", padding=8)
            route_frame.pack(fill=tk.BOTH, expand=True)
            self.route_text = tk.Text(route_frame, wrap=tk.WORD, font=("Consolas", 9), height=12, state=tk.DISABLED, bg="#f8fafc")
            scroll = ttk.Scrollbar(route_frame, orient=tk.VERTICAL, command=self.route_text.yview)
            self.route_text.configure(yscrollcommand=scroll.set)
            scroll.pack(side=tk.RIGHT, fill=tk.Y)
            self.route_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        def pick_random_start(self) -> None:
            n = self.board_size_var.get()
            r = random.randint(0, n - 1)
            c = random.randint(0, n - 1)
            self.start_var.set(to_chess_notation((r, c), n))
            self.solve_and_render()

        def stop_play(self) -> None:
            self.playing = False
            self.btn_play.config(text="Play")
            if self.after_id is not None:
                self.root.after_cancel(self.after_id)
                self.after_id = None

        def toggle_play(self) -> None:
            if not self.result or not self.result.found:
                return
            if self.playing:
                self.stop_play()
            else:
                if self.current_step >= len(self.result.path):
                    self.current_step = 1
                self.playing = True
                self.btn_play.config(text="Pause")
                self._tick_play()

        def _tick_play(self) -> None:
            if not self.playing or not self.result or not self.result.found:
                return
            if self.current_step >= len(self.result.path):
                self.stop_play()
                return
            self.step_to(self.current_step + 1, from_play=True)
            delays = {"Lambat": 320, "Sedang": 130, "Cepat": 40}
            delay = delays.get(self.speed_var.get(), 130)
            self.after_id = self.root.after(delay, self._tick_play)

        def step_to(self, step: int, from_play: bool = False) -> None:
            if not self.result or not self.result.found:
                return
            if not from_play:
                self.stop_play()
            total = len(self.result.path)
            self.current_step = max(1, min(total, step))
            self.slider.configure(to=total)
            self.slider.set(self.current_step)
            self.step_label.config(text=f"Langkah: {self.current_step} / {total}")
            self.draw_board()

        def jump_to_end(self) -> None:
            if self.result and self.result.found:
                self.step_to(len(self.result.path))

        def on_slider_move(self, val_str: str) -> None:
            if not self.result or not self.result.found:
                return
            val = int(float(val_str))
            if val != self.current_step:
                self.step_to(val)

        def on_canvas_click(self, event: tk.Event) -> None:
            n = self.board_size_var.get()
            w = self.canvas.winfo_width()
            h = self.canvas.winfo_height()
            board_px = min(w, h) - 2 * self.canvas_pad
            if board_px <= 20:
                return
            cell = board_px / n
            ox = (w - board_px) / 2.0
            oy = (h - board_px) / 2.0
            c = int((event.x - ox) // cell)
            r = int((event.y - oy) // cell)
            if 0 <= r < n and 0 <= c < n:
                self.start_var.set(to_chess_notation((r, c), n))
                self.solve_and_render()

        def solve_and_render(self) -> None:
            self.stop_play()
            n = self.board_size_var.get()
            tour_type = TourType.OPEN if self.mode_var.get() == "OPEN" else TourType.CLOSED
            pos = parse_position(self.start_var.get(), n)
            if pos is None:
                messagebox.showerror("Input Tidak Valid", f"Posisi '{self.start_var.get()}' tidak valid untuk papan {n}x{n}.\nGunakan notasi catur (mis. a1, e4) atau 'r,c'.")
                return

            res = self.solver.solve(n, pos, tour_type)
            self.result = res

            if res.found:
                ok, verify_msg = KnightTourSolver.verify_tour(res)
                self.current_step = len(res.path)
                self.slider.configure(from_=1, to=len(res.path))
                self.slider.set(self.current_step)
                self.step_label.config(text=f"Langkah: {self.current_step} / {len(res.path)}")
                self.status_lbl.config(text=f"[OK] {verify_msg}", foreground="#166534")
                end_sq = to_chess_notation(res.path[-1], n)
                atk = "Ya" if KnightTourSolver.is_knight_move(res.path[-1], res.start) else "Tidak"
                self.stats_lbl.config(
                    text=(
                        f"Mode         : {res.tour_type.value}\n"
                        f"Awal -> Akhir: {to_chess_notation(res.start, n)} -> {end_sq}\n"
                        f"Attacking Sq : {atk}\n"
                        f"Backtrack    : {res.backtracks}\n"
                        f"Node Dicek   : {res.nodes_visited}\n"
                        f"Waktu Proses : {res.elapsed_ms:.3f} ms"
                    )
                )
                self._set_route_text(format_route_list(res).strip())
            else:
                self.current_step = 0
                self.step_label.config(text="Langkah: 0 / 0")
                self.status_lbl.config(text=f"[INFO] {res.message}", foreground="#b91c1c")
                self.stats_lbl.config(text=f"Waktu cek: {res.elapsed_ms:.3f} ms")
                self._set_route_text("Tidak ada rute untuk konfigurasi ini.")

            self.draw_board()

        def _set_route_text(self, text: str) -> None:
            self.route_text.config(state=tk.NORMAL)
            self.route_text.delete("1.0", tk.END)
            self.route_text.insert("1.0", text)
            self.route_text.config(state=tk.DISABLED)

        def draw_board(self) -> None:
            self.canvas.delete("all")
            w = self.canvas.winfo_width()
            h = self.canvas.winfo_height()
            if w < 80 or h < 80:
                return

            n = self.board_size_var.get()
            board_px = max(80.0, min(w, h) - 2.0 * self.canvas_pad)
            cell = board_px / n
            ox = (w - board_px) / 2.0
            oy = (h - board_px) / 2.0
            style = self.style_var.get()

            visited_step: dict[tuple[int, int], int] = {}
            if self.result and self.result.found:
                for i in range(self.current_step):
                    visited_step[self.result.path[i]] = i + 1

            for r in range(n):
                for c in range(n):
                    is_dark = (r + c) % 2 == 1
                    if style == "diagram":
                        fill = "#f8fafc" if is_dark else "#ffffff"
                    else:
                        fill = "#b58863" if is_dark else "#f0d9b5"
                    x1 = ox + c * cell
                    y1 = oy + r * cell
                    self.canvas.create_rectangle(x1, y1, x1 + cell, y1 + cell, fill=fill, outline="#cbd5e1", width=1)

                    if style == "chess" and (r, c) in visited_step:
                        num = visited_step[(r, c)]
                        rad = max(10.0, cell * 0.28)
                        cx_p = x1 + cell / 2.0
                        cy_p = y1 + cell / 2.0
                        badge_col = "#2563eb" if num == self.current_step else ("#16a34a" if num == 1 else "#1e293b")
                        self.canvas.create_oval(cx_p - rad, cy_p - rad, cx_p + rad, cy_p + rad, fill=badge_col, outline="")
                        font_sz = max(8, int(cell * 0.22))
                        self.canvas.create_text(cx_p, cy_p, text=str(num), fill="#ffffff", font=("Segoe UI", font_sz, "bold"))

            self.canvas.create_rectangle(ox, oy, ox + board_px, oy + board_px, outline="#64748b", width=2)

            if n <= 26:
                for c in range(n):
                    self.canvas.create_text(ox + (c + 0.5) * cell, oy + board_px + 15, text=chr(ord("a") + c), fill="#475569", font=("Segoe UI", 10))
                for r in range(n):
                    self.canvas.create_text(ox - 15, oy + (r + 0.5) * cell, text=str(n - r), fill="#475569", font=("Segoe UI", 10))

            if not self.result or not self.result.found or self.current_step == 0:
                pos = parse_position(self.start_var.get(), n)
                if pos:
                    sx = ox + (pos[1] + 0.5) * cell
                    sy = oy + (pos[0] + 0.5) * cell
                    self.canvas.create_text(sx, sy, text="\u265e", font=("Segoe UI", max(14, int(cell * 0.45))), fill="#111827")
                return

            def center(p: tuple[int, int]) -> tuple[float, float]:
                return ox + (p[1] + 0.5) * cell, oy + (p[0] + 0.5) * cell

            path = self.result.path[: self.current_step]
            line_col = "#111827" if style == "diagram" else "#1e293b"
            line_w = 2.4 if style == "diagram" else 1.8

            if len(path) >= 2:
                for i in range(len(path) - 1):
                    x1, y1 = center(path[i])
                    x2, y2 = center(path[i + 1])
                    if i == len(path) - 2:
                        self.canvas.create_line(x1, y1, x2, y2, fill=line_col, width=line_w, arrow=tk.LAST, arrowshape=(11, 13, 4))
                    else:
                        self.canvas.create_line(x1, y1, x2, y2, fill=line_col, width=line_w, capstyle=tk.ROUND)

            if self.result.tour_type == TourType.CLOSED and self.current_step == len(self.result.path) and len(path) >= 2:
                x1, y1 = center(path[-1])
                x2, y2 = center(path[0])
                self.canvas.create_line(x1, y1, x2, y2, fill="#dc2626", width=2.2, dash=(6, 4), arrow=tk.LAST, arrowshape=(11, 13, 4))

            sx, sy = center(path[0])
            self.canvas.create_oval(sx - 5.5, sy - 5.5, sx + 5.5, sy + 5.5, fill="#111827", outline="")

            if self.current_step < len(self.result.path):
                kx, ky = center(path[-1])
                self.canvas.create_text(kx, ky, text="\u265e", font=("Segoe UI", max(14, int(cell * 0.45))), fill="#2563eb")

        def run_gui_benchmark(self) -> None:
            n = self.board_size_var.get()
            table, _, _ = format_benchmark_table(n)
            messagebox.showinfo(f"Hasil Benchmark {n}x{n}", table.strip())

        def export_gui_files(self) -> None:
            if not self.result or not self.result.found:
                messagebox.showwarning("Belum Ada Solusi", "Cari rute yang valid terlebih dahulu sebelum mengekspor.")
                return
            default_prefix = make_default_prefix(self.result)
            chosen = filedialog.asksaveasfilename(
                title="Simpan Visualisasi (Prefix Nama File)",
                initialfile=default_prefix,
                defaultextension=".svg",
                filetypes=[("Diagram SVG + HTML + TXT", "*.svg"), ("Semua File", "*.*")],
            )
            if not chosen:
                return
            prefix = str(Path(chosen).with_suffix(""))
            export_all_formats(self.result, prefix)
            messagebox.showinfo(
                "Ekspor Berhasil",
                f"Berhasil menyimpan:\n- {prefix}.svg\n- {prefix}.html\n- {prefix}.txt",
            )

    root = tk.Tk()
    KnightTourGUI(root)
    root.mainloop()


# ==============================================================================
# MODE CLI INTERAKTIF
# ==============================================================================


def prompt_start_position(n: int) -> tuple[int, int]:
    while True:
        print(
            f"\nMasukkan posisi awal pada papan {n}x{n}:\n"
            f"  - Notasi catur : contoh 'a1', 'e4', '{to_chess_notation((0, n - 1), n)}'\n"
            f"  - Koordinat    : baris kolom (0..{n - 1}), contoh '0 0'\n"
            f"  - Acak         : ketik 'acak'"
        )
        try:
            raw = input("Posisi awal > ").strip()
        except EOFError:
            return (0, 0)
        if not raw:
            continue
        if raw.lower() in ("acak", "random"):
            p = (random.randint(0, n - 1), random.randint(0, n - 1))
            print(f"Posisi acak terpilih: {to_chess_notation(p, n)} (baris={p[0]}, kolom={p[1]})")
            return p
        pos = parse_position(raw, n)
        if pos is not None:
            return pos
        print(f"[!] Format tidak valid atau di luar papan {n}x{n}. Silakan coba lagi.")


def handle_single_solve(n: int, tour_type: TourType) -> None:
    start = prompt_start_position(n)
    solver = KnightTourSolver()
    res = solver.solve(n, start, tour_type)

    print(f"\nStatus: {res.message}")
    if not res.found:
        print(f"Waktu proses: {res.elapsed_ms:.3f} ms")
        return

    print(format_board_terminal(res))
    print(format_route_list(res))
    print(format_summary_stats(res))

    try:
        ans = input("\nEkspor visualisasi rute (SVG, HTML interaktif, TXT)? [y/N] > ").strip().lower()
    except EOFError:
        ans = "n"
    if ans in ("y", "ya", "yes"):
        def_prefix = make_default_prefix(res)
        try:
            custom = input(f"Nama prefix file (Enter untuk '{def_prefix}') > ").strip()
        except EOFError:
            custom = ""
        export_all_formats(res, custom or def_prefix)


def handle_compare(n: int) -> None:
    start = prompt_start_position(n)
    solver = KnightTourSolver()
    open_res = solver.solve(n, start, TourType.OPEN)
    closed_res = solver.solve(n, start, TourType.CLOSED)

    print(f"\n=== PERBANDINGAN OPEN TOUR VS CLOSED TOUR (Awal: {to_chess_notation(start, n)}) ===")
    print(f"\n[1] OPEN TOUR: {open_res.message}")
    if open_res.found:
        print(format_board_terminal(open_res))
        print(format_summary_stats(open_res))

    print(f"\n[2] CLOSED TOUR: {closed_res.message}")
    if closed_res.found:
        print(format_board_terminal(closed_res))
        print(format_summary_stats(closed_res))

    try:
        ans = input("\nEkspor kedua hasil yang ditemukan (SVG, HTML, TXT)? [y/N] > ").strip().lower()
    except EOFError:
        ans = "n"
    if ans in ("y", "ya", "yes"):
        if open_res.found:
            export_all_formats(open_res, make_default_prefix(open_res))
        if closed_res.found:
            export_all_formats(closed_res, make_default_prefix(closed_res))


def run_interactive_cli() -> None:
    board_size = 8
    while True:
        print(
            "\n====================================================\n"
            "   TUGAS PRAKTIKUM - THE KNIGHT'S TOUR (Python 3)\n"
            f"   Papan Aktif: {board_size} x {board_size}\n"
            "====================================================\n"
            "  1. Cari Rute Open Tour (akhir di sebarang kotak)\n"
            "  2. Cari Rute Closed Tour (akhir di attacking square)\n"
            "  3. Bandingkan Open Tour vs Closed Tour\n"
            "  4. Ubah Ukuran Papan (N x N)\n"
            "  5. Uji Otomatis Semua Kotak (Benchmark)\n"
            "  6. Keluar\n"
            "----------------------------------------------------"
        )
        try:
            choice = input("Pilih menu (1-6) > ").strip()
        except EOFError:
            break

        if choice == "1":
            handle_single_solve(board_size, TourType.OPEN)
        elif choice == "2":
            handle_single_solve(board_size, TourType.CLOSED)
        elif choice == "3":
            handle_compare(board_size)
        elif choice == "4":
            try:
                raw_n = input("Masukkan ukuran papan baru N (1..20) > ").strip()
                new_n = int(raw_n)
                if 1 <= new_n <= 20:
                    board_size = new_n
                    print(f"Ukuran papan diubah menjadi {board_size} x {board_size}.")
                else:
                    print("[!] Masukkan nilai N antara 1 sampai 20.")
            except (ValueError, EOFError):
                print("[!] Input bukan angka yang valid.")
        elif choice == "5":
            run_benchmark(board_size)
        elif choice == "6":
            print("Terima kasih! Program selesai.")
            break
        else:
            print("[!] Pilihan tidak dikenali. Silakan pilih angka 1-6.")


def main(argv: Optional[list[str]] = None) -> int:
    args_list = sys.argv[1:] if argv is None else argv
    if not args_list:
        launch_gui()
        return 0

    parser = argparse.ArgumentParser(
        description="Tugas Praktikum - The Knight's Tour (Python 3)"
    )
    parser.add_argument("--cli", action="store_true", help="Jalankan menu interaktif di terminal")
    parser.add_argument("--mode", choices=("open", "closed"), default="open", help="Mode tour: open atau closed")
    parser.add_argument("--start", default="a1", help="Posisi awal: notasi catur (a1, e4) atau 'r,c'")
    parser.add_argument("--size", type=int, default=8, help="Ukuran papan N x N (default: 8)")
    parser.add_argument("--export", default="", help="Prefix ekspor ke <prefix>.svg, .html, .txt")
    parser.add_argument("--benchmark", action="store_true", help="Uji semua N*N kotak awal")

    args = parser.parse_args(args_list)

    if args.cli:
        run_interactive_cli()
        return 0

    if args.benchmark:
        run_benchmark(args.size)
        return 0

    pos = parse_position(args.start, args.size)
    if pos is None:
        print(f"Error: Posisi awal '{args.start}' tidak valid untuk papan {args.size}x{args.size}.", file=sys.stderr)
        return 1

    tour_type = TourType.OPEN if args.mode == "open" else TourType.CLOSED
    solver = KnightTourSolver()
    res = solver.solve(args.size, pos, tour_type)

    print(f"Status: {res.message}")
    if not res.found:
        print(f"Waktu proses: {res.elapsed_ms:.3f} ms")
        return 0

    print(format_board_terminal(res))
    print(format_route_list(res))
    print(format_summary_stats(res))

    if args.export:
        export_all_formats(res, args.export)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

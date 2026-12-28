#!/usr/bin/env python3
"""
GitHub Commit Invaders — Retro Space Invaders SVG Generator

Turns your real GitHub contribution calendar (52x7) into a playable-looking
animated retro Space Invaders arcade SVG (zero external dependencies).

Generates two matching themes for GitHub Dark / Light mode:
  - commit-invaders-dark.svg   (80s Arcade CRT Neon + Scanlines + Starfield)
  - commit-invaders-light.svg  (Classic Game Boy 4-Shade Green + Bezel + LED)

Usage:
  python generate.py --demo --username octocat
  GITHUB_TOKEN=xxx GITHUB_USERNAME=seu-user python generate.py
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import random
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 5x7 Pixel Bitmap Font (Zero external font dependencies — crisp on GitHub)
# ---------------------------------------------------------------------------

FONT_5X7: Dict[str, List[str]] = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    ".": [".....", ".....", ".....", ".....", ".....", "..#..", "..#.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def render_pixel_text(
    text: str,
    x: float,
    y: float,
    scale: float,
    fill: str,
    align: str = "left",
    letter_spacing: int = 1,
) -> str:
    """Render crisp 8-bit bitmap text as merged horizontal <rect> elements."""
    clean = text.upper()
    char_step = (5 + letter_spacing) * scale
    total_w = max(0.0, len(clean) * char_step - letter_spacing * scale)

    if align == "center":
        start_x = x - total_w / 2.0
    elif align == "right":
        start_x = x - total_w
    else:
        start_x = x

    rects: List[str] = []
    for idx, ch in enumerate(clean):
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        gx = start_x + idx * char_step
        for r, row_str in enumerate(glyph):
            c = 0
            while c < len(row_str):
                if row_str[c] == "#":
                    run_start = c
                    while c < len(row_str) and row_str[c] == "#":
                        c += 1
                    run_len = c - run_start
                    rx = gx + run_start * scale
                    ry = y + r * scale
                    rw = run_len * scale
                    rects.append(
                        f'<rect x="{rx:.2f}" y="{ry:.2f}" width="{rw:.2f}" height="{scale:.2f}"/>'
                    )
                else:
                    c += 1

    if not rects:
        return ""
    return f'<g fill="{fill}" shape-rendering="crispEdges">{"".join(rects)}</g>'


# ---------------------------------------------------------------------------
# Crisp Pixel-Art Sprites (centered or top-left anchored, merged by row runs)
# ---------------------------------------------------------------------------

# Level 1: Scout / Octopus (9x8)
SPRITE_ALIEN_1 = [
    "...###...",
    ".#######.",
    "#########",
    "##..#..##",
    "#########",
    "..##.##..",
    ".##...##.",
    "##.....##",
]

# Level 2: Classic Crab Invader (11x8)
SPRITE_ALIEN_2 = [
    "..#.....#..",
    "...#...#...",
    "..#######..",
    ".##.###.##.",
    "###########",
    "#.#######.#",
    "#.#.....#.#",
    "...##.##...",
]

# Level 3: Elite Squid Invader (11x8)
SPRITE_ALIEN_3 = [
    "....###....",
    "..#######..",
    ".#########.",
    "###..#..###",
    "###########",
    "..###.###..",
    ".##..#..##.",
    "##.......##",
]

# Level 4: Commander Boss Invader with Crown/Horns (11x8)
SPRITE_ALIEN_4 = [
    "#...###...#",
    "##.#####.##",
    ".#########.",
    "##.##.##.##",
    "###########",
    ".#########.",
    "..#..#..#..",
    ".#.......#.",
]

# Mystery UFO flying saucer (16x7)
SPRITE_UFO = [
    ".....######.....",
    "...##########...",
    "..############..",
    ".##.##.##.##.##.",
    "################",
    "..###..##..###..",
    "...#........#...",
]

# Player Laser Cannon (15x9)
SPRITE_SHIP = [
    ".......#.......",
    "......###......",
    "......###......",
    ".#############.",
    "###############",
    "###############",
    "###############",
    "###############",
    "##...#####...##",
]

# Mini Life Ship Icon (9x5)
SPRITE_LIFE = [
    "....#....",
    "...###...",
    ".#######.",
    "#########",
    "#########",
]

# Classic Pixel Explosion Burst (11x9)
SPRITE_BOOM = [
    "#....#....#",
    ".#...#...#.",
    "..#.....#..",
    "...#...#...",
    "##.......##",
    "...#...#...",
    "..#.....#..",
    ".#...#...#.",
    "#....#....#",
]

# Hit Spark for Boss Damage (9x7)
SPRITE_SPARK = [
    "....#....",
    ".#..#..#.",
    "..#...#..",
    "###...###",
    "..#...#..",
    ".#..#..#.",
    "....#....",
]

# Classic Pixel Defense Bunker (22x12)
SPRITE_BUNKER = [
    "....##############....",
    "...################...",
    "..##################..",
    ".####################.",
    "######################",
    "######################",
    "######################",
    "######################",
    "########......########",
    "#######........#######",
    "######..........######",
    "######..........######",
]


def sprite_to_rects(
    sprite: List[str],
    pixel_size: float = 1.0,
    centered: bool = True,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
) -> str:
    """Convert an ASCII pixel art grid into compact run-length merged <rect>s."""
    rows = len(sprite)
    cols = len(sprite[0]) if rows else 0
    ox = offset_x - (cols * pixel_size) / 2.0 if centered else offset_x
    oy = offset_y - (rows * pixel_size) / 2.0 if centered else offset_y

    parts: List[str] = []
    for r, line in enumerate(sprite):
        c = 0
        while c < len(line):
            if line[c] == "#":
                start = c
                while c < len(line) and line[c] == "#":
                    c += 1
                rx = ox + start * pixel_size
                ry = oy + r * pixel_size
                rw = (c - start) * pixel_size
                parts.append(
                    f'<rect x="{rx:.2f}" y="{ry:.2f}" width="{rw:.2f}" height="{pixel_size:.2f}"/>'
                )
            else:
                c += 1
    return "".join(parts)


# ---------------------------------------------------------------------------
# Themes: Dark (80s Arcade CRT Neon) & Light (Classic Game Boy DMG)
# ---------------------------------------------------------------------------

THEMES = {
    "dark": {
        "mode": "dark",
        "outer_bg": "#06080f",
        "bezel_bg": "#0c101d",
        "bezel_stroke": "#1e2a45",
        "screen_bg": "#090d16",
        "screen_border": "#00f5d4",
        "hud_primary": "#00f5d4",
        "hud_secondary": "#f8fafc",
        "hud_accent": "#ffbe0b",
        "divider": "#1e2b45",
        "empty_dot": "#1a2338",
        "alien_1": "#39ff14",   # Neon Arcade Green (Level 1)
        "alien_2": "#00f5d4",   # Cyber Cyan (Level 2)
        "alien_3": "#ff2e97",   # Synthwave Magenta (Level 3)
        "alien_4": "#ffbe0b",   # Boss Gold (Level 4)
        "ufo": "#ff3864",       # Classic Red/Pink Mystery UFO
        "ship": "#38bdf8",      # Bright Arcade Cyan Ship
        "laser": "#fff3b0",     # Hot Laser Beam
        "boom": "#ff6b35",      # Fiery Pixel Explosion
        "spark": "#ffffff",     # White Boss Hit Spark
        "bunker": "#22c55e",    # Classic Arcade Shield Green
        "ground": "#39ff14",
        "star_1": "#334155",
        "star_2": "#64748b",
        "scanline_color": "#000000",
        "scanline_opacity": "0.22",
    },
    "light": {
        "mode": "light",
        "outer_bg": "#d8dce0",
        "bezel_bg": "#666e76",
        "bezel_stroke": "#4b5259",
        "screen_bg": "#9bbc0f",        # Classic DMG Lightest Green
        "screen_border": "#0f380f",
        "hud_primary": "#0f380f",      # Darkest DMG Green
        "hud_secondary": "#0f380f",
        "hud_accent": "#306230",
        "divider": "#306230",
        "empty_dot": "#8bac0f",        # DMG Mid-Light Green
        "alien_1": "#4e7a27",          # DMG Soft-Dark Green (clear contrast on LCD)
        "alien_2": "#306230",          # DMG Mid-Dark Green
        "alien_3": "#1d4b1d",          # Deep DMG Green
        "alien_4": "#0f380f",          # Darkest DMG Green (Boss)
        "ufo": "#0f380f",
        "ship": "#0f380f",
        "laser": "#0f380f",
        "boom": "#0f380f",
        "spark": "#9bbc0f",
        "bunker": "#306230",
        "ground": "#0f380f",
        "star_1": "#8bac0f",
        "star_2": "#8bac0f",
        "scanline_color": "#0f380f",
        "scanline_opacity": "0.06",
    },
}


# ---------------------------------------------------------------------------
# GitHub GraphQL Data Fetching & Realistic Demo Calendar Generator
# ---------------------------------------------------------------------------

@dataclass
class DayCell:
    col: int
    row: int
    date: str
    count: int
    level: int  # 0..4


@dataclass
class ContributionData:
    username: str
    total_commits: int
    longest_streak: int
    active_days: int
    cells: List[DayCell]


def level_from_github_enum(level_str: str, count: int) -> int:
    mapping = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    if level_str in mapping:
        return mapping[level_str]
    if count <= 0:
        return 0
    if count <= 2:
        return 1
    if count <= 5:
        return 2
    if count <= 10:
        return 3
    return 4


def compute_longest_streak(flat_counts: List[int]) -> int:
    best = 0
    cur = 0
    for c in flat_counts:
        if c > 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def fetch_github_contributions(username: str, token: str) -> ContributionData:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "github-commit-invaders/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {e.code}: {err_body}") from e

    if "errors" in body:
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")

    user_node = body.get("data", {}).get("user")
    if not user_node:
        raise RuntimeError(f"GitHub user '{username}' not found.")

    cal = user_node["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-52:]  # Always keep at most 52 columns

    cells: List[DayCell] = []
    flat_counts: List[int] = []
    for col_idx, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row_idx = int(day["weekday"])
            count = int(day["contributionCount"])
            lvl = level_from_github_enum(day.get("contributionLevel", ""), count)
            cells.append(DayCell(col=col_idx, row=row_idx, date=day["date"], count=count, level=lvl))
            flat_counts.append(count)

    active_days = sum(1 for c in cells if c.count > 0)
    return ContributionData(
        username=username,
        total_commits=int(cal["totalContributions"]),
        longest_streak=compute_longest_streak(flat_counts),
        active_days=active_days,
        cells=cells,
    )


def generate_demo_contributions(username: str = "dev-retro", seed: int = 42) -> ContributionData:
    """Create a realistic, visually pleasing 52x7 developer contribution calendar."""
    rng = random.Random(seed)
    today = datetime.date.today()
    start_date = today - datetime.timedelta(days=52 * 7 - 1)

    cells: List[DayCell] = []
    flat_counts: List[int] = []
    total = 0

    for col in range(52):
        # Create realistic sprints & quiet weeks
        sprint_wave = 0.55 + 0.45 * math.sin(col * 0.35)
        for row in range(7):
            day_date = start_date + datetime.timedelta(days=col * 7 + row)
            is_weekend = row in (0, 6)
            base_prob = 0.28 if is_weekend else 0.64
            prob = min(0.92, base_prob * (0.65 + 0.6 * sprint_wave))

            if rng.random() < prob:
                r = rng.random()
                if r < 0.40:
                    lvl, count = 1, rng.randint(1, 2)
                elif r < 0.72:
                    lvl, count = 2, rng.randint(3, 5)
                elif r < 0.90:
                    lvl, count = 3, rng.randint(6, 10)
                else:
                    lvl, count = 4, rng.randint(11, 22)
            else:
                lvl, count = 0, 0

            cells.append(
                DayCell(col=col, row=row, date=day_date.isoformat(), count=count, level=lvl)
            )
            flat_counts.append(count)
            total += count

    active_days = sum(1 for c in cells if c.count > 0)
    return ContributionData(
        username=username,
        total_commits=total,
        longest_streak=compute_longest_streak(flat_counts),
        active_days=active_days,
        cells=cells,
    )


# ---------------------------------------------------------------------------
# Space Invaders Arcade Simulation
# ---------------------------------------------------------------------------

@dataclass
class ShotEvent:
    col: int
    row: int
    x: float
    y_target: float
    t_fire: float
    t_hit: float
    lethal: bool
    cell_key: Tuple[int, int]


@dataclass
class ShipKeyframe:
    t: float
    x: float


@dataclass
class SimulationResult:
    duration: float
    ship_keyframes: List[ShipKeyframe]
    shots: List[ShotEvent]
    death_times: Dict[Tuple[int, int], float]
    damage_times: Dict[Tuple[int, int], float]


def simulate_arcade_game(
    cells: List[DayCell],
    grid_x: float,
    grid_y: float,
    cell_w: float,
    cell_h: float,
    ship_y: float,
) -> SimulationResult:
    """
    Simulate a natural Space Invaders player sweeping left->right and right->left,
    clearing bottom-most invaders first. Level 4 Commanders require 2 hits!
    """
    # Group living invaders by column, ordered bottom-to-top (row 6 -> 0)
    col_stacks: Dict[int, List[Tuple[DayCell, int]]] = {}
    for cell in cells:
        if cell.level > 0:
            hp = 2 if cell.level == 4 else 1
            col_stacks.setdefault(cell.col, []).append((cell, hp))

    for col in col_stacks:
        col_stacks[col].sort(key=lambda pair: pair[0].row, reverse=True)

    # Plan target sequence: sweep alternating directions, clearing bottom invader per column
    shot_plan: List[Tuple[DayCell, bool]] = []
    direction = 1
    while any(col_stacks.values()):
        cols_order = range(0, 52) if direction == 1 else range(51, -1, -1)
        for col in cols_order:
            stack = col_stacks.get(col)
            if not stack:
                continue
            cell, hp = stack[0]
            if hp > 1:
                # Commander Boss takes a first non-lethal hit, then quick follow-up kill shot!
                shot_plan.append((cell, False))
                shot_plan.append((cell, True))
                stack.pop(0)
            else:
                shot_plan.append((cell, True))
                stack.pop(0)
        direction *= -1

    # Handle edge case: zero commits in the year
    if not shot_plan:
        center_x = grid_x + 26 * cell_w
        return SimulationResult(
            duration=10.0,
            ship_keyframes=[
                ShipKeyframe(0.0, center_x - 80),
                ShipKeyframe(5.0, center_x + 80),
                ShipKeyframe(10.0, center_x - 80),
            ],
            shots=[],
            death_times={},
            damage_times={},
        )

    # Adaptive timing so the full wave plays smoothly in ~20s-28s regardless of commit count
    num_shots = len(shot_plan)
    target_play_time = max(14.0, min(26.0, 6.0 + num_shots * 0.11))

    # Pre-calculate movement distances to allocate time proportionally
    def col_center_x(c: int) -> float:
        return grid_x + c * cell_w + cell_w / 2.0

    start_x = col_center_x(shot_plan[0][0].col)
    raw_steps: List[Tuple[DayCell, bool, float]] = []
    prev_x = start_x
    total_raw_weight = 0.0

    for cell, lethal in shot_plan:
        tx = col_center_x(cell.col)
        dist = abs(tx - prev_x)
        # Movement weight + fire dwell time
        weight = 0.45 + (dist / cell_w) * 0.14
        raw_steps.append((cell, lethal, weight))
        total_raw_weight += weight
        prev_x = tx

    time_scale = target_play_time / max(total_raw_weight, 1.0)
    flight_speed = 900.0  # px/sec laser velocity

    t = 0.6  # Initial 0.6s intro beat before first shot
    cur_x = start_x
    ship_keyframes: List[ShipKeyframe] = [ShipKeyframe(0.0, cur_x)]
    shots: List[ShotEvent] = []
    death_times: Dict[Tuple[int, int], float] = {}
    damage_times: Dict[Tuple[int, int], float] = {}

    for cell, lethal, weight in raw_steps:
        step_dt = weight * time_scale
        tx = col_center_x(cell.col)
        ty = grid_y + cell.row * cell_h + cell_h / 2.0

        move_dt = step_dt * 0.68
        dwell_dt = step_dt * 0.32

        t_arrive = t + move_dt
        ship_keyframes.append(ShipKeyframe(t_arrive, tx))
        ship_keyframes.append(ShipKeyframe(t_arrive + dwell_dt, tx))

        t_fire = t_arrive
        flight_dt = max(0.09, min(0.24, (ship_y - ty) / flight_speed))
        t_hit = t_fire + flight_dt

        key = (cell.col, cell.row)
        shots.append(
            ShotEvent(
                col=cell.col,
                row=cell.row,
                x=tx,
                y_target=ty,
                t_fire=t_fire,
                t_hit=t_hit,
                lethal=lethal,
                cell_key=key,
            )
        )

        if lethal:
            death_times[key] = t_hit
        else:
            damage_times[key] = t_hit

        cur_x = tx
        t = t_arrive + dwell_dt

    # Add Wave Clear celebration pause & return ship smoothly to start
    last_hit = max(s.t_hit for s in shots)
    wave_end = max(t, last_hit + 0.4)
    duration = wave_end + 2.4

    ship_keyframes.append(ShipKeyframe(wave_end + 0.4, cur_x))
    ship_keyframes.append(ShipKeyframe(duration - 0.2, start_x))
    ship_keyframes.append(ShipKeyframe(duration, start_x))

    return SimulationResult(
        duration=duration,
        ship_keyframes=ship_keyframes,
        shots=shots,
        death_times=death_times,
        damage_times=damage_times,
    )


# ---------------------------------------------------------------------------
# SVG Builder
# ---------------------------------------------------------------------------

def pct(t: float, total: float) -> str:
    val = max(0.0, min(100.0, (t / total) * 100.0))
    return f"{val:.3f}%"


def apply_arcade_formation_if_sparse(cells: List[DayCell], min_active: int = 25) -> List[DayCell]:
    """
    If a public contribution calendar has very few active days (< min_active),
    populate a classic symmetric Space Invaders formation so the arcade screen
    never looks empty, while keeping real commit days highlighted as Bosses.
    Once active_days >= min_active, uses 100% pure contribution calendar cells.
    """
    active = sum(1 for c in cells if c.level > 0)
    if active >= min_active:
        return cells

    by_key = {(c.col, c.row): c for c in cells}
    # Classic symmetric arcade formation across columns 8..43 (every 2nd col for crisp spacing)
    formation_rows = {
        1: 3,  # Top row: Elite Squids
        2: 2,  # Upper-mid: Crabs
        3: 2,  # Lower-mid: Crabs
        4: 1,  # Frontline: Scouts
    }
    enriched: List[DayCell] = []
    for col in range(52):
        for row in range(7):
            orig = by_key.get((col, row))
            if orig and orig.level > 0:
                # Elevate real commit days to Boss Commanders so they stand out!
                enriched.append(
                    DayCell(col=col, row=row, date=orig.date, count=orig.count, level=4)
                )
            elif 8 <= col <= 43 and col % 2 == 0 and row in formation_rows:
                enriched.append(
                    DayCell(
                        col=col,
                        row=row,
                        date=orig.date if orig else "",
                        count=0,
                        level=formation_rows[row],
                    )
                )
            elif orig:
                enriched.append(orig)
    return enriched


def build_svg(data: ContributionData, theme_name: str = "dark", strict: bool = False) -> str:
    th = THEMES[theme_name]
    is_gameboy = theme_name == "light"
    render_cells = data.cells if strict else apply_arcade_formation_if_sparse(data.cells)

    width = 880
    height = 296

    # Screen bounds
    if is_gameboy:
        scr_x, scr_y, scr_w, scr_h = 68, 28, 780, 232
    else:
        scr_x, scr_y, scr_w, scr_h = 18, 16, 844, 264

    # 52x7 Contribution Invaders Grid
    cell_w = 14.0
    cell_h = 15.0
    grid_w = 52 * cell_w  # 728px
    grid_x = scr_x + (scr_w - grid_w) / 2.0
    grid_y = scr_y + 56.0
    ship_y = scr_y + scr_h - 32.0
    bunker_y = grid_y + 7 * cell_h + 11.0

    sim = simulate_arcade_game(
        cells=render_cells,
        grid_x=grid_x,
        grid_y=grid_y,
        cell_w=cell_w,
        cell_h=cell_h,
        ship_y=ship_y,
    )
    dur = sim.duration

    # -----------------------------------------------------------------------
    # Build CSS @keyframes
    # -----------------------------------------------------------------------
    css_rules: List[str] = [
        f".fleet{{animation:fleetBob 1.1s steps(2,end) infinite;}}",
        "@keyframes fleetBob{0%{transform:translateY(0px)}100%{transform:translateY(-1.5px)}}",
        ".blink{animation:blink 1.2s steps(2,end) infinite;}",
        "@keyframes blink{0%{opacity:1}100%{opacity:0}}",
        f".ufo{{animation:ufoFly {dur:.2f}s linear infinite;}}",
        (
            f"@keyframes ufoFly{{"
            f"0%{{transform:translate({scr_x - 30:.1f}px,{scr_y + 42:.1f}px);opacity:0}}"
            f"22%{{transform:translate({scr_x - 30:.1f}px,{scr_y + 42:.1f}px);opacity:0}}"
            f"23%{{transform:translate({scr_x - 20:.1f}px,{scr_y + 42:.1f}px);opacity:1}}"
            f"42%{{transform:translate({scr_x + scr_w + 20:.1f}px,{scr_y + 42:.1f}px);opacity:1}}"
            f"43%{{transform:translate({scr_x + scr_w + 30:.1f}px,{scr_y + 42:.1f}px);opacity:0}}"
            f"100%{{transform:translate({scr_x + scr_w + 30:.1f}px,{scr_y + 42:.1f}px);opacity:0}}}}"
        ),
    ]

    # Wave Clear banner timing (appears near end of loop)
    clear_start = max(0.0, (dur - 2.1) / dur * 100.0)
    clear_end = max(clear_start + 0.5, (dur - 0.35) / dur * 100.0)
    css_rules.append(f".wave-clear{{animation:waveClear {dur:.2f}s linear infinite;}}")
    css_rules.append(
        f"@keyframes waveClear{{"
        f"0%{{opacity:0}}"
        f"{clear_start - 0.1:.3f}%{{opacity:0}}"
        f"{clear_start:.3f}%{{opacity:1}}"
        f"{clear_end:.3f}%{{opacity:1}}"
        f"{clear_end + 0.1:.3f}%{{opacity:0}}"
        f"100%{{opacity:0}}}}"
    )

    # Ship movement keyframes
    ship_kf_parts: List[str] = []
    last_p = -1.0
    for kf in sim.ship_keyframes:
        p = round(max(0.0, min(100.0, (kf.t / dur) * 100.0)), 3)
        if p <= last_p and p < 100.0:
            p = min(100.0, round(last_p + 0.01, 3))
        last_p = p
        ship_kf_parts.append(f"{p:.3f}%{{transform:translate({kf.x:.1f}px,{ship_y:.1f}px)}}")
    css_rules.append(f".ship{{animation:shipMove {dur:.2f}s linear infinite;}}")
    css_rules.append(f"@keyframes shipMove{{{''.join(ship_kf_parts)}}}")

    # Invader disappearance (and boss hit flash) keyframes
    for cell in render_cells:
        if cell.level <= 0:
            continue
        key = (cell.col, cell.row)
        t_die = sim.death_times.get(key)
        if t_die is None:
            continue
        cls = f"a{cell.col}_{cell.row}"
        p_die = max(0.1, min(98.5, (t_die / dur) * 100.0))
        p_pre = max(0.05, p_die - 0.04)

        dmg_part = ""
        t_dmg = sim.damage_times.get(key)
        if t_dmg is not None and t_dmg < t_die - 0.05:
            p_d0 = max(0.05, (t_dmg / dur) * 100.0)
            p_d1 = min(p_pre - 0.02, p_d0 + 0.35)
            dmg_part = f"{p_d0 - 0.02:.3f}%{{opacity:1}}{p_d0:.3f}%{{opacity:0.25}}{p_d1:.3f}%{{opacity:1}}"

        css_rules.append(f".{cls}{{animation:{cls} {dur:.2f}s linear infinite;}}")
        css_rules.append(
            f"@keyframes {cls}{{"
            f"0%{{opacity:1}}{dmg_part}"
            f"{p_pre:.3f}%{{opacity:1}}"
            f"{p_die:.3f}%{{opacity:0}}"
            f"99.2%{{opacity:0}}"
            f"100%{{opacity:1}}}}"
        )

    # Pooled Laser Beams (10 reusable slots — keeps SVG compact & silky smooth)
    NUM_LASERS = 10
    laser_pools: List[List[ShotEvent]] = [[] for _ in range(NUM_LASERS)]
    for i, shot in enumerate(sim.shots):
        laser_pools[i % NUM_LASERS].append(shot)

    for slot, pool_shots in enumerate(laser_pools):
        if not pool_shots:
            continue
        kf_entries: List[str] = [f"0%{{transform:translate(-50px,-50px);opacity:0}}"]
        last_pct = 0.0
        for s in pool_shots:
            p0 = (s.t_fire / dur) * 100.0
            p1 = (s.t_hit / dur) * 100.0
            p_pre = max(last_pct + 0.005, p0 - 0.02)
            p_post = min(99.9, p1 + 0.02)
            if p_pre >= p0:
                p0 = p_pre + 0.005
            if p1 <= p0:
                p1 = p0 + 0.05
            if p_post <= p1:
                p_post = p1 + 0.01
            last_pct = p_post

            kf_entries.append(
                f"{p_pre:.3f}%{{transform:translate({s.x:.1f}px,{ship_y - 6:.1f}px);opacity:0}}"
                f"{p0:.3f}%{{transform:translate({s.x:.1f}px,{ship_y - 6:.1f}px);opacity:1}}"
                f"{p1:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px);opacity:1}}"
                f"{p_post:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px);opacity:0}}"
            )
        kf_entries.append("100%{transform:translate(-50px,-50px);opacity:0}")
        css_rules.append(f".l{slot}{{animation:l{slot} {dur:.2f}s linear infinite;}}")
        css_rules.append(f"@keyframes l{slot}{{{''.join(kf_entries)}}}")

    # Pooled Pixel Explosions (10 reusable slots)
    NUM_BOOMS = 10
    lethal_shots = [s for s in sim.shots if s.lethal]
    boom_pools: List[List[ShotEvent]] = [[] for _ in range(NUM_BOOMS)]
    for i, shot in enumerate(lethal_shots):
        boom_pools[i % NUM_BOOMS].append(shot)

    for slot, pool_shots in enumerate(boom_pools):
        if not pool_shots:
            continue
        kf_entries = ["0%{transform:translate(-50px,-50px);opacity:0}"]
        last_pct = 0.0
        for s in pool_shots:
            p0 = (s.t_hit / dur) * 100.0
            p1 = ((s.t_hit + 0.24) / dur) * 100.0
            p_pre = max(last_pct + 0.005, p0 - 0.02)
            p_post = min(99.9, p1 + 0.02)
            if p0 <= p_pre:
                p0 = p_pre + 0.005
            if p1 <= p0:
                p1 = p0 + 0.08
            if p_post <= p1:
                p_post = p1 + 0.01
            last_pct = p_post

            kf_entries.append(
                f"{p_pre:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px) scale(0.75);opacity:0}}"
                f"{p0:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px) scale(1);opacity:1}}"
                f"{p1:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px) scale(1.18);opacity:0.85}}"
                f"{p_post:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px) scale(1);opacity:0}}"
            )
        kf_entries.append("100%{transform:translate(-50px,-50px);opacity:0}")
        css_rules.append(f".b{slot}{{animation:b{slot} {dur:.2f}s linear infinite;}}")
        css_rules.append(f"@keyframes b{slot}{{{''.join(kf_entries)}}}")

    # Pooled Boss Hit Sparks (6 reusable slots)
    NUM_SPARKS = 6
    non_lethal_shots = [s for s in sim.shots if not s.lethal]
    spark_pools: List[List[ShotEvent]] = [[] for _ in range(NUM_SPARKS)]
    for i, shot in enumerate(non_lethal_shots):
        spark_pools[i % NUM_SPARKS].append(shot)

    for slot, pool_shots in enumerate(spark_pools):
        if not pool_shots:
            continue
        kf_entries = ["0%{transform:translate(-50px,-50px);opacity:0}"]
        last_pct = 0.0
        for s in pool_shots:
            p0 = (s.t_hit / dur) * 100.0
            p1 = ((s.t_hit + 0.16) / dur) * 100.0
            p_pre = max(last_pct + 0.005, p0 - 0.02)
            p_post = min(99.9, p1 + 0.02)
            if p0 <= p_pre:
                p0 = p_pre + 0.005
            if p1 <= p0:
                p1 = p0 + 0.06
            if p_post <= p1:
                p_post = p1 + 0.01
            last_pct = p_post

            kf_entries.append(
                f"{p_pre:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px);opacity:0}}"
                f"{p0:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px);opacity:1}}"
                f"{p1:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px);opacity:1}}"
                f"{p_post:.3f}%{{transform:translate({s.x:.1f}px,{s.y_target:.1f}px);opacity:0}}"
            )
        kf_entries.append("100%{transform:translate(-50px,-50px);opacity:0}")
        css_rules.append(f".sp{slot}{{animation:sp{slot} {dur:.2f}s linear infinite;}}")
        css_rules.append(f"@keyframes sp{slot}{{{''.join(kf_entries)}}}")

    # -----------------------------------------------------------------------
    # Build SVG Elements
    # -----------------------------------------------------------------------
    defs_sprites = [
        f'<g id="al1" fill="{th["alien_1"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_ALIEN_1, 1.0, True)}</g>',
        f'<g id="al2" fill="{th["alien_2"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_ALIEN_2, 1.0, True)}</g>',
        f'<g id="al3" fill="{th["alien_3"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_ALIEN_3, 1.0, True)}</g>',
        f'<g id="al4" fill="{th["alien_4"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_ALIEN_4, 1.0, True)}</g>',
        f'<g id="ufo" fill="{th["ufo"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_UFO, 1.0, True)}</g>',
        f'<g id="ship" fill="{th["ship"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_SHIP, 1.15, True)}</g>',
        f'<g id="life" fill="{th["ship"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_LIFE, 1.0, False)}</g>',
        f'<g id="boom" fill="{th["boom"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_BOOM, 1.0, True)}</g>',
        f'<g id="spark" fill="{th["spark"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_SPARK, 1.0, True)}</g>',
        f'<g id="bunker" fill="{th["bunker"]}" shape-rendering="crispEdges">{sprite_to_rects(SPRITE_BUNKER, 1.4, True)}</g>',
        f'<g id="laser" fill="{th["laser"]}" shape-rendering="crispEdges"><rect x="-1" y="-5" width="2" height="10"/></g>',
        # Subtle CRT scanlines / LCD dot-matrix pattern
        (
            f'<pattern id="scanlines" width="4" height="3" patternUnits="userSpaceOnUse">'
            f'<rect width="4" height="1" fill="{th["scanline_color"]}" fill-opacity="{th["scanline_opacity"]}"/>'
            f'</pattern>'
        ),
        f'<clipPath id="screenClip"><rect x="{scr_x}" y="{scr_y}" width="{scr_w}" height="{scr_h}" rx="5"/></clipPath>',
    ]

    if not is_gameboy:
        defs_sprites.append(
            '<filter id="neonGlow" x="-30%" y="-30%" width="160%" height="160%">'
            '<feGaussianBlur stdDeviation="1.4" result="blur"/>'
            '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            '</filter>'
        )

    # Outer Console / Arcade Bezel
    bezel_parts: List[str] = []
    if is_gameboy:
        # Classic Game Boy DMG Grey Shell + Dark Lens Bezel + Stripes + Red Battery LED
        bezel_parts.extend([
            f'<rect x="0" y="0" width="{width}" height="{height}" rx="16" fill="{th["outer_bg"]}"/>',
            f'<rect x="12" y="8" width="{width - 24}" height="{height - 28}" rx="12" fill="{th["bezel_bg"]}" stroke="{th["bezel_stroke"]}" stroke-width="2"/>',
            # Iconic magenta & navy stripes along top of Game Boy lens
            '<rect x="34" y="15" width="314" height="2" fill="#8b1d5c"/>',
            '<rect x="34" y="19" width="314" height="2" fill="#1e2a6b"/>',
            '<rect x="542" y="15" width="304" height="2" fill="#8b1d5c"/>',
            '<rect x="542" y="19" width="304" height="2" fill="#1e2a6b"/>',
            render_pixel_text("DOT MATRIX WITH STEREO SOUND", 445, 14, 1.0, "#cbd5e1", align="center"),
            # Glowing Red Battery LED on the left bezel
            '<circle cx="40" cy="118" r="6" fill="#ff2a2a" opacity="0.28"/>',
            '<circle cx="40" cy="118" r="3.5" fill="#ff2a2a"/>',
            '<circle cx="39" cy="117" r="1.2" fill="#ff9999"/>',
            render_pixel_text("BATT", 40, 130, 1.0, "#cbd5e1", align="center"),
            # Bottom shell branding
            render_pixel_text("COMMIT BOY", 86, 275, 1.5, "#334155", align="left"),
            render_pixel_text("TM", 184, 276, 0.9, "#64748b", align="left"),
            render_pixel_text("GITHUB EDITION", 794, 277, 1.1, "#64748b", align="right"),
        ])
    else:
        # 80s Neon Arcade CRT Cabinet Bezel
        bezel_parts.extend([
            f'<rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="{th["outer_bg"]}"/>',
            f'<rect x="6" y="6" width="{width - 12}" height="{height - 12}" rx="11" fill="{th["bezel_bg"]}" stroke="{th["bezel_stroke"]}" stroke-width="2"/>',
            # Subtle corner arcade accent brackets
            f'<path d="M14 28 V14 H28 M{width - 28} 14 H{width - 14} V28 M14 {height - 28} V{height - 14} H28 M{width - 28} {height - 14} H{width - 14} V{height - 28}" fill="none" stroke="{th["screen_border"]}" stroke-width="2" opacity="0.7"/>',
        ])

    # Screen Background + Starfield (Dark mode)
    screen_layers: List[str] = [
        f'<rect x="{scr_x}" y="{scr_y}" width="{scr_w}" height="{scr_h}" rx="5" fill="{th["screen_bg"]}" stroke="{th["screen_border"]}" stroke-width="1.5"/>'
    ]

    if not is_gameboy:
        rng_stars = random.Random(1978)
        stars: List[str] = []
        for _ in range(42):
            sx = rng_stars.uniform(scr_x + 12, scr_x + scr_w - 12)
            sy = rng_stars.uniform(scr_y + 34, scr_y + scr_h - 32)
            col = th["star_1"] if rng_stars.random() < 0.6 else th["star_2"]
            sz = 1.5 if rng_stars.random() < 0.7 else 2.0
            stars.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{sz}" height="{sz}" fill="{col}" opacity="0.6"/>')
        screen_layers.append(f'<g shape-rendering="crispEdges">{"".join(stars)}</g>')

    # Top 8-bit HUD
    hud_y = scr_y + 11
    score_str = f"COMMITS {data.total_commits:04d}"
    title_str = f"@{data.username[:16]}" if data.username else "COMMIT INVADERS"
    streak_str = f"STREAK {data.longest_streak:02d}D"

    screen_layers.extend([
        render_pixel_text(score_str, scr_x + 18, hud_y, 1.5, th["hud_primary"], align="left"),
        render_pixel_text(title_str, scr_x + scr_w / 2.0, hud_y, 1.5, th["hud_accent"], align="center"),
        render_pixel_text(streak_str, scr_x + scr_w - 58, hud_y, 1.5, th["hud_secondary"], align="right"),
        # 3 mini ship life icons top-right
        f'<use xlink:href="#life" x="{scr_x + scr_w - 48:.1f}" y="{hud_y + 2:.1f}"/>',
        f'<use xlink:href="#life" x="{scr_x + scr_w - 35:.1f}" y="{hud_y + 2:.1f}"/>',
        f'<use xlink:href="#life" x="{scr_x + scr_w - 22:.1f}" y="{hud_y + 2:.1f}"/>',
        # Crisp pixel divider line
        f'<line x1="{scr_x + 12}" y1="{scr_y + 30}" x2="{scr_x + scr_w - 12}" y2="{scr_y + 30}" stroke="{th["divider"]}" stroke-width="1.5" stroke-dasharray="6 4"/>',
    ])

    # Mystery UFO flying across top lane
    screen_layers.append('<g class="ufo"><use xlink:href="#ufo"/></g>')

    # Empty day subtle grid dots + Active Commit Invaders
    empty_dots: List[str] = []
    invader_uses: List[str] = []
    for cell in render_cells:
        cx = grid_x + cell.col * cell_w + cell_w / 2.0
        cy = grid_y + cell.row * cell_h + cell_h / 2.0
        if cell.level == 0:
            empty_dots.append(f'<rect x="{cx - 1:.1f}" y="{cy - 1:.1f}" width="2" height="2"/>')
        else:
            cls = f"a{cell.col}_{cell.row}"
            invader_uses.append(
                f'<use xlink:href="#al{cell.level}" x="{cx:.1f}" y="{cy:.1f}" class="{cls}"/>'
            )

    screen_layers.append(
        f'<g fill="{th["empty_dot"]}" shape-rendering="crispEdges">{"".join(empty_dots)}</g>'
    )
    fleet_filter = ' filter="url(#neonGlow)"' if not is_gameboy else ""
    screen_layers.append(f'<g class="fleet"{fleet_filter}>{"".join(invader_uses)}</g>')

    # 4 Classic Defense Bunkers
    bunker_positions = [
        grid_x + grid_w * 0.14,
        grid_x + grid_w * 0.38,
        grid_x + grid_w * 0.62,
        grid_x + grid_w * 0.86,
    ]
    bunkers_svg = "".join(
        f'<use xlink:href="#bunker" x="{bx:.1f}" y="{bunker_y:.1f}"/>'
        for bx in bunker_positions
    )
    screen_layers.append(f'<g opacity="0.88">{bunkers_svg}</g>')

    # Pooled Lasers, Explosions, Boss Sparks, and Player Ship
    lasers_svg = "".join(
        f'<g class="l{i}"><use xlink:href="#laser"/></g>'
        for i, p in enumerate(laser_pools) if p
    )
    booms_svg = "".join(
        f'<g class="b{i}"><use xlink:href="#boom"/></g>'
        for i, p in enumerate(boom_pools) if p
    )
    sparks_svg = "".join(
        f'<g class="sp{i}"><use xlink:href="#spark"/></g>'
        for i, p in enumerate(spark_pools) if p
    )
    screen_layers.append(lasers_svg)
    screen_layers.append(booms_svg)
    screen_layers.append(sparks_svg)
    screen_layers.append(f'<g class="ship"{fleet_filter}><use xlink:href="#ship"/></g>')

    # Wave Clear celebration overlay (flashes cleanly right before next wave resets)
    banner_x = scr_x + scr_w / 2.0
    banner_y = grid_y + 42.0
    screen_layers.append(
        f'<g class="wave-clear">'
        f'<rect x="{banner_x - 135:.1f}" y="{banner_y - 12:.1f}" width="270" height="44" rx="4" '
        f'fill="{th["screen_bg"]}" stroke="{th["hud_accent"]}" stroke-width="2"/>'
        f'{render_pixel_text("WAVE CLEARED!", banner_x, banner_y + 1, 2.2, th["hud_accent"], align="center")}'
        f'</g>'
    )

    # Bottom Ground Line & Arcade Status Bar
    ground_y = scr_y + scr_h - 20
    footer_y = ground_y + 6
    screen_layers.extend([
        f'<line x1="{scr_x + 12}" y1="{ground_y}" x2="{scr_x + scr_w - 12}" y2="{ground_y}" stroke="{th["ground"]}" stroke-width="2"/>',
        render_pixel_text(f"ACTIVE DAYS {data.active_days:03d}", scr_x + 18, footer_y, 1.2, th["hud_secondary"], align="left"),
        render_pixel_text("COMMIT INVADERS", scr_x + scr_w / 2.0, footer_y, 1.2, th["hud_primary"], align="center"),
        f'<g class="blink">{render_pixel_text("INSERT COIN", scr_x + scr_w - 18, footer_y, 1.2, th["hud_accent"], align="right")}</g>',
    ])

    # CRT Scanlines / Game Boy LCD overlay
    scanlines_overlay = (
        f'<rect x="{scr_x}" y="{scr_y}" width="{scr_w}" height="{scr_h}" '
        f'fill="url(#scanlines)" pointer-events="none"/>'
    )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="GitHub Commit Invaders — {data.username}">'
        f'<style>{"".join(css_rules)}</style>'
        f'<defs>{"".join(defs_sprites)}</defs>'
        f'{"".join(bezel_parts)}'
        f'<g clip-path="url(#screenClip)">'
        f'{"".join(screen_layers)}'
        f'{scanlines_overlay}'
        f'</g>'
        f'</svg>'
    )
    return svg


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Generate retro Space Invaders SVGs from GitHub commits.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", ""), help="GitHub username")
    parser.add_argument("--out-dir", default="dist", help="Output directory for generated SVGs")
    parser.add_argument("--demo", action="store_true", help="Use realistic demo data instead of calling GitHub API")
    parser.add_argument("--strict", action="store_true", help="Always render only raw commit cells without sparse arcade formation")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for demo mode")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    username = args.username.strip() or os.environ.get("GITHUB_REPOSITORY_OWNER", "").strip() or "octocat"

    if args.demo or not token:
        if not args.demo:
            print("No GITHUB_TOKEN found — generating with demo contribution data.", file=sys.stderr)
        data = generate_demo_contributions(username=username, seed=args.seed)
    else:
        print(f"Fetching contributions for @{username} via GitHub GraphQL API...")
        data = fetch_github_contributions(username=username, token=token)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    dark_svg = build_svg(data, theme_name="dark", strict=args.strict)
    light_svg = build_svg(data, theme_name="light", strict=args.strict)

    dark_path = out_dir / "commit-invaders-dark.svg"
    light_path = out_dir / "commit-invaders-light.svg"

    dark_path.write_text(dark_svg, encoding="utf-8")
    light_path.write_text(light_svg, encoding="utf-8")

    print(
        f"Generated SVGs for @{data.username} "
        f"({data.total_commits} commits, {data.active_days} active days, {data.longest_streak}d streak):"
    )
    print(f"  - {dark_path} ({len(dark_svg) / 1024:.1f} KB)")
    print(f"  - {light_path} ({len(light_svg) / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

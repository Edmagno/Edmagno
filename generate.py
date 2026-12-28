#!/usr/bin/env python3
"""
GitHub RPG Hero Battle — 16-bit SNES & Game Boy SVG Generator

Fetches your real GitHub stats (commits, public repos, streak, last 26 weeks
contribution grid) via GitHub GraphQL API and renders an animated turn-based
16-bit RPG battle scene (zero external dependencies):
  - dist/rpg-hero-dark.svg   (SNES Final Fantasy / Chrono Trigger style)
  - dist/rpg-hero-light.svg  (Game Boy / Pokémon DMG 4-shade style)
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


# ---------------------------------------------------------------------------
# 5x7 Crisp Retro Pixel Font (zero external font dependencies)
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
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    ".": [".....", ".....", ".....", ".....", ".....", "..#..", "..#.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "%": ["##..#", "##.#.", "..#..", ".#...", "#..##", "#..##", "....."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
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
    shadow: str = "",
) -> str:
    clean = text.upper()
    char_step = (5 + letter_spacing) * scale
    total_w = max(0.0, len(clean) * char_step - letter_spacing * scale)

    if align == "center":
        start_x = x - total_w / 2.0
    elif align == "right":
        start_x = x - total_w
    else:
        start_x = x

    def build_rects(dx: float, dy: float) -> str:
        rects: List[str] = []
        for idx, ch in enumerate(clean):
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            gx = start_x + dx + idx * char_step
            for r, row_str in enumerate(glyph):
                c = 0
                while c < len(row_str):
                    if row_str[c] == "#":
                        start = c
                        while c < len(row_str) and row_str[c] == "#":
                            c += 1
                        rects.append(
                            f'<rect x="{gx + start * scale:.2f}" y="{y + dy + r * scale:.2f}" '
                            f'width="{(c - start) * scale:.2f}" height="{scale:.2f}"/>'
                        )
                    else:
                        c += 1
        return "".join(rects)

    out = ""
    if shadow:
        out += f'<g fill="{shadow}" shape-rendering="crispEdges">{build_rects(scale * 0.75, scale * 0.75)}</g>'
    out += f'<g fill="{fill}" shape-rendering="crispEdges">{build_rects(0.0, 0.0)}</g>'
    return out


def render_multicolor_sprite(
    grid: List[str],
    palette: Dict[str, str],
    pixel_size: float = 4.0,
    x: float = 0.0,
    y: float = 0.0,
    centered: bool = False,
) -> str:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    ox = x - (cols * pixel_size) / 2.0 if centered else x
    oy = y - (rows * pixel_size) / 2.0 if centered else y

    by_color: Dict[str, List[str]] = {}
    for r, line in enumerate(grid):
        c = 0
        while c < len(line):
            ch = line[c]
            if ch != "." and ch in palette:
                start = c
                while c < len(line) and line[c] == ch:
                    c += 1
                by_color.setdefault(palette[ch], []).append(
                    f'<rect x="{ox + start * pixel_size:.2f}" y="{oy + r * pixel_size:.2f}" '
                    f'width="{(c - start) * pixel_size:.2f}" height="{pixel_size:.2f}"/>'
                )
            else:
                c += 1

    return "".join(
        f'<g fill="{color}" shape-rendering="crispEdges">{"".join(rects)}</g>'
        for color, rects in by_color.items()
    )


# ---------------------------------------------------------------------------
# 16-bit Pixel Art Sprites
# ---------------------------------------------------------------------------

HERO_DATA_MAGE = [
    ".....kkk........",
    "....kbbbk.......",
    "...kbbbbbk..ko..",
    "..kbbbbbbbk.kco.",
    ".kgggggggggk.ko.",
    "..ksssssssk..kd.",
    "..kskeekssk..kd.",
    "..ksssssssk..kd.",
    ".kppkbbbkppk.kd.",
    "kppkbbgbbkppkkd.",
    "kppkbbgbbksskkd.",
    "kp.kbbbbbkk..kd.",
    "...kbbkbbk...kd.",
    "...kbbkbbk...kd.",
    "..kdddkdddk..kd.",
    "..kkkk.kkkk..kk.",
]

HERO_PALETTE_SNES = {
    "k": "#090d1a",
    "b": "#2563eb",
    "p": "#7c3aed",
    "g": "#facc15",
    "s": "#fed7aa",
    "e": "#0f172a",
    "d": "#92400e",
    "o": "#38bdf8",
    "c": "#e0f2fe",
}

HERO_PALETTE_GB = {
    "k": "#0f380f",
    "b": "#306230",
    "p": "#0f380f",
    "g": "#8bac0f",
    "s": "#9bbc0f",
    "e": "#0f380f",
    "d": "#0f380f",
    "o": "#306230",
    "c": "#9bbc0f",
}

BOSS_NULL_DRAGON = [
    "....kk......kk..kk..",
    "...kggk....krrkkrrk.",
    "..krrrrk..krrrrrrrrk",
    ".krrkkrrkkrrrrrrrrk.",
    "krrkyykrrrrrrkkrrrk.",
    "krrrrrrrrrrrk..krrk.",
    ".kkkrrrrrrrk....kk..",
    "...kwwkrrrrk........",
    "....kkkryyrrkk......",
    "......kryyyrrrk.....",
    ".....krrryyrrrrkk...",
    "....krrrrryrrrrrrk..",
    "....krrkkrrrrkkrrk..",
    "...kggk..krrk..kggk.",
    "...kkk...kggk...kkk.",
    ".........kkkk.......",
]

DRAGON_PALETTE_SNES = {
    "k": "#090d1a",
    "r": "#e11d48",
    "g": "#fbbf24",
    "y": "#fde047",
    "w": "#f8fafc",
}

DRAGON_PALETTE_GB = {
    "k": "#0f380f",
    "r": "#306230",
    "g": "#0f380f",
    "y": "#8bac0f",
    "w": "#9bbc0f",
}

SPELL_BOLT = [
    "..oooo....",
    ".occccooo.",
    "ocwwwwccco",
    "ocwwwwccco",
    ".occccooo.",
    "..oooo....",
]
SPELL_PALETTE_SNES = {"o": "#06b6d4", "c": "#67e8f9", "w": "#ffffff"}
SPELL_PALETTE_GB = {"o": "#0f380f", "c": "#306230", "w": "#9bbc0f"}

BOSS_FIREBALL = [
    "...rrr...",
    ".rryyyrr.",
    "rrywwwyrr",
    "rrywwwyrr",
    ".rryyyrr.",
    "...rrr...",
    "....r....",
]
FIRE_PALETTE_SNES = {"r": "#f97316", "y": "#facc15", "w": "#fef9c3"}
FIRE_PALETTE_GB = {"r": "#0f380f", "y": "#306230", "w": "#9bbc0f"}

IMPACT_BURST = [
    ".....w.....",
    "..y..w..y..",
    "...y.w.y...",
    "....ywy....",
    ".yy.www.yy.",
    "wwwwwwwwwww",
    ".yy.www.yy.",
    "....ywy....",
    "...y.w.y...",
    "..y..w..y..",
    ".....w.....",
]
IMPACT_PALETTE_SNES = {"w": "#ffffff", "y": "#facc15"}
IMPACT_PALETTE_GB = {"w": "#0f380f", "y": "#306230"}


# ---------------------------------------------------------------------------
# RPG UI Window & Bar Helpers
# ---------------------------------------------------------------------------

def render_rpg_window(x: float, y: float, w: float, h: float, mode: str = "dark") -> str:
    if mode == "light":
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#9bbc0f" stroke="#0f380f" stroke-width="3"/>'
            f'<rect x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" rx="2" fill="none" stroke="#306230" stroke-width="1.5"/>'
        )
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#ffBoxGrad)" stroke="#e2e8f0" stroke-width="2.5"/>'
        f'<rect x="{x + 3.5}" y="{y + 3.5}" width="{w - 7}" height="{h - 7}" rx="3.5" fill="none" stroke="#60a5fa" stroke-width="1" opacity="0.65"/>'
    )


def render_stat_bar(
    x: float,
    y: float,
    w: float,
    h: float,
    ratio: float,
    fill_color: str,
    bg_color: str,
    border_color: str,
    bar_class: str = "",
) -> str:
    clamped = max(0.0, min(1.0, ratio))
    inner_w = max(0.0, (w - 4) * clamped)
    cls_attr = f' class="{bar_class}"' if bar_class else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg_color}" stroke="{border_color}" stroke-width="1.5" shape-rendering="crispEdges"/>'
        f'<rect x="{x + 2}" y="{y + 2}" width="{inner_w:.1f}" height="{h - 4}" fill="{fill_color}"{cls_attr} shape-rendering="crispEdges"/>'
    )


# ---------------------------------------------------------------------------
# GitHub GraphQL Data Fetcher
# ---------------------------------------------------------------------------

@dataclass
class HeroStats:
    username: str
    hero_class: str
    commits: int
    repos: int
    streak: int
    level: int
    xp_ratio: float
    recent_grid: List[List[int]]  # 26 cols x 7 rows (0..4)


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


def fetch_github_stats(username: str, token: str, hero_class: str = "DATA MAGE") -> HeroStats:
    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(privacy: PUBLIC) {
          totalCount
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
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
            "User-Agent": "github-rpg-hero-battle/1.0",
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

    repos = int(user_node["repositories"]["totalCount"])
    cal = user_node["contributionsCollection"]["contributionCalendar"]
    commits = int(cal["totalContributions"])
    weeks = cal["weeks"]

    flat_counts = [int(d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    streak = compute_longest_streak(flat_counts)

    # Last 26 weeks (6 months) for the Commit Dungeon Mini-Map
    recent_weeks = weeks[-26:]
    recent_grid: List[List[int]] = []
    for w in recent_weeks:
        col = [0] * 7
        for d in w["contributionDays"]:
            wd = int(d["weekday"])
            if 0 <= wd < 7:
                col[wd] = level_from_github_enum(d.get("contributionLevel", ""), int(d["contributionCount"]))
        recent_grid.append(col)
    while len(recent_grid) < 26:
        recent_grid.insert(0, [0] * 7)

    # RPG Level & XP calculation
    xp_per_level = 25
    level = max(1, min(99, 5 + repos + commits // xp_per_level))
    xp_ratio = max(0.18, (commits % xp_per_level) / float(xp_per_level))

    return HeroStats(
        username=username,
        hero_class=hero_class,
        commits=commits,
        repos=repos,
        streak=streak,
        level=level,
        xp_ratio=xp_ratio,
        recent_grid=recent_grid,
    )


def build_demo_stats(username: str = "Edmagno", hero_class: str = "DATA MAGE") -> HeroStats:
    rng = random.Random(77)
    grid = [
        [
            0 if rng.random() < 0.35 else rng.choices([1, 2, 3, 4], weights=[40, 32, 18, 10])[0]
            for _ in range(7)
        ]
        for _ in range(26)
    ]
    return HeroStats(
        username=username,
        hero_class=hero_class,
        commits=182,
        repos=7,
        streak=9,
        level=19,
        xp_ratio=0.72,
        recent_grid=grid,
    )


# ---------------------------------------------------------------------------
# SVG Builder
# ---------------------------------------------------------------------------

def build_hero_battle_svg(stats: HeroStats, mode: str = "dark") -> str:
    is_light = mode == "light"
    w, h = 880, 340

    if is_light:
        bg_top, bg_bot = "#9bbc0f", "#8bac0f"
        floor_fill, floor_line = "#8bac0f", "#306230"
        plat_fill, plat_stroke = "#8bac0f", "#0f380f"
        txt_main, txt_sub, txt_accent, txt_shadow = "#0f380f", "#306230", "#0f380f", ""
        hp_hero_col, mp_col, xp_col, hp_boss_col = "#0f380f", "#306230", "#0f380f", "#0f380f"
        bar_bg, bar_border = "#9bbc0f", "#0f380f"
        shield_col, crit_col = "#0f380f", "#0f380f"
        hero_pal, dragon_pal = HERO_PALETTE_GB, DRAGON_PALETTE_GB
        spell_pal, fire_pal, impact_pal = SPELL_PALETTE_GB, FIRE_PALETTE_GB, IMPACT_PALETTE_GB
        map_cols = ["#8bac0f", "#4e7a27", "#306230", "#1d4b1d", "#0f380f"]
    else:
        bg_top, bg_bot = "#0b1026", "#171f3e"
        floor_fill, floor_line = "#131a33", "#26335e"
        plat_fill, plat_stroke = "#1d274b", "#38bdf8"
        txt_main, txt_sub, txt_accent, txt_shadow = "#f8fafc", "#93c5fd", "#facc15", "#090d1a"
        hp_hero_col, mp_col, xp_col, hp_boss_col = "#22c55e", "#38bdf8", "#facc15", "#f43f5e"
        bar_bg, bar_border = "#090d1a", "#cbd5e1"
        shield_col, crit_col = "#38bdf8", "#facc15"
        hero_pal, dragon_pal = HERO_PALETTE_SNES, DRAGON_PALETTE_SNES
        spell_pal, fire_pal, impact_pal = SPELL_PALETTE_SNES, FIRE_PALETTE_SNES, IMPACT_PALETTE_SNES
        map_cols = ["#172554", "#15803d", "#22c55e", "#38bdf8", "#facc15"]

    dur = 7.6
    crit_dmg = 32 + stats.level * 2

    css = f"""
    .hero-anim {{ animation: heroAct {dur}s linear infinite; }}
    @keyframes heroAct {{
      0%   {{ transform: translate(0px, 0px); }}
      14%  {{ transform: translate(0px, -2px); }}
      20%  {{ transform: translate(30px, -3px); }}
      30%  {{ transform: translate(30px, -1px); }}
      38%  {{ transform: translate(0px, 0px); }}
      66%  {{ transform: translate(0px, -2px); }}
      70%  {{ transform: translate(-6px, 0px); }}
      76%  {{ transform: translate(0px, 0px); }}
      100% {{ transform: translate(0px, 0px); }}
    }}

    .boss-anim {{ animation: bossAct {dur}s linear infinite; }}
    @keyframes bossAct {{
      0%   {{ transform: translate(0px, 0px); opacity: 1; }}
      16%  {{ transform: translate(0px, -4px); opacity: 1; }}
      35%  {{ transform: translate(0px, 0px); opacity: 1; }}
      37%  {{ transform: translate(10px, -2px); opacity: 0.35; }}
      39%  {{ transform: translate(-4px, 0px); opacity: 1; }}
      41%  {{ transform: translate(8px, -2px); opacity: 0.35; }}
      44%  {{ transform: translate(0px, 0px); opacity: 1; }}
      58%  {{ transform: translate(-18px, -3px); opacity: 1; }}
      66%  {{ transform: translate(0px, 0px); opacity: 1; }}
      84%  {{ transform: translate(0px, -4px); opacity: 1; }}
      100% {{ transform: translate(0px, 0px); opacity: 1; }}
    }}

    .spell-shot {{ animation: spellFly {dur}s linear infinite; }}
    @keyframes spellFly {{
      0%   {{ transform: translate(234px, 152px); opacity: 0; }}
      22%  {{ transform: translate(234px, 152px); opacity: 0; }}
      24%  {{ transform: translate(244px, 152px); opacity: 1; }}
      35%  {{ transform: translate(620px, 148px); opacity: 1; }}
      36%  {{ transform: translate(626px, 148px); opacity: 0; }}
      100% {{ transform: translate(626px, 148px); opacity: 0; }}
    }}

    .impact-fx {{ animation: impactPop {dur}s linear infinite; }}
    @keyframes impactPop {{
      0%, 34% {{ transform: translate(650px, 148px) scale(0.5); opacity: 0; }}
      36%     {{ transform: translate(650px, 148px) scale(1.15); opacity: 1; }}
      43%     {{ transform: translate(650px, 148px) scale(1.3); opacity: 0.9; }}
      46%     {{ transform: translate(650px, 148px) scale(1.0); opacity: 0; }}
      100%    {{ transform: translate(650px, 148px) scale(1.0); opacity: 0; }}
    }}

    .dmg-float {{ animation: dmgRise {dur}s ease-out infinite; }}
    @keyframes dmgRise {{
      0%, 35% {{ transform: translate(0px, 10px); opacity: 0; }}
      37%     {{ transform: translate(0px, 0px); opacity: 1; }}
      52%     {{ transform: translate(0px, -22px); opacity: 1; }}
      57%     {{ transform: translate(0px, -28px); opacity: 0; }}
      100%    {{ transform: translate(0px, -28px); opacity: 0; }}
    }}

    .boss-hp-drop {{
      transform-box: fill-box;
      transform-origin: left center;
      animation: hpDrop {dur}s linear infinite;
    }}
    @keyframes hpDrop {{
      0%, 36% {{ transform: scaleX(1.0); }}
      44%, 92% {{ transform: scaleX(0.44); }}
      100%    {{ transform: scaleX(1.0); }}
    }}

    .fire-shot {{ animation: fireFly {dur}s linear infinite; }}
    @keyframes fireFly {{
      0%, 58% {{ transform: translate(612px, 152px); opacity: 0; }}
      60%     {{ transform: translate(604px, 152px); opacity: 1; }}
      69%     {{ transform: translate(244px, 152px); opacity: 1; }}
      70%     {{ transform: translate(236px, 152px); opacity: 0; }}
      100%    {{ transform: translate(236px, 152px); opacity: 0; }}
    }}

    .shield-fx {{ animation: shieldFlash {dur}s linear infinite; }}
    @keyframes shieldFlash {{
      0%, 66% {{ opacity: 0; }}
      68%, 78% {{ opacity: 0.92; }}
      82%, 100% {{ opacity: 0; }}
    }}

    .dlg-1 {{ animation: dlg1 {dur}s steps(1, end) infinite; }}
    @keyframes dlg1 {{ 0% {{ opacity: 1; }} 36% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
    .dlg-2 {{ animation: dlg2 {dur}s steps(1, end) infinite; }}
    @keyframes dlg2 {{ 0% {{ opacity: 0; }} 36% {{ opacity: 1; }} 68% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
    .dlg-3 {{ animation: dlg3 {dur}s steps(1, end) infinite; }}
    @keyframes dlg3 {{ 0% {{ opacity: 0; }} 68% {{ opacity: 1; }} 100% {{ opacity: 1; }} }}

    .blink {{ animation: blink 0.9s steps(2, end) infinite; }}
    @keyframes blink {{ 0% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
    """

    bg_elems: List[str] = [f'<rect width="{w}" height="{h}" rx="12" fill="url(#skyGrad)"/>']
    if not is_light:
        rng_s = random.Random(16)
        stars = "".join(
            f'<rect x="{rng_s.uniform(14, w - 14):.1f}" y="{rng_s.uniform(12, 130):.1f}" '
            f'width="{1.5 if i % 3 else 2.2}" height="{1.5 if i % 3 else 2.2}" '
            f'fill="#94a3b8" opacity="{0.35 if i % 2 else 0.7}"/>'
            for i in range(44)
        )
        bg_elems.append(f'<g shape-rendering="crispEdges">{stars}</g>')
        bg_elems.append(
            '<path d="M0 140 H60 V115 H78 V126 H94 V115 H112 V140 H320 V120 H340 V140 H540 V110 H560 V124 H578 V110 H598 V140 H880 V224 H0 Z" '
            'fill="#111730" opacity="0.75"/>'
        )
    bg_elems.append(f'<rect x="0" y="168" width="{w}" height="62" fill="{floor_fill}"/>')
    bg_elems.append(f'<line x1="0" y1="168" x2="{w}" y2="168" stroke="{floor_line}" stroke-width="2"/>')
    for gx in range(40, w, 80):
        bg_elems.append(f'<line x1="{gx}" y1="168" x2="{gx - 35}" y2="230" stroke="{floor_line}" stroke-width="1" opacity="0.45"/>')

    bg_elems.append(
        f'<ellipse cx="196" cy="200" rx="64" ry="13" fill="{plat_fill}" stroke="{plat_stroke}" stroke-width="2" opacity="0.85"/>'
        f'<ellipse cx="672" cy="199" rx="78" ry="15" fill="{plat_fill}" stroke="{plat_stroke}" stroke-width="2" opacity="0.85"/>'
    )

    hp_ratio = min(1.0, 0.72 + stats.streak * 0.03)
    mp_ratio = min(1.0, 0.55 + stats.repos * 0.05)

    hero_box = [
        render_rpg_window(18, 16, 286, 86, mode=mode),
        render_pixel_text(stats.username[:13], 32, 27, 1.8, txt_main, shadow=txt_shadow),
        render_pixel_text(f"LV.{stats.level:02d}", 290, 27, 1.8, txt_accent, align="right", shadow=txt_shadow),
        render_pixel_text(stats.hero_class, 32, 45, 1.2, txt_sub, shadow=txt_shadow),
        render_pixel_text("HP", 32, 60, 1.2, txt_main),
        render_stat_bar(52, 59, 96, 10, hp_ratio, hp_hero_col, bar_bg, bar_border),
        render_pixel_text("MP", 162, 60, 1.2, txt_main),
        render_stat_bar(182, 59, 106, 10, mp_ratio, mp_col, bar_bg, bar_border),
        render_pixel_text("XP", 32, 77, 1.2, txt_accent),
        render_stat_bar(52, 76, 176, 10, stats.xp_ratio, xp_col, bar_bg, bar_border),
        render_pixel_text(f"{int(stats.xp_ratio * 100)}%", 290, 77, 1.2, txt_sub, align="right"),
    ]

    boss_box = [
        render_rpg_window(574, 16, 288, 72, mode=mode),
        render_pixel_text("NULL DRAGON", 588, 27, 1.8, txt_main, shadow=txt_shadow),
        render_pixel_text("LV.42", 848, 27, 1.8, hp_boss_col if not is_light else txt_main, align="right", shadow=txt_shadow),
        render_pixel_text("HP", 588, 48, 1.3, txt_main),
        render_stat_bar(612, 46, 236, 12, 1.0, hp_boss_col, bar_bg, bar_border, bar_class="boss-hp-drop"),
        render_pixel_text("WEAKNESS: CLEAN SQL", 588, 66, 1.15, txt_sub),
    ]

    hero_sprite = render_multicolor_sprite(HERO_DATA_MAGE, hero_pal, pixel_size=4.5, x=158, y=126)
    boss_sprite = render_multicolor_sprite(BOSS_NULL_DRAGON, dragon_pal, pixel_size=5.0, x=620, y=116)
    spell_sprite = render_multicolor_sprite(SPELL_BOLT, spell_pal, pixel_size=3.4, x=0, y=0, centered=True)
    fire_sprite = render_multicolor_sprite(BOSS_FIREBALL, fire_pal, pixel_size=3.2, x=0, y=0, centered=True)
    impact_sprite = render_multicolor_sprite(IMPACT_BURST, impact_pal, pixel_size=3.8, x=0, y=0, centered=True)

    combat_layer = [
        f'<g class="hero-anim">{hero_sprite}</g>',
        f'<g class="boss-anim">{boss_sprite}</g>',
        f'<g class="spell-shot">{spell_sprite}</g>',
        f'<g class="fire-shot">{fire_sprite}</g>',
        f'<g class="impact-fx">{impact_sprite}</g>',
        f'<g class="dmg-float">{render_pixel_text(f"-{crit_dmg} CRIT!", 668, 102, 2.0, crit_col, align="center", shadow=txt_shadow)}</g>',
        (
            f'<g class="shield-fx">'
            f'<path d="M234 128 C252 142, 252 178, 234 194" fill="none" stroke="{shield_col}" stroke-width="4" stroke-dasharray="6 3"/>'
            f'{render_pixel_text("BLOCKED!", 196, 112, 1.4, shield_col, align="center", shadow=txt_shadow)}'
            f'</g>'
        ),
    ]

    dlg_box = [
        render_rpg_window(16, 224, 514, 102, mode=mode),
        (
            f'<g class="dlg-1">'
            f'{render_pixel_text(f"> {stats.username[:12]} CASTED SQL BLAST!", 34, 244, 1.75, txt_main, shadow=txt_shadow)}'
            f'{render_pixel_text("> CHANNELING ANALYTICS PIPELINE...", 34, 272, 1.45, txt_sub, shadow=txt_shadow)}'
            f'{render_pixel_text("TURN 01 // AUTO-SYNCED WITH GITHUB", 34, 300, 1.15, txt_accent)}'
            f'</g>'
        ),
        (
            f'<g class="dlg-2">'
            f'{render_pixel_text(f"> CRITICAL HIT! -{crit_dmg} DMG TO BOSS!", 34, 244, 1.75, txt_accent, shadow=txt_shadow)}'
            f'{render_pixel_text("> IT WAS SUPER EFFECTIVE!", 34, 272, 1.45, txt_main, shadow=txt_shadow)}'
            f'{render_pixel_text("NULL DRAGON ARMOR SHATTERED!", 34, 300, 1.15, txt_sub)}'
            f'</g>'
        ),
        (
            f'<g class="dlg-3">'
            f'{render_pixel_text("> BLOCKED COUNTER WITH CLEAN CODE!", 34, 244, 1.75, txt_main, shadow=txt_shadow)}'
            f'{render_pixel_text(f"> COMMITS: {stats.commits:03d}  REPOS: {stats.repos:02d}  STREAK: {stats.streak:02d}D", 34, 272, 1.45, txt_accent, shadow=txt_shadow)}'
            f'{render_pixel_text(f"+{max(20, stats.commits * 4)} XP GAINED // NEXT TURN READY", 34, 300, 1.15, txt_sub)}'
            f'</g>'
        ),
        f'<polygon points="504,306 516,306 510,314" fill="{txt_accent}" class="blink"/>',
    ]

    map_rects: List[str] = []
    mx0, my0 = 688, 254
    for col_idx, col_vals in enumerate(stats.recent_grid[:26]):
        for row_idx, lvl in enumerate(col_vals[:7]):
            map_rects.append(
                f'<rect x="{mx0 + col_idx * 6}" y="{my0 + row_idx * 8}" width="4.5" height="6" '
                f'fill="{map_cols[lvl]}" shape-rendering="crispEdges"/>'
            )

    cmd_box = [
        render_rpg_window(540, 224, 324, 102, mode=mode),
        f'<g class="blink">{render_pixel_text(">", 554, 241, 1.5, txt_accent)}</g>',
        render_pixel_text("SQL BLAST", 568, 241, 1.45, txt_main, shadow=txt_shadow),
        render_pixel_text("REFACTOR", 568, 261, 1.45, txt_sub),
        render_pixel_text("DEPLOY", 568, 281, 1.45, txt_sub),
        render_pixel_text("COFFEE", 568, 301, 1.45, txt_sub),
        f'<line x1="676" y1="236" x2="676" y2="314" stroke="{bar_border}" stroke-width="1.5" opacity="0.4"/>',
        render_pixel_text("COMMIT DUNGEON MAP", 688, 239, 1.15, txt_accent),
        f'<g>{"".join(map_rects)}</g>',
    ]

    scanline_opacity = "0.06" if is_light else "0.14"
    scanline_color = "#0f380f" if is_light else "#000000"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="RPG Hero Battle — {stats.username}">'
        f'<style>{css}</style>'
        f'<defs>'
        f'<linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{bg_top}"/><stop offset="100%" stop-color="{bg_bot}"/>'
        f'</linearGradient>'
        f'<linearGradient id="ffBoxGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#173885"/><stop offset="100%" stop-color="#071333"/>'
        f'</linearGradient>'
        f'<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">'
        f'<rect width="4" height="1" fill="{scanline_color}" fill-opacity="{scanline_opacity}"/>'
        f'</pattern>'
        f'<clipPath id="frameClip"><rect width="{w}" height="{h}" rx="12"/></clipPath>'
        f'</defs>'
        f'<g clip-path="url(#frameClip)">'
        f'{"".join(bg_elems)}'
        f'{"".join(hero_box)}'
        f'{"".join(boss_box)}'
        f'{"".join(combat_layer)}'
        f'{"".join(dlg_box)}'
        f'{"".join(cmd_box)}'
        f'<rect width="{w}" height="{h}" fill="url(#scan)" pointer-events="none"/>'
        f'</g>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="none" stroke="{bar_border}" stroke-width="2" opacity="0.7"/>'
        f'</svg>'
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 16-bit RPG Hero Battle SVGs from GitHub stats.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", ""))
    parser.add_argument("--hero-class", default=os.environ.get("HERO_CLASS", "DATA MAGE"))
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    username = args.username.strip() or os.environ.get("GITHUB_REPOSITORY_OWNER", "").strip() or "Edmagno"

    if args.demo or not token:
        if not args.demo:
            print("No GITHUB_TOKEN found — generating with demo stats.", file=sys.stderr)
        stats = build_demo_stats(username=username, hero_class=args.hero_class)
    else:
        print(f"Fetching GitHub stats for @{username}...")
        stats = fetch_github_stats(username=username, token=token, hero_class=args.hero_class)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        svg = build_hero_battle_svg(stats, mode=mode)
        path = out_dir / f"rpg-hero-{mode}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"Generated {path} ({len(svg) / 1024:.1f} KB)")

    print(f"Stats: @{stats.username} | LV.{stats.level} | commits={stats.commits} | repos={stats.repos} | streak={stats.streak}d")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

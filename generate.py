#!/usr/bin/env python3
"""
GitHub Community RPG Boss Raid — Interactive Engine & 16-bit SVG Generator

Visitors click RPG action buttons in README.md (via pre-filled GitHub Issues).
GitHub Actions runs this script to:
  1. Apply the RPG move (attack, sql-blast, refactor, coffee) to boss_state.json
  2. Spawn the next boss with unique pixel art when HP reaches 0
     (NULL DRAGON -> LEGACY HYDRA -> PROD PHANTOM)
  3. Regenerate dist/rpg-boss-dark.svg (SNES 16-bit) & dist/rpg-boss-light.svg (Game Boy)
  4. Update the Hall of Fame table inside README.md between <!-- RPG-HOF:START/END -->
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Dict, List


# ---------------------------------------------------------------------------
# 5x7 Crisp Retro Pixel Font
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
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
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
# 16-bit Sprites (Hero + 3 Unique Raid Bosses!)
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
    "k": "#090d1a", "b": "#2563eb", "p": "#7c3aed", "g": "#facc15",
    "s": "#fed7aa", "e": "#0f172a", "d": "#92400e", "o": "#38bdf8", "c": "#e0f2fe",
}
HERO_PALETTE_GB = {
    "k": "#0f380f", "b": "#306230", "p": "#0f380f", "g": "#8bac0f",
    "s": "#9bbc0f", "e": "#0f380f", "d": "#0f380f", "o": "#306230", "c": "#9bbc0f",
}

# Boss 1: NULL DRAGON (20x16)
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
DRAGON_PAL_SNES = {"k": "#090d1a", "r": "#e11d48", "g": "#fbbf24", "y": "#fde047", "w": "#f8fafc"}

# Boss 2: LEGACY HYDRA (20x16, twin-headed emerald serpent boss)
BOSS_LEGACY_HYDRA = [
    "..kkk.......kkk.....",
    ".kgggk.....kgggk....",
    "kgyyggk...kgyyggk...",
    "kgggggk...kgggggk...",
    ".kkgggk....kkgggk...",
    "...kggk......kggk...",
    "...kgggk....kgggk...",
    "....kgggk..kgggk....",
    ".....kggggggggk.....",
    "....kggyyyyggggkk...",
    "...kgggyyyyggggggk..",
    "...kggggyygggggggk..",
    "....kgggggggggkkggk.",
    "...kppk..kggggk.kk..",
    "...kkk...kpppk......",
    ".........kkkk.......",
]
HYDRA_PAL_SNES = {"k": "#090d1a", "g": "#10b981", "y": "#fde047", "p": "#a855f7"}

# Boss 3: PROD PHANTOM (20x16, hooded spectral glitch boss)
BOSS_PROD_PHANTOM = [
    "......kkkkkkkk......",
    "....kkppppppppkk....",
    "...kppppppppppppk...",
    "..kppkkkkkkkkkkppk..",
    "..kpkcccckkcccckpk..",
    "..kpkcwwckkcwwckpk..",
    "..kppkkkkkkkkkkppk..",
    "...kppppppppppppk...",
    "..kppkppppppppkppk..",
    ".kppk.kppccppk.kppk.",
    ".kpk..kppccppk..kpk.",
    "..k...kppppppk...k..",
    "......kppkkppk......",
    ".....kppk..kppk.....",
    "....kpk......kpk....",
    ".....k........k.....",
]
PHANTOM_PAL_SNES = {"k": "#090d1a", "p": "#7c3aed", "c": "#22d3ee", "w": "#ffffff"}

BOSS_PAL_GB = {"k": "#0f380f", "r": "#306230", "g": "#306230", "p": "#306230", "y": "#8bac0f", "c": "#8bac0f", "w": "#9bbc0f"}

BOSS_ROSTER = [
    {"id": "dragon", "name": "NULL DRAGON", "level": 50, "max_hp": 250, "weakness": "sql-blast", "sprite": BOSS_NULL_DRAGON, "palette": DRAGON_PAL_SNES},
    {"id": "hydra", "name": "LEGACY HYDRA", "level": 65, "max_hp": 320, "weakness": "refactor", "sprite": BOSS_LEGACY_HYDRA, "palette": HYDRA_PAL_SNES},
    {"id": "phantom", "name": "PROD PHANTOM", "level": 80, "max_hp": 400, "weakness": "attack", "sprite": BOSS_PROD_PHANTOM, "palette": PHANTOM_PAL_SNES},
]

SPELL_BOLT = ["..oooo....", ".occccooo.", "ocwwwwccco", "ocwwwwccco", ".occccooo.", "..oooo...."]
SPELL_PAL_SNES = {"o": "#06b6d4", "c": "#67e8f9", "w": "#ffffff"}
SPELL_PAL_GB = {"o": "#0f380f", "c": "#306230", "w": "#9bbc0f"}

IMPACT_BURST = [
    ".....w.....", "..y..w..y..", "...y.w.y...", "....ywy....",
    ".yy.www.yy.", "wwwwwwwwwww", ".yy.www.yy.",
    "....ywy....", "...y.w.y...", "..y..w..y..", ".....w.....",
]
IMPACT_PAL_SNES = {"w": "#ffffff", "y": "#facc15"}
IMPACT_PAL_GB = {"w": "#0f380f", "y": "#306230"}

ICON_SWORD = [".....ww", "....www", "...www.", ".gwww..", "..gg...", ".dg.g..", "dd....."]
ICON_PAL_SNES = {"w": "#e2e8f0", "g": "#facc15", "d": "#92400e"}
ICON_PAL_GB = {"w": "#0f380f", "g": "#306230", "d": "#0f380f"}


# ---------------------------------------------------------------------------
# RPG UI Helpers & Stateful Game Engine
# ---------------------------------------------------------------------------

def render_rpg_window(x: float, y: float, w: float, h: float, mode: str = "dark") -> str:
    if mode == "light":
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#9bbc0f" stroke="#0f380f" stroke-width="3"/>'
            f'<rect x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" rx="2" fill="none" stroke="#306230" stroke-width="1.5"/>'
        )
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#raidBoxGrad)" stroke="#e2e8f0" stroke-width="2.5"/>'
        f'<rect x="{x + 3.5}" y="{y + 3.5}" width="{w - 7}" height="{h - 7}" rx="3.5" fill="none" stroke="#a78bfa" stroke-width="1" opacity="0.65"/>'
    )


def render_stat_bar(x: float, y: float, w: float, h: float, ratio: float, fill_color: str, bg_color: str, border_color: str) -> str:
    clamped = max(0.0, min(1.0, ratio))
    inner_w = max(0.0, (w - 4) * clamped)
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg_color}" stroke="{border_color}" stroke-width="1.5" shape-rendering="crispEdges"/>'
        f'<rect x="{x + 2}" y="{y + 2}" width="{inner_w:.1f}" height="{h - 4}" fill="{fill_color}" shape-rendering="crispEdges"/>'
    )


DEFAULT_STATE = {
    "stage": 1,
    "boss_id": "dragon",
    "boss_name": "NULL DRAGON",
    "boss_level": 50,
    "boss_hp": 212,
    "boss_max_hp": 250,
    "party_buff_atk": 10,
    "bosses_slain": 0,
    "total_turns": 1,
    "last_actor": "Edmagno",
    "recent_party": ["Edmagno"],
    "battle_log": [
        "@EDMAGNO USED SQL BLAST! (-38 HP CRIT!)",
        "A WILD NULL DRAGON APPEARED! (250 HP)",
        "JOIN THE PARTY: CLICK AN ACTION BELOW!",
    ],
    "hall_of_fame": [
        {"user": "Edmagno", "damage": 38, "kills": 0},
    ],
}


def get_boss_def(state: Dict) -> Dict:
    boss_id = state.get("boss_id", "dragon")
    for b in BOSS_ROSTER:
        if b["id"] == boss_id:
            return b
    return BOSS_ROSTER[(int(state.get("stage", 1)) - 1) % len(BOSS_ROSTER)]


def apply_action(state: Dict, action: str, actor: str) -> str:
    clean_actor = re.sub(r"[^A-Za-z0-9_-]", "", actor.strip().lstrip("@"))[:14] or "adventurer"
    turn_num = int(state.get("total_turns", 0)) + 1
    state["total_turns"] = turn_num

    seed_str = f"{clean_actor}:{action}:{state['boss_hp']}:{state['stage']}:{turn_num}"
    roll = int(hashlib.sha256(seed_str.encode()).hexdigest()[:8], 16) % 100
    buff = int(state.get("party_buff_atk", 0))
    boss_def = get_boss_def(state)

    if action == "coffee":
        gain = 10 + (roll % 8)
        state["party_buff_atk"] = min(35, buff + gain)
        log_line = f"@{clean_actor.upper()} USED COFFEE BUFF! (+{gain} PARTY ATK)"
        comment = (
            f"☕ **@{clean_actor}** serviu café para a party!\n\n"
            f"- **Buff ativo da Party:** `+{state['party_buff_atk']} ATK`\n"
            f"- **Boss atual:** `{state['boss_name']}` (`{state['boss_hp']} / {state['boss_max_hp']} HP`)\n\n"
            f"Volte ao [perfil](https://github.com/Edmagno) para ver o arena atualizado!"
        )
    else:
        base_map = {"attack": 22, "sql-blast": 27, "refactor": 25}
        label_map = {"attack": "SWORD SLASH", "sql-blast": "SQL BLAST", "refactor": "REFACTOR"}
        base = base_map.get(action, 20)
        is_weak = action == boss_def["weakness"]
        is_crit = roll < 26
        dmg = base + (roll % 12) + buff
        if is_weak:
            dmg += 8
        if is_crit:
            dmg = int(dmg * 1.35)

        state["party_buff_atk"] = max(0, buff - 5)
        state["boss_hp"] = max(0, int(state["boss_hp"]) - dmg)
        tag = " CRIT!" if is_crit else (" SUPER!" if is_weak else "")
        move_name = label_map.get(action, "ATTACK")
        log_line = f"@{clean_actor.upper()} USED {move_name}! (-{dmg} HP{tag})"

        comment = (
            f"⚔️ **@{clean_actor}** usou **{move_name}** e causou **-{dmg} HP**{tag} em **{state['boss_name']}**!\n\n"
            f"- **HP restante:** `{state['boss_hp']} / {state['boss_max_hp']} HP`"
        )

        hof = {row["user"].lower(): row for row in state.get("hall_of_fame", [])}
        entry = hof.get(clean_actor.lower(), {"user": clean_actor, "damage": 0, "kills": 0})
        entry["user"] = clean_actor
        entry["damage"] = int(entry["damage"]) + dmg

        if state["boss_hp"] == 0:
            entry["kills"] = int(entry["kills"]) + 1
            state["bosses_slain"] = int(state.get("bosses_slain", 0)) + 1
            state["stage"] = int(state.get("stage", 1)) + 1
            next_boss = BOSS_ROSTER[(state["stage"] - 1) % len(BOSS_ROSTER)]
            state["boss_id"] = next_boss["id"]
            state["boss_name"] = next_boss["name"]
            state["boss_level"] = next_boss["level"]
            state["boss_hp"] = next_boss["max_hp"]
            state["boss_max_hp"] = next_boss["max_hp"]
            log_line = f"@{clean_actor.upper()} SLAIN BOSS! NEXT: {next_boss['name']}!"
            comment += (
                f"\n\n🏆 **BOSS DERROTADO POR @{clean_actor}!**\n"
                f"Um novo chefão surgiu no **Stage {state['stage']:02d}**: **{next_boss['name']} (LV.{next_boss['level']} · {next_boss['max_hp']} HP)**!"
            )

        comment += "\n\nVolte ao [perfil](https://github.com/Edmagno) para ver o dano aplicado ao vivo!"
        hof[clean_actor.lower()] = entry
        state["hall_of_fame"] = sorted(
            hof.values(), key=lambda r: (int(r["kills"]), int(r["damage"])), reverse=True
        )[:8]

    state["last_actor"] = clean_actor
    party = [u for u in state.get("recent_party", []) if u.lower() != clean_actor.lower()]
    state["recent_party"] = ([clean_actor] + party)[:3]
    state["battle_log"] = ([log_line] + state.get("battle_log", []))[:3]
    return comment


def update_readme_hof(readme_path: Path, state: Dict) -> None:
    if not readme_path.exists():
        return
    content = readme_path.read_text(encoding="utf-8")
    start_marker = "<!-- RPG-HOF:START -->"
    end_marker = "<!-- RPG-HOF:END -->"
    if start_marker not in content or end_marker not in content:
        return

    rows = [
        f"**Stage {int(state.get('stage', 1)):02d}** · Boss atual: **`{state['boss_name']}`** (`{state['boss_hp']} / {state['boss_max_hp']} HP`) · Buff da Party: **`+{state.get('party_buff_atk', 0)} ATK`** · Bosses derrotados: **`{state.get('bosses_slain', 0)}`**",
        "",
        "| # | Aventureiro | Dano Total | Bosses Derrotados |",
        "| :---: | :--- | :---: | :---: |",
    ]
    hof = state.get("hall_of_fame", [])
    medals = ["🥇", "🥈", "🥉"]
    for idx, entry in enumerate(hof[:5]):
        rank = medals[idx] if idx < 3 else str(idx + 1)
        user = entry["user"]
        rows.append(f"| {rank} | [@{user}](https://github.com/{user}) | `{entry['damage']} HP` | `{entry['kills']}` |")

    block = f"{start_marker}\n" + "\n".join(rows) + f"\n{end_marker}"
    updated = re.sub(
        rf"{re.escape(start_marker)}.*?{re.escape(end_marker)}",
        block,
        content,
        flags=re.DOTALL,
    )
    readme_path.write_text(updated, encoding="utf-8")


# ---------------------------------------------------------------------------
# SVG Builder (Dark SNES 16-bit & Light Game Boy)
# ---------------------------------------------------------------------------

def build_boss_raid_svg(state: Dict, mode: str = "dark") -> str:
    is_light = mode == "light"
    w, h = 880, 340
    boss_def = get_boss_def(state)

    if is_light:
        bg_top, bg_bot = "#9bbc0f", "#8bac0f"
        floor_fill, floor_line = "#8bac0f", "#306230"
        txt_main, txt_sub, txt_accent, txt_shadow = "#0f380f", "#306230", "#0f380f", ""
        hp_boss_col, buff_col = "#0f380f", "#306230"
        bar_bg, bar_border = "#9bbc0f", "#0f380f"
        hero_pal, boss_pal = HERO_PALETTE_GB, BOSS_PAL_GB
        spell_pal, impact_pal, icon_pal = SPELL_PAL_GB, IMPACT_PAL_GB, ICON_PAL_GB
    else:
        bg_top, bg_bot = "#14091f", "#1e1035"
        floor_fill, floor_line = "#1b1030", "#4c1d95"
        txt_main, txt_sub, txt_accent, txt_shadow = "#f8fafc", "#c4b5fd", "#facc15", "#090612"
        hp_boss_col, buff_col = "#f43f5e", "#38bdf8"
        bar_bg, bar_border = "#090612", "#e2e8f0"
        hero_pal, boss_pal = HERO_PALETTE_SNES, boss_def["palette"]
        spell_pal, impact_pal, icon_pal = SPELL_PAL_SNES, IMPACT_PAL_SNES, ICON_PAL_SNES

    hp = int(state["boss_hp"])
    max_hp = max(1, int(state["boss_max_hp"]))
    hp_ratio = hp / max_hp
    stage = int(state.get("stage", 1))
    slain = int(state.get("bosses_slain", 0))
    buff = int(state.get("party_buff_atk", 0))
    boss_name = str(state["boss_name"])
    boss_lv = int(state["boss_level"])
    party = state.get("recent_party", ["Edmagno"])[:3]
    logs = state.get("battle_log", ["A WILD BOSS APPEARED!"])[:3]

    dur = 5.2
    css = f"""
    .raid-hero {{ animation: raidHero {dur}s linear infinite; }}
    @keyframes raidHero {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      20% {{ transform: translate(22px, -3px); }}
      32% {{ transform: translate(22px, -1px); }}
      44% {{ transform: translate(0px, 0px); }}
      72% {{ transform: translate(0px, -2px); }}
    }}
    .raid-boss {{ animation: raidBoss {dur}s linear infinite; }}
    @keyframes raidBoss {{
      0%, 100% {{ transform: translate(0px, 0px); opacity: 1; }}
      38% {{ transform: translate(0px, -5px); opacity: 1; }}
      42% {{ transform: translate(9px, -2px); opacity: 0.4; }}
      46% {{ transform: translate(-3px, 0px); opacity: 1; }}
      50% {{ transform: translate(6px, -2px); opacity: 0.45; }}
      54% {{ transform: translate(0px, 0px); opacity: 1; }}
    }}
    .raid-bolt {{ animation: raidBolt {dur}s linear infinite; }}
    @keyframes raidBolt {{
      0%, 24% {{ transform: translate(328px, 162px); opacity: 0; }}
      26% {{ transform: translate(334px, 162px); opacity: 1; }}
      40% {{ transform: translate(612px, 158px); opacity: 1; }}
      42%, 100% {{ transform: translate(618px, 158px); opacity: 0; }}
    }}
    .raid-boom {{ animation: raidBoom {dur}s linear infinite; }}
    @keyframes raidBoom {{
      0%, 39% {{ transform: translate(640px, 156px) scale(0.6); opacity: 0; }}
      42% {{ transform: translate(640px, 156px) scale(1.2); opacity: 1; }}
      52% {{ transform: translate(640px, 156px) scale(1.3); opacity: 0.85; }}
      56%, 100% {{ transform: translate(640px, 156px) scale(1); opacity: 0; }}
    }}
    .blink {{ animation: blink 0.95s steps(2, end) infinite; }}
    @keyframes blink {{ 0% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
    """

    bg_elems = [
        f'<rect width="{w}" height="{h}" rx="12" fill="url(#raidSky)"/>',
        f'<rect x="0" y="178" width="{w}" height="52" fill="{floor_fill}"/>',
        f'<line x1="0" y1="178" x2="{w}" y2="178" stroke="{floor_line}" stroke-width="2"/>',
        f'<ellipse cx="290" cy="206" rx="56" ry="11" fill="{floor_fill}" stroke="{buff_col}" stroke-width="2" opacity="0.8"/>',
        f'<ellipse cx="668" cy="204" rx="84" ry="15" fill="{floor_fill}" stroke="{hp_boss_col}" stroke-width="2" opacity="0.85"/>',
    ]

    top_bar = [
        render_rpg_window(16, 12, 848, 38, mode=mode),
        render_multicolor_sprite(ICON_SWORD, icon_pal, pixel_size=2.6, x=30, y=22),
        render_pixel_text("COMMUNITY BOSS RAID", 56, 25, 1.65, txt_accent, shadow=txt_shadow),
        render_pixel_text(f"STAGE {stage:02d}", 440, 25, 1.65, txt_main, align="center", shadow=txt_shadow),
        render_pixel_text(f"BOSSES SLAIN: {slain:02d}", 846, 25, 1.5, txt_sub, align="right", shadow=txt_shadow),
    ]

    party_lines = "".join(
        render_pixel_text(f"> @{u[:11]}", 32, 88 + idx * 18, 1.3, txt_main if idx == 0 else txt_sub, shadow=txt_shadow)
        for idx, u in enumerate(party)
    )
    party_box = [
        render_rpg_window(18, 60, 198, 118, mode=mode),
        render_pixel_text("ACTIVE PARTY", 32, 70, 1.35, txt_accent, shadow=txt_shadow),
        party_lines,
        render_pixel_text(f"BUFF: +{buff:02d} ATK", 32, 152, 1.25, buff_col, shadow=txt_shadow),
    ]

    hp_bar_x, hp_bar_y, hp_bar_w, hp_bar_h = 468, 94, 376, 16
    seg_ticks = "".join(
        f'<line x1="{hp_bar_x + (hp_bar_w * k / 10):.1f}" y1="{hp_bar_y + 2}" '
        f'x2="{hp_bar_x + (hp_bar_w * k / 10):.1f}" y2="{hp_bar_y + hp_bar_h - 2}" '
        f'stroke="{bar_bg}" stroke-width="1.5" opacity="0.65"/>'
        for k in range(1, 10)
    )
    boss_box = [
        render_rpg_window(452, 60, 410, 62, mode=mode),
        render_pixel_text(f"{boss_name}  LV.{boss_lv}", 468, 71, 1.65, txt_main, shadow=txt_shadow),
        render_pixel_text(f"{hp} / {max_hp} HP", 846, 72, 1.45, txt_accent, align="right", shadow=txt_shadow),
        render_stat_bar(hp_bar_x, hp_bar_y, hp_bar_w, hp_bar_h, hp_ratio, hp_boss_col, bar_bg, bar_border),
        seg_ticks,
    ]

    hero_sprite = render_multicolor_sprite(HERO_DATA_MAGE, hero_pal, pixel_size=4.4, x=254, y=134)
    boss_sprite = render_multicolor_sprite(boss_def["sprite"], boss_pal, pixel_size=5.0, x=614, y=126)
    bolt_sprite = render_multicolor_sprite(SPELL_BOLT, spell_pal, pixel_size=3.2, x=0, y=0, centered=True)
    boom_sprite = render_multicolor_sprite(IMPACT_BURST, impact_pal, pixel_size=3.6, x=0, y=0, centered=True)

    arena_sprites = [
        f'<g class="raid-hero">{hero_sprite}</g>',
        f'<g class="raid-boss">{boss_sprite}</g>',
        f'<g class="raid-bolt">{bolt_sprite}</g>',
        f'<g class="raid-boom">{boom_sprite}</g>',
    ]

    log_elems = []
    for idx, line in enumerate(logs):
        col = txt_accent if idx == 0 else (txt_main if idx == 1 else txt_sub)
        log_elems.append(render_pixel_text(f"> {line[:48]}", 34, 245 + idx * 20, 1.35, col, shadow=txt_shadow))

    log_box = [
        render_rpg_window(16, 228, 848, 100, mode=mode),
        "".join(log_elems),
        f'<g class="blink">{render_pixel_text("YOUR TURN! CLICK AN ACTION BELOW", 846, 307, 1.25, buff_col, align="right")}</g>',
    ]

    scanline_opacity = "0.06" if is_light else "0.14"
    scanline_color = "#0f380f" if is_light else "#000000"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="Community RPG Boss Raid — {boss_name}">'
        f'<style>{css}</style>'
        f'<defs>'
        f'<linearGradient id="raidSky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{bg_top}"/><stop offset="100%" stop-color="{bg_bot}"/>'
        f'</linearGradient>'
        f'<linearGradient id="raidBoxGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#2e1065"/><stop offset="100%" stop-color="#110726"/>'
        f'</linearGradient>'
        f'<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">'
        f'<rect width="4" height="1" fill="{scanline_color}" fill-opacity="{scanline_opacity}"/>'
        f'</pattern>'
        f'<clipPath id="raidClip"><rect width="{w}" height="{h}" rx="12"/></clipPath>'
        f'</defs>'
        f'<g clip-path="url(#raidClip)">'
        f'{"".join(bg_elems)}'
        f'{"".join(top_bar)}'
        f'{"".join(party_box)}'
        f'{"".join(boss_box)}'
        f'{"".join(arena_sprites)}'
        f'{"".join(log_box)}'
        f'<rect width="{w}" height="{h}" fill="url(#scan)" pointer-events="none"/>'
        f'</g>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="none" stroke="{bar_border}" stroke-width="2" opacity="0.7"/>'
        f'</svg>'
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive GitHub RPG Boss Raid Engine.")
    parser.add_argument("--state", default="boss_state.json")
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument("--readme", default="")
    parser.add_argument("--action", default="")
    parser.add_argument("--actor", default="Edmagno")
    parser.add_argument("--comment-file", default="")
    args = parser.parse_args()

    state_path = Path(args.state)
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    else:
        state = json.loads(json.dumps(DEFAULT_STATE))

    action = args.action.strip().lower()
    if action in ("attack", "sql-blast", "refactor", "coffee"):
        comment = apply_action(state, action, args.actor)
        print(comment)
        if args.comment_file:
            Path(args.comment_file).write_text(comment, encoding="utf-8")

    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        svg = build_boss_raid_svg(state, mode=mode)
        path = out_dir / f"rpg-boss-{mode}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"Generated {path} ({len(svg) / 1024:.1f} KB)")

    if args.readme:
        update_readme_hof(Path(args.readme), state)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

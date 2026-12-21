"""
Shared Module Hub UI Renderer + Practice Hub (3-Column Hero Preview + Exercise Grid).

Reusable landing-page layouts for KeySight modules following our
Keyboard-First (+ Mouse-Friendly) and Colorblind-Friendly principles.
"""

import math
import pygame
import theme


def _lerp_color(c1, c2, t):
    """Linearly interpolate between two RGB tuples."""
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


_HERO_SHADOW_CACHE = {}


def draw_hero_panel(screen, rect, radius=None, bg_color=None):
    """Draw the shared Hero Banner base surface (recessed panel, no bright outer border)."""
    r = theme.RADIUS_LG if radius is None else radius
    col = theme.SURFACE_CARD if bg_color is None else bg_color
    pygame.draw.rect(screen, col, rect, border_radius=r)


def draw_hero_inner_shadow(screen, rect, radius=None, depth=18):
    """Overlay a cached inner shadow inside a rounded Hero Banner for a recessed look."""
    if rect.w <= 4 or rect.h <= 4:
        return
    r = theme.RADIUS_LG if radius is None else radius
    key = (rect.w, rect.h, r, depth, theme.CURRENT_THEME)
    surf = _HERO_SHADOW_CACHE.get(key)
    if surf is None:
        if len(_HERO_SHADOW_CACHE) > 16:
            _HERO_SHADOW_CACHE.clear()
        surf = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        base_rgb = (20, 22, 28) if theme.IS_LIGHT else (0, 0, 0)
        max_alpha = 56 if theme.IS_LIGHT else 115

        # Soft inward perimeter strokes (quadratic falloff)
        for i in range(depth):
            t = i / max(1, depth - 1)
            alpha = int(max_alpha * ((1.0 - t) ** 2.0))
            if alpha <= 0:
                continue
            inset_rect = pygame.Rect(i, i, rect.w - i * 2, rect.h - i * 2)
            if inset_rect.w <= 2 or inset_rect.h <= 2:
                break
            ir = max(0, r - i)
            pygame.draw.rect(surf, (*base_rgb, alpha), inset_rect, width=2, border_radius=ir)

        # Slightly deeper top inner-edge cast shadow for a natural recessed panel feel
        top_depth = max(1, int(depth * 1.15))
        top_surf = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        for y in range(min(top_depth, rect.h)):
            t = y / max(1, top_depth - 1)
            alpha = int((max_alpha * 0.45) * ((1.0 - t) ** 2.0))
            if alpha > 0:
                pygame.draw.line(top_surf, (*base_rgb, alpha), (0, y), (rect.w, y))
        surf.blit(top_surf, (0, 0))

        # Mask strictly to rounded rectangle silhouette so corners stay crisp
        mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=r)
        surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        _HERO_SHADOW_CACHE[key] = surf

    screen.blit(surf, rect.topleft)


def draw_hub_icon(screen, icon_kind, cx, cy, color):
    """Draw a minimal geometric icon centered at (cx, cy) inside a card badge."""
    if icon_kind == "flame":
        # Key Burner — stylized flame / ember
        outer = [
            (cx, cy - 10),
            (cx + 6, cy - 2),
            (cx + 7, cy + 4),
            (cx + 3, cy + 9),
            (cx - 3, cy + 9),
            (cx - 7, cy + 4),
            (cx - 6, cy - 2),
        ]
        pygame.draw.polygon(screen, color, outer, width=2)
        inner = [(cx, cy - 3), (cx + 3, cy + 3), (cx, cy + 7), (cx - 3, cy + 3)]
        pygame.draw.polygon(screen, color, inner, width=1)
    elif icon_kind == "infinity":
        # Endless Free Practice — two interlocking loops
        pygame.draw.circle(screen, color, (cx - 5, cy), 5, width=2)
        pygame.draw.circle(screen, color, (cx + 5, cy), 5, width=2)
    elif icon_kind == "target":
        # Weak-Key Targeted Drills — concentric target + crosshair
        pygame.draw.circle(screen, color, (cx, cy), 8, width=2)
        pygame.draw.circle(screen, color, (cx, cy), 3, width=2)
        pygame.draw.line(screen, color, (cx - 10, cy), (cx - 6, cy), 1)
        pygame.draw.line(screen, color, (cx + 6, cy), (cx + 10, cy), 1)
        pygame.draw.line(screen, color, (cx, cy - 10), (cx, cy - 6), 1)
        pygame.draw.line(screen, color, (cx, cy + 6), (cx, cy + 10), 1)
    elif icon_kind == "falling_words":
        # Falling Words — descending bar + arrow
        pygame.draw.line(screen, color, (cx - 7, cy - 7), (cx + 7, cy - 7), 2)
        pygame.draw.line(screen, color, (cx - 4, cy - 2), (cx + 4, cy - 2), 2)
        pygame.draw.line(screen, color, (cx, cy - 1), (cx, cy + 7), 2)
        pygame.draw.lines(screen, color, False, [(cx - 4, cy + 4), (cx, cy + 8), (cx + 4, cy + 4)], 2)
    elif icon_kind in ("falling", "falling_letters"):
        # Falling Letters — split-hand columns + downward arrow
        pygame.draw.line(screen, color, (cx - 8, cy - 7), (cx - 8, cy + 3), 2)
        pygame.draw.line(screen, color, (cx + 8, cy - 7), (cx + 8, cy + 3), 2)
        pygame.draw.line(screen, color, (cx, cy - 6), (cx, cy + 6), 2)
        pygame.draw.lines(screen, color, False, [(cx - 4, cy + 3), (cx, cy + 7), (cx + 4, cy + 3)], 2)
    elif icon_kind == "bolt":
        # Combo Streak Sprint — lightning bolt
        pts = [(cx + 2, cy - 9), (cx - 5, cy + 1), (cx, cy + 1), (cx - 2, cy + 9), (cx + 5, cy - 1), (cx, cy - 1)]
        pygame.draw.polygon(screen, color, pts, width=2)
    elif icon_kind == "slot":
        # Upcoming exercise slot — geometric diamond
        pts = [(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)]
        pygame.draw.polygon(screen, color, pts, width=1)
        pygame.draw.circle(screen, color, (cx, cy), 2)
    else:
        pygame.draw.rect(screen, color, pygame.Rect(cx - 7, cy - 5, 14, 10), width=2, border_radius=3)


def build_practice_hub_spec(scores=None):
    """Build the 6-slot exercise specification for the redesigned Practice Hub."""
    scores = scores or {}

    def _board(ex_id, mode="ranked"):
        entry = scores.get(ex_id, {})
        vals = entry.get(mode, [])
        if isinstance(vals, (int, float)):
            return [int(vals)] if vals > 0 else []
        return list(vals)[:5]

    return {
        "title": "PRACTICE",
        "subtitle": "Select an exercise, choose Endless or Ranked, and launch",
        "items": [
            {
                "id": "key_burner",
                "title": "Key Burner",
                "icon": "flame",
                "playable": True,
                "coming_soon": False,
                "scores_ranked": _board("key_burner", "ranked"),
                "scores_endless": _board("key_burner", "endless"),
                "desc_endless": (
                    "Endless adaptive typing sandbox with live keyboard heatmap and "
                    "finger-zone guides. Mistyped keys heat up and appear more often "
                    "until you cool them down."
                ),
                "desc_ranked": (
                    "Put out the fires before your keyboard overheats. Missed keys build "
                    "heat; clean strikes extinguish embers for bonus points and combo "
                    "multipliers."
                ),
                "rules_endless": "No fail state  ·  Adaptive heat loop",
                "rules_ranked": "Cool hot keys  ·  Don't overheat",
            },
            {
                "id": "falling_words",
                "title": "Falling Words",
                "icon": "falling_words",
                "playable": True,
                "coming_soon": False,
                "scores_ranked": _board("falling_words", "ranked"),
                "scores_endless": _board("falling_words", "endless"),
                "desc_endless": (
                    "Relaxed descending-word practice. Lock onto words as they drift "
                    "downward at a comfortable pace with no lives lost."
                ),
                "desc_ranked": (
                    "Arcade word-drop survival. Lock onto descending words and finish "
                    "typing them before they hit the floor. 5 lives and ramping wave speed."
                ),
                "rules_endless": "Lock-on typing  ·  No lives lost",
                "rules_ranked": "5 lives  ·  Wave speed ramp",
            },
            {
                "id": "falling_letters",
                "title": "Falling Letters",
                "icon": "falling_letters",
                "playable": True,
                "coming_soon": False,
                "has_modes": True,
                "scores_ranked": _board("falling_letters", "ranked"),
                "scores_endless": _board("falling_letters", "endless"),
                "desc_endless": (
                    "3-column split-hand letter drop: left & right hand letters fall in "
                    "keyboard column positions with full words + mini keyboard in the "
                    "center. Custom speed, no bottom line."
                ),
                "desc_ranked": (
                    "Type falling left- and right-hand letters in order before any "
                    "letter crosses the bottom danger line. Drop speed ramps up as "
                    "your streak grows."
                ),
                "rules_endless": "3-col split-hand  ·  Custom speed",
                "rules_ranked": "3-col split-hand  ·  Danger line",
            },
            {
                "id": "combo_sprint",
                "title": "Combo Sprint",
                "icon": "bolt",
                "playable": True,
                "coming_soon": False,
                "scores_ranked": _board("combo_sprint", "ranked"),
                "scores_endless": _board("combo_sprint", "endless"),
                "desc_endless": (
                    "Flow-state accuracy practice with a live streak meter. Build long "
                    "unbroken chains at your own pace without a countdown timer."
                ),
                "desc_ranked": (
                    "Timed accuracy-streak sprint. Chain clean keystrokes to climb from "
                    "1x to 4x MAX score multipliers — any mistake resets your multiplier."
                ),
                "rules_endless": "No timer  ·  Live combo meter",
                "rules_ranked": "30s / 60s  ·  Up to 4x multiplier",
            },
            {
                "id": "slot_5",
                "title": "Exercise Slot 5",
                "icon": "slot",
                "playable": False,
                "coming_soon": True,
                "has_modes": False,
                "scores_ranked": [],
                "scores_endless": [],
                "desc_endless": "Reserved for an upcoming practice exercise in the 6-game roster.",
                "desc_ranked": "Reserved for an upcoming ranked typing challenge.",
                "rules_endless": "In design  ·  Coming soon",
                "rules_ranked": "In design  ·  Coming soon",
            },
            {
                "id": "slot_6",
                "title": "Exercise Slot 6",
                "icon": "slot",
                "playable": False,
                "coming_soon": True,
                "has_modes": False,
                "scores_ranked": [],
                "scores_endless": [],
                "desc_endless": "Reserved for an upcoming practice exercise in the 6-game roster.",
                "desc_ranked": "Reserved for an upcoming ranked typing challenge.",
                "rules_endless": "In design  ·  Coming soon",
                "rules_ranked": "In design  ·  Coming soon",
            },
        ],
    }


def flatten_hub_items(spec):
    """Return a flat ordered list of item dicts from either a flat or sectioned hub spec."""
    if "items" in spec:
        return list(spec["items"])
    flat = []
    for sec in spec.get("sections", []):
        for item in sec.get("items", []):
            flat.append(item)
    return flat


def _render_fitted_text(font, text, color, max_w):
    """Render single-line text, cleanly ellipsizing if it ever exceeds max_w."""
    if font.size(text)[0] <= max_w:
        return font.render(text, True, color)
    ell = "…"
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if font.size(text[:mid] + ell)[0] <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return font.render(text[:lo].rstrip() + ell, True, color)


def _wrap_text(font, text, max_w, max_lines=4):
    """Word-wrap text into at most max_lines lines fitting within max_w."""
    words = text.split()
    lines = []
    curr = ""
    for w in words:
        test = f"{curr} {w}".strip()
        if font.size(test)[0] <= max_w:
            curr = test
        else:
            if curr:
                lines.append(curr)
            curr = w
            if len(lines) >= max_lines:
                break
    if curr and len(lines) < max_lines:
        lines.append(curr)
    return lines


def _draw_mode_toggle(screen, font_mgr, rect, active_mode, is_selected, is_armed, mouse_pos, now_t):
    """Draw a segmented [ Endless | Ranked ] toggle pill with optional Key-Burner-style pulsing border.

    Returns (endless_rect, ranked_rect).
    """
    pygame.draw.rect(screen, theme.SURFACE_PILL, rect, border_radius=7)

    # Outer border: pulses brightly when armed (mode_focus active on this exercise)
    if is_armed:
        pulse = 0.5 + 0.5 * math.sin(now_t * 6.5)
        pulse_col = _lerp_color(theme.ACCENT_GOLD_DIM, theme.ACCENT_GOLD_SOFT, pulse)
        glow_rect = rect.inflate(4, 4)
        pygame.draw.rect(screen, pulse_col, glow_rect, width=1, border_radius=9)
        pygame.draw.rect(screen, theme.ACCENT_GOLD if pulse > 0.35 else pulse_col, rect, width=2, border_radius=7)
    else:
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, rect, width=1, border_radius=7)

    half_w = (rect.w - 4) // 2
    endless_rect = pygame.Rect(rect.x + 2, rect.y + 2, half_w, rect.h - 4)
    ranked_rect = pygame.Rect(rect.x + 2 + half_w, rect.y + 2, rect.w - 4 - half_w, rect.h - 4)

    for seg_mode, s_rect, label in (
        ("endless", endless_rect, "Endless"),
        ("ranked", ranked_rect, "Ranked"),
    ):
        is_active_mode = (active_mode == seg_mode)
        is_seg_hover = s_rect.collidepoint(mouse_pos)
        if is_active_mode:
            fill_c = theme.SURFACE_PILL_ACTIVE
            if is_armed:
                pulse = 0.5 + 0.5 * math.sin(now_t * 6.5)
                bdr_c = _lerp_color(theme.ACCENT_GOLD, theme.ACCENT_GOLD_SOFT, pulse)
                txt_c = theme.ACCENT_GOLD_SOFT
            else:
                bdr_c = theme.ACCENT_GOLD if is_selected else theme.BORDER_HOVER
                txt_c = theme.ACCENT_GOLD_SOFT if is_selected else theme.TEXT_PRIMARY
            pygame.draw.rect(screen, fill_c, s_rect, border_radius=5)
            pygame.draw.rect(screen, bdr_c, s_rect, width=2 if is_armed else 1, border_radius=5)
            # Small dot indicator (non-color-only active cue)
            dot_c = theme.ACCENT_GOLD_SOFT if is_armed else (theme.ACCENT_GOLD if is_selected else theme.TEXT_PRIMARY)
            pygame.draw.circle(screen, dot_c, (s_rect.x + 10, s_rect.centery), 2)
        elif is_seg_hover:
            pygame.draw.rect(screen, theme.SURFACE_PILL_HOVER, s_rect, border_radius=5)
            txt_c = theme.TEXT_SECONDARY
        else:
            txt_c = theme.TEXT_MUTED

        lbl_s = font_mgr.font_small.render(label, True, txt_c)
        screen.blit(lbl_s, lbl_s.get_rect(center=(s_rect.centerx + (4 if is_active_mode else 0), s_rect.centery)))

    return endless_rect, ranked_rect


def _draw_hero_animation(screen, font_mgr, rect, item_id, active_mode, t):
    """Render a live procedural mini-animation demonstrating the selected exercise."""
    pygame.draw.rect(screen, theme.BG_TYPING, rect, border_radius=theme.RADIUS_MD)
    pygame.draw.rect(screen, theme.BORDER_SUBTLE, rect, width=1, border_radius=theme.RADIUS_MD)

    tag_txt = f"PREVIEW · {active_mode.upper()}" if not item_id.startswith("slot_") else "PREVIEW · UPCOMING"
    tag_surf = font_mgr.font_small.render(tag_txt, True, theme.TEXT_MUTED)
    screen.blit(tag_surf, (rect.x + 12, rect.y + 8))

    inner = pygame.Rect(rect.x + 12, rect.y + 28, rect.w - 24, rect.h - 38)

    if item_id == "key_burner":
        # Mini 3x7 keyboard cluster with keys heating up and being extinguished
        rows = [
            ["Q", "W", "E", "R", "T", "Y", "U"],
            ["A", "S", "D", "F", "G", "H", "J"],
            ["Z", "X", "C", "V", "B", "N", "M"],
        ]
        n_rows, n_cols = 3, 7
        gap = 4
        kw = min(34, (inner.w - gap * (n_cols - 1)) // n_cols)
        kh = min(32, (inner.h - 18 - gap * (n_rows - 1)) // n_rows)
        grid_w = n_cols * kw + (n_cols - 1) * gap
        grid_h = n_rows * kh + (n_rows - 1) * gap
        gx0 = inner.centerx - grid_w // 2
        gy0 = inner.centery - grid_h // 2 - 4

        hot_seq = [(0, 2), (1, 3), (0, 4), (2, 1), (1, 5), (0, 1)]
        cycle_pos = (t * (1.35 if active_mode == "ranked" else 0.9)) % len(hot_seq)
        active_idx = int(cycle_pos)
        phase = cycle_pos - active_idx

        for r in range(n_rows):
            for c in range(n_cols):
                kx = gx0 + c * (kw + gap) + r * 3 - 3
                ky = gy0 + r * (kh + gap)
                kr = pygame.Rect(kx, ky, kw, kh)

                is_hot = (r, c) == hot_seq[active_idx]
                is_next = (r, c) == hot_seq[(active_idx + 1) % len(hot_seq)]
                extinguished = is_hot and phase > 0.72

                bg = theme.SURFACE_KEYCAP
                bcol = theme.BORDER_SUBTLE
                bw = 1
                lbl_col = theme.TEXT_SECONDARY
                heat_fill = 0.0

                if extinguished:
                    bg = theme.SURFACE_PILL_ACTIVE
                    bcol = theme.SUCCESS_FG
                    bw = 2
                    lbl_col = theme.SUCCESS_FG
                elif is_hot:
                    heat_fill = min(1.0, phase / 0.72)
                    bcol = theme.ERROR_FG if (active_mode == "ranked" and heat_fill > 0.45) else theme.ACCENT_GOLD
                    bw = 2
                    lbl_col = theme.TEXT_PRIMARY
                elif is_next:
                    heat_fill = 0.35
                    bcol = theme.ACCENT_GOLD_DIM
                    bw = 1

                pygame.draw.rect(screen, bg, kr, border_radius=5)
                pygame.draw.rect(screen, bcol, kr, width=bw, border_radius=5)
                if heat_fill > 0.05:
                    bar_w = max(4, int((kw - 8) * heat_fill))
                    bar_r = pygame.Rect(kr.x + 4, kr.bottom - 5, bar_w, 3)
                    pygame.draw.rect(screen, bcol, bar_r, border_radius=2)

                ch_s = font_mgr.font_small.render(rows[r][c], True, lbl_col)
                screen.blit(ch_s, ch_s.get_rect(center=(kr.centerx, kr.centery - 1)))

        meter_y = inner.bottom - 7
        meter_rect = pygame.Rect(gx0, meter_y, grid_w, 5)
        pygame.draw.rect(screen, theme.SURFACE_PILL, meter_rect, border_radius=3)
        lvl = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(t * 2.2)) if active_mode == "ranked" else 0.35
        fill_col = theme.ERROR_FG if (active_mode == "ranked" and lvl > 0.65) else theme.ACCENT_GOLD
        pygame.draw.rect(screen, fill_col, (meter_rect.x, meter_rect.y, int(meter_rect.w * lvl), 5), border_radius=3)

    elif item_id == "falling_words":
        # Classic descending whole-word arcade preview with lock-on target
        speed = 0.36 if active_mode == "ranked" else 0.22
        demo_words = [
            ("swift", 0.22, 0.05, True),
            ("ember", 0.72, 0.42, False),
            ("focus", 0.48, 0.76, False),
        ]
        floor_y = inner.bottom - 12

        # Lives pips in top-right (Ranked only)
        if active_mode == "ranked":
            for i in range(5):
                lx = inner.right - 8 - i * 10
                ly = inner.y + 4
                pygame.draw.circle(screen, theme.ACCENT_GOLD if i < 4 else theme.BORDER_SUBTLE, (lx, ly), 3)

        for word, x_frac, offset, is_locked in demo_words:
            prog = (t * speed + offset) % 1.0
            wy = inner.y + 16 + int((inner.h - 34) * prog)
            wx = inner.x + 34 + int((inner.w - 68) * x_frac)
            tw = font_mgr.font_nav_bold.size(word)[0]
            pill = pygame.Rect(wx - tw // 2 - 8, wy - 10, tw + 16, 22)
            pill.clamp_ip(inner)

            is_low = active_mode == "ranked" and pill.bottom > floor_y - 22
            bcol = theme.ACCENT_GOLD if is_locked else (theme.ERROR_FG if is_low else theme.BORDER_SUBTLE)
            pygame.draw.rect(screen, theme.SURFACE_KEYCAP, pill, border_radius=5)
            pygame.draw.rect(screen, bcol, pill, width=2 if is_locked else 1, border_radius=5)

            if is_locked:
                typed = int((prog * 1.4) * len(word)) % (len(word) + 1)
                cx = pill.x + 8
                for ci, ch in enumerate(word):
                    col = theme.SUCCESS_FG if ci < typed else (theme.ACCENT_GOLD if ci == typed else theme.TEXT_PRIMARY)
                    cs = font_mgr.font_nav_bold.render(ch, True, col)
                    screen.blit(cs, (cx, pill.y + 3))
                    cx += cs.get_width()
            else:
                ws = font_mgr.font_nav.render(word, True, theme.TEXT_SECONDARY)
                screen.blit(ws, ws.get_rect(center=pill.center))

        if active_mode == "ranked":
            pygame.draw.line(screen, theme.ERROR_FG, (inner.x + 4, floor_y), (inner.right - 4, floor_y), 2)

    elif item_id == "falling_letters":
        # Mini 3-column layout: Left-hand lane | Center word + mini-kb | Right-hand lane
        col_w = inner.w // 3
        left_r = pygame.Rect(inner.x, inner.y, col_w - 4, inner.h)
        mid_r = pygame.Rect(inner.x + col_w + 2, inner.y, col_w - 4, inner.h)
        right_r = pygame.Rect(inner.x + 2 * col_w + 4, inner.y, col_w - 4, inner.h)

        for lane in (left_r, right_r):
            pygame.draw.rect(screen, theme.SURFACE_PILL, lane, border_radius=6)
            pygame.draw.rect(screen, theme.BORDER_SUBTLE, lane, width=1, border_radius=6)

        demo_word = "spark"
        speed = 1.5 if active_mode == "ranked" else 0.95
        typed_n = int((t * speed) % (len(demo_word) + 1))

        word_y = mid_r.y + 18
        total_w = font_mgr.font_label_bold.size(demo_word)[0]
        wx = mid_r.centerx - total_w // 2
        for idx, ch in enumerate(demo_word):
            col = theme.SUCCESS_FG if idx < typed_n else (theme.ACCENT_GOLD if idx == typed_n else theme.TEXT_SECONDARY)
            cs = font_mgr.font_label_bold.render(ch, True, col)
            screen.blit(cs, (wx, word_y))
            wx += cs.get_width()

        kb_w = mid_r.w - 10
        kb_h = 32
        kb_r = pygame.Rect(mid_r.centerx - kb_w // 2, mid_r.bottom - kb_h - 8, kb_w, kb_h)
        pygame.draw.rect(screen, theme.SURFACE_KEYCAP, kb_r, border_radius=4)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, kb_r, width=1, border_radius=4)
        for r in range(3):
            for c in range(7):
                dx = kb_r.x + 5 + c * ((kb_w - 10) // 7)
                dy = kb_r.y + 5 + r * 8
                is_lit = (r == 1 and c == (typed_n % 7))
                pygame.draw.rect(
                    screen,
                    theme.ACCENT_GOLD if is_lit else theme.BORDER_HOVER,
                    (dx, dy, max(3, (kb_w - 16) // 8), 5),
                    border_radius=1,
                )

        left_drops = [("S", 0.25, 0.0), ("A", 0.12, 0.38), ("R", 0.72, 0.70)]
        right_drops = [("P", 0.85, 0.20), ("K", 0.48, 0.55)]
        danger_y = inner.bottom - 12

        for ch, col_frac, offset in left_drops:
            prog = (t * (0.48 if active_mode == "ranked" else 0.32) + offset) % 1.0
            lx = left_r.x + 11 + int((left_r.w - 22) * col_frac)
            ly = left_r.y + 11 + int((left_r.h - 24) * prog)
            box = pygame.Rect(lx - 9, ly - 9, 18, 18)
            is_low = active_mode == "ranked" and ly > danger_y - 22
            pygame.draw.rect(screen, theme.SURFACE_KEYCAP, box, border_radius=4)
            pygame.draw.rect(screen, theme.ERROR_FG if is_low else theme.ACCENT_GOLD, box, width=1, border_radius=4)
            ls = font_mgr.font_small.render(ch, True, theme.TEXT_PRIMARY)
            screen.blit(ls, ls.get_rect(center=box.center))

        for ch, col_frac, offset in right_drops:
            prog = (t * (0.48 if active_mode == "ranked" else 0.32) + offset) % 1.0
            rx = right_r.x + 11 + int((right_r.w - 22) * col_frac)
            ry = right_r.y + 11 + int((right_r.h - 24) * prog)
            box = pygame.Rect(rx - 9, ry - 9, 18, 18)
            is_low = active_mode == "ranked" and ry > danger_y - 22
            pygame.draw.rect(screen, theme.SURFACE_KEYCAP, box, border_radius=4)
            pygame.draw.rect(screen, theme.ERROR_FG if is_low else theme.ACCENT_GOLD, box, width=1, border_radius=4)
            rs = font_mgr.font_small.render(ch, True, theme.TEXT_PRIMARY)
            screen.blit(rs, rs.get_rect(center=box.center))

        if active_mode == "ranked":
            pygame.draw.line(screen, theme.ERROR_FG, (left_r.x + 4, danger_y), (left_r.right - 4, danger_y), 2)
            pygame.draw.line(screen, theme.ERROR_FG, (right_r.x + 4, danger_y), (right_r.right - 4, danger_y), 2)

    elif item_id == "combo_sprint":
        cycle = (t * 0.75) % 4.0
        mult = min(4, int(cycle) + 1)
        streak = int((t * 9) % 36) + 1
        words = ["rhythm", "streak", "velocity", "clean"]
        w_txt = words[int(t * 0.9) % len(words)]
        typed = int((t * 6.0) % (len(w_txt) + 1))

        m_label = f"{mult}x MAX" if mult == 4 else f"{mult}x COMBO"
        m_col = theme.ACCENT_GOLD if mult >= 3 else theme.TEXT_PRIMARY
        m_surf = font_mgr.font_heading.render(m_label, True, m_col)
        screen.blit(m_surf, m_surf.get_rect(center=(inner.centerx, inner.y + 24)))

        tw = font_mgr.font_label_bold.size(w_txt)[0]
        wx = inner.centerx - tw // 2
        wy = inner.centery - 6
        for i, ch in enumerate(w_txt):
            col = theme.SUCCESS_FG if i < typed else (theme.ACCENT_GOLD if i == typed else theme.TEXT_MUTED)
            cs = font_mgr.font_label_bold.render(ch, True, col)
            screen.blit(cs, (wx, wy))
            wx += cs.get_width()

        bar_w = inner.w - 30
        bar_r = pygame.Rect(inner.centerx - bar_w // 2, inner.bottom - 26, bar_w, 8)
        pygame.draw.rect(screen, theme.SURFACE_PILL, bar_r, border_radius=4)
        fill_frac = min(1.0, (cycle / 4.0))
        pygame.draw.rect(screen, theme.ACCENT_GOLD, (bar_r.x, bar_r.y, int(bar_w * fill_frac), 8), border_radius=4)
        st_surf = font_mgr.font_small.render(f"streak {streak}", True, theme.TEXT_MUTED)
        screen.blit(st_surf, st_surf.get_rect(center=(inner.centerx, inner.bottom - 8)))

    else:
        pulse = 0.5 + 0.5 * math.sin(t * 2.4)
        rad = int(18 + pulse * 10)
        pygame.draw.circle(screen, theme.BORDER_HOVER, inner.center, rad, width=1)
        pygame.draw.circle(screen, theme.BORDER_SUBTLE, inner.center, rad + 12, width=1)
        draw_hub_icon(screen, "slot", inner.centerx, inner.centery, theme.TEXT_MUTED)
        soon_s = font_mgr.font_small.render("EXERCISE IN DESIGN", True, theme.TEXT_MUTED)
        screen.blit(soon_s, soon_s.get_rect(center=(inner.centerx, inner.bottom - 14)))


def _draw_top5_panel(screen, font_mgr, rect, item, active_mode):
    """Draw the middle Hero column showing Top 5 High Scores for the active exercise & mode."""
    pygame.draw.rect(screen, theme.BG_TYPING, rect, border_radius=theme.RADIUS_MD)
    pygame.draw.rect(screen, theme.BORDER_SUBTLE, rect, width=1, border_radius=theme.RADIUS_MD)

    hdr_txt = f"TOP 5 · {active_mode.upper()}"
    hdr_surf = _render_fitted_text(font_mgr.font_small, hdr_txt, theme.TEXT_MUTED, rect.w - 20)
    screen.blit(hdr_surf, (rect.x + 12, rect.y + 9))
    pygame.draw.line(screen, theme.BORDER_SUBTLE, (rect.x + 10, rect.y + 27), (rect.right - 10, rect.y + 27), 1)

    board = item.get(f"scores_{active_mode}", [])
    row_top = rect.y + 34
    row_h = max(24, (rect.bottom - 10 - row_top) // 5)

    for i in range(5):
        ry = row_top + i * row_h
        row_r = pygame.Rect(rect.x + 8, ry, rect.w - 16, row_h - 3)
        if i == 0 and board:
            pygame.draw.rect(screen, theme.SURFACE_PILL_ACTIVE, row_r, border_radius=5)
        elif i % 2 == 0:
            pygame.draw.rect(screen, theme.SURFACE_PILL, row_r, border_radius=5)

        rank_col = theme.ACCENT_GOLD if (i == 0 and board) else theme.TEXT_MUTED
        r_surf = font_mgr.font_small.render(f"#{i + 1}", True, rank_col)
        screen.blit(r_surf, (row_r.x + 8, row_r.centery - r_surf.get_height() // 2))

        if i < len(board):
            val_str = f"{board[i]:,}"
            v_col = theme.ACCENT_GOLD_SOFT if i == 0 else theme.TEXT_PRIMARY
            v_font = font_mgr.font_nav_bold if i == 0 else font_mgr.font_nav
        else:
            val_str = "—"
            v_col = theme.TEXT_DIM
            v_font = font_mgr.font_small

        v_surf = v_font.render(val_str, True, v_col)
        screen.blit(v_surf, (row_r.right - v_surf.get_width() - 8, row_r.centery - v_surf.get_height() // 2))


def draw_practice_hub(screen, font_mgr, spec, selected_idx, exercise_modes,
                      mode_focus=False, mouse_pos=(0, 0)):
    """Render the redesigned Practice Hub (3-Column Hero Preview + Bottom 2/3-Column Exercise Grid).

    Returns a dict of hitboxes:
      {
          "back_rect": pygame.Rect,
          "hero_start_rect": pygame.Rect | None,
          "hero_endless_rect": pygame.Rect | None,
          "hero_ranked_rect": pygame.Rect | None,
          "cards": [{"idx", "id", "rect", "endless_rect", "ranked_rect", "playable", "has_modes"}, ...],
          "cols": int,
      }
    """
    sw, sh = screen.get_size()
    screen.fill(theme.BG_CANVAS)
    center_x = sw // 2
    now_t = pygame.time.get_ticks() / 1000.0

    # Top-left Back button (keyboard focusable when selected_idx == -1)
    is_back_sel = (selected_idx == -1)
    back_label = font_mgr.font_nav.render("← Menu", True, theme.TEXT_SECONDARY)
    back_rect = pygame.Rect(32, 24, back_label.get_width() + 26, 34)
    is_back_hover = back_rect.collidepoint(mouse_pos)
    back_active = is_back_sel or is_back_hover
    pygame.draw.rect(
        screen,
        theme.SURFACE_CARD_HOVER if back_active else theme.SURFACE_CARD,
        back_rect, border_radius=8,
    )
    pygame.draw.rect(
        screen,
        theme.BORDER_ACCENT if back_active else theme.BORDER_SUBTLE,
        back_rect, width=2 if is_back_sel else 1, border_radius=8,
    )
    if is_back_sel:
        pygame.draw.rect(
            screen, theme.ACCENT_GOLD,
            pygame.Rect(back_rect.x + 1, back_rect.y + 8, 3, back_rect.h - 16),
            border_radius=2,
        )
    back_font = font_mgr.font_nav_bold if is_back_sel else font_mgr.font_nav
    back_txt = back_font.render(
        "← Menu", True, theme.ACCENT_GOLD_SOFT if back_active else theme.TEXT_SECONDARY
    )
    screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

    # Compact Header
    title_surf = font_mgr.font_timer.render(spec["title"], True, theme.ACCENT_GOLD)
    screen.blit(title_surf, title_surf.get_rect(center=(center_x, 42)))

    container_w = min(1120, sw - 56)
    container_x = center_x - container_w // 2
    pygame.draw.line(screen, theme.BORDER_SUBTLE, (container_x, 70), (container_x + container_w, 70), 1)

    items = spec.get("items", [])
    if not items:
        return {
            "back_rect": back_rect,
            "hero_start_rect": None,
            "hero_endless_rect": None,
            "hero_ranked_rect": None,
            "cards": [],
            "cols": 3,
        }

    display_idx = 0 if selected_idx < 0 else min(selected_idx, len(items) - 1)
    sel_item = items[display_idx]
    sel_id = sel_item["id"]
    sel_mode = exercise_modes.get(sel_id, "endless")
    sel_playable = sel_item.get("playable", not sel_item.get("coming_soon", False))
    sel_has_modes = sel_item.get("has_modes", sel_playable)

    # ── Layout Split: Top 3-Column Hero + Bottom Grid ────────────────────────
    content_top = 84
    content_bottom = sh - 42
    avail_h = max(430, content_bottom - content_top)
    section_gap = 16

    hero_h = max(215, min(265, int(avail_h * 0.45)))
    hero_rect = pygame.Rect(container_x, content_top, container_w, hero_h)

    # ── TOP HALF: 3-COLUMN HERO PANEL ────────────────────────────────────────
    draw_hero_panel(screen, hero_rect)
    draw_hero_inner_shadow(screen, hero_rect)

    pad = 18
    col_gap = 14
    inner_w = hero_rect.w - pad * 2 - col_gap * 2
    col1_w = int(inner_w * 0.41)
    col2_w = int(inner_w * 0.22)
    col3_w = inner_w - col1_w - col2_w

    col1_rect = pygame.Rect(hero_rect.x + pad, hero_rect.y + pad, col1_w, hero_h - pad * 2)
    col2_rect = pygame.Rect(col1_rect.right + col_gap, hero_rect.y + pad, col2_w, hero_h - pad * 2)
    col3_rect = pygame.Rect(col2_rect.right + col_gap, hero_rect.y + pad, col3_w, hero_h - pad * 2)

    # Column 1: Icon + Title + Rules + Description + Mode Toggle + Start CTA
    icon_box = pygame.Rect(col1_rect.x, col1_rect.y, 38, 38)
    pygame.draw.rect(
        screen,
        theme.SURFACE_PILL_ACTIVE if sel_playable else theme.SURFACE_KEYCAP,
        icon_box, border_radius=9,
    )
    draw_hub_icon(
        screen,
        sel_item.get("icon", ""),
        icon_box.centerx,
        icon_box.centery,
        theme.ACCENT_GOLD if sel_playable else theme.TEXT_MUTED,
    )

    title_x = icon_box.right + 12
    title_max_w = col1_rect.right - title_x
    t_surf = _render_fitted_text(
        font_mgr.font_heading,
        sel_item["title"],
        theme.TEXT_PRIMARY if sel_playable else theme.TEXT_MUTED,
        title_max_w,
    )
    screen.blit(t_surf, (title_x, icon_box.y - 1))

    rules_txt = sel_item.get(f"rules_{sel_mode}", "")
    r_surf = _render_fitted_text(font_mgr.font_small, rules_txt, theme.TEXT_MUTED, title_max_w)
    screen.blit(r_surf, (title_x, icon_box.y + 25))

    # Description (wrapped cleanly above bottom controls)
    desc_txt = sel_item.get(f"desc_{sel_mode}", "")
    desc_lines = _wrap_text(font_mgr.font_small, desc_txt, col1_rect.w, max_lines=4)
    dy = icon_box.bottom + 12
    for line in desc_lines:
        ls = font_mgr.font_small.render(line, True, theme.TEXT_SECONDARY)
        screen.blit(ls, (col1_rect.x, dy))
        dy += 17

    # Bottom controls in Column 1: synced [ Endless | Ranked ] toggle + Start button
    hero_endless_rect = None
    hero_ranked_rect = None
    hero_start_rect = None
    ctrl_h = 32
    ctrl_y = col1_rect.bottom - ctrl_h

    if sel_has_modes:
        toggle_w = min(186, int(col1_rect.w * 0.48))
        toggle_rect = pygame.Rect(col1_rect.x, ctrl_y, toggle_w, ctrl_h)
        hero_endless_rect, hero_ranked_rect = _draw_mode_toggle(
            screen, font_mgr, toggle_rect, sel_mode,
            is_selected=True, is_armed=mode_focus, mouse_pos=mouse_pos, now_t=now_t,
        )

        btn_x = toggle_rect.right + 10
        btn_w = col1_rect.right - btn_x
        if sel_playable and btn_w >= 90:
            hero_start_rect = pygame.Rect(btn_x, ctrl_y, btn_w, ctrl_h)
            is_start_hover = hero_start_rect.collidepoint(mouse_pos)
            btn_lbl = "▶ Start [Enter]" if mode_focus else "▶ Select [Enter]"
            b_txt = _render_fitted_text(font_mgr.font_nav_bold, btn_lbl, theme.TEXT_ON_ACCENT, btn_w - 14)
            pygame.draw.rect(
                screen,
                theme.ACCENT_GOLD_SOFT if (is_start_hover or mode_focus) else theme.ACCENT_GOLD,
                hero_start_rect, border_radius=7,
            )
            screen.blit(b_txt, b_txt.get_rect(center=hero_start_rect.center))
        elif not sel_playable and btn_w >= 80:
            soon_r = pygame.Rect(btn_x, ctrl_y, btn_w, ctrl_h)
            pygame.draw.rect(screen, theme.SURFACE_PILL, soon_r, border_radius=7)
            pygame.draw.rect(screen, theme.BORDER_SUBTLE, soon_r, width=1, border_radius=7)
            s_txt = _render_fitted_text(font_mgr.font_small, "COMING SOON", theme.TEXT_MUTED, btn_w - 10)
            screen.blit(s_txt, s_txt.get_rect(center=soon_r.center))
    else:
        soon_pill = font_mgr.font_small.render("Slot open for future exercise design", True, theme.TEXT_MUTED)
        screen.blit(soon_pill, (col1_rect.x, ctrl_y + 8))

    # Column 2: Top 5 Scores Panel
    _draw_top5_panel(screen, font_mgr, col2_rect, sel_item, sel_mode)

    # Column 3: Live Gameplay Preview Animation
    _draw_hero_animation(screen, font_mgr, col3_rect, sel_id, sel_mode, now_t)

    # ── BOTTOM HALF: 2/3-COLUMN EXERCISE GRID ────────────────────────────────
    grid_top = hero_rect.bottom + section_gap
    if mode_focus:
        hdr_text = "MODE SELECT ACTIVE  ·  USE ← / → TO CHOOSE ENDLESS OR RANKED, THEN ENTER TO START"
        hdr_col = theme.ACCENT_GOLD
    else:
        hdr_text = "EXERCISES  ·  SELECT A CARD TO CHOOSE MODE, THEN PRESS ENTER OR CLICK AGAIN TO START"
        hdr_col = theme.TEXT_MUTED
    grid_hdr = _render_fitted_text(font_mgr.font_small, hdr_text, hdr_col, container_w)
    screen.blit(grid_hdr, (container_x + 2, grid_top))
    grid_y0 = grid_top + 22

    cols = 3 if container_w >= 820 else 2
    rows_count = math.ceil(len(items) / cols)
    g_col_gap = 14
    g_row_gap = 12
    card_w = (container_w - g_col_gap * (cols - 1)) // cols
    grid_avail_h = max(160, content_bottom - grid_y0)
    card_h = max(92, min(122, (grid_avail_h - g_row_gap * (rows_count - 1)) // max(1, rows_count)))

    card_hitboxes = []

    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        cx = container_x + c * (card_w + g_col_gap)
        cy = grid_y0 + r * (card_h + g_row_gap)
        card_rect = pygame.Rect(cx, cy, card_w, card_h)

        item_id = item["id"]
        is_playable = item.get("playable", not item.get("coming_soon", False))
        has_modes = item.get("has_modes", is_playable)
        is_sel = (idx == selected_idx)
        is_armed = (is_sel and mode_focus and has_modes)
        is_hover = card_rect.collidepoint(mouse_pos)
        mode = exercise_modes.get(item_id, "endless")

        bg_col = theme.SURFACE_CARD_HOVER if (is_sel or is_hover) else theme.SURFACE_CARD
        if not is_playable and not is_sel:
            bg_col = theme.SURFACE_PILL
        border_col = theme.BORDER_ACCENT if is_sel else (theme.BORDER_HOVER if is_hover else theme.BORDER_SUBTLE)
        border_w = 2 if is_sel else 1

        pygame.draw.rect(screen, bg_col, card_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(screen, border_col, card_rect, width=border_w, border_radius=theme.RADIUS_MD)

        if is_sel:
            pygame.draw.rect(
                screen,
                theme.ACCENT_GOLD if is_playable else theme.TEXT_MUTED,
                (card_rect.x + 1, card_rect.y + 12, 4, card_h - 24),
                border_radius=2,
            )

        # Top row inside card: Icon + Title + Top Score
        ib_size = 34
        ib = pygame.Rect(card_rect.x + 14, card_rect.y + 12, ib_size, ib_size)
        pygame.draw.rect(
            screen,
            theme.SURFACE_PILL_ACTIVE if (is_sel and is_playable) else theme.SURFACE_KEYCAP,
            ib, border_radius=8,
        )
        draw_hub_icon(
            screen,
            item.get("icon", ""),
            ib.centerx,
            ib.centery,
            theme.ACCENT_GOLD if (is_sel and is_playable) else (theme.TEXT_SECONDARY if is_playable else theme.TEXT_MUTED),
        )

        # Top score readout (top-right, reflects active mode's #1 score)
        mode_scores = item.get(f"scores_{mode}", [])
        top_val = mode_scores[0] if mode_scores else 0
        if not is_playable:
            score_str = "SOON"
            sc_col = theme.TEXT_MUTED
        elif top_val:
            score_str = f"★ {top_val:,}"
            sc_col = theme.ACCENT_GOLD
        else:
            score_str = "BEST —"
            sc_col = theme.TEXT_MUTED
        sc_surf = font_mgr.font_small.render(score_str, True, sc_col)
        screen.blit(sc_surf, (card_rect.right - sc_surf.get_width() - 12, card_rect.y + 14))

        name_x = ib.right + 10
        name_max_w = max(60, card_rect.right - sc_surf.get_width() - 20 - name_x)
        name_col = theme.TEXT_MUTED if not is_playable else (theme.ACCENT_GOLD_SOFT if is_sel else theme.TEXT_PRIMARY)
        name_font = font_mgr.font_label_bold if is_sel else font_mgr.font_label
        n_surf = _render_fitted_text(name_font, item["title"], name_col, name_max_w)
        screen.blit(n_surf, (name_x, card_rect.y + 18))

        # Bottom row inside card: Inline [ Endless | Ranked ] segmented toggle
        endless_rect = None
        ranked_rect = None

        if has_modes:
            pill_h = 28
            pill_y = card_rect.bottom - pill_h - 12
            pill_x = card_rect.x + 14
            pill_w = card_rect.w - 28
            seg_rect = pygame.Rect(pill_x, pill_y, pill_w, pill_h)
            endless_rect, ranked_rect = _draw_mode_toggle(
                screen, font_mgr, seg_rect, mode,
                is_selected=is_sel, is_armed=is_armed, mouse_pos=mouse_pos, now_t=now_t,
            )
        else:
            soon_note = font_mgr.font_small.render("Upcoming exercise slot", True, theme.TEXT_DIM)
            screen.blit(soon_note, (card_rect.x + 14, card_rect.bottom - 28))

        card_hitboxes.append({
            "idx": idx,
            "id": item_id,
            "rect": card_rect,
            "endless_rect": endless_rect,
            "ranked_rect": ranked_rect,
            "playable": is_playable,
            "has_modes": has_modes,
        })

    # Contextual Footer Controls Hint
    if is_back_sel:
        footer = "↓ / tab return to exercises   ·   enter / esc main menu"
    elif mode_focus:
        footer = "←/→ choose Endless or Ranked   ·   enter start   ·   esc cancel"
    else:
        footer = "←/→/↑/↓ highlight card   ·   ↑ from top row: Menu   ·   enter choose mode   ·   esc back"
    f_surf = font_mgr.font_small.render(footer, True, theme.TEXT_MUTED)
    screen.blit(f_surf, f_surf.get_rect(center=(center_x, sh - 20)))

    return {
        "back_rect": back_rect,
        "hero_start_rect": hero_start_rect,
        "hero_endless_rect": hero_endless_rect,
        "hero_ranked_rect": hero_ranked_rect,
        "cards": card_hitboxes,
        "cols": cols,
    }


def draw_module_hub(screen, font_mgr, spec, selected_idx, mouse_pos=(0, 0)):
    """Render a reusable single-column Module Hub screen (used by future Lessons/Evaluations hubs).

    Returns (item_rects, back_rect) where:
      - item_rects: [(pygame.Rect, flat_idx, item_id), ...]
      - back_rect:  pygame.Rect for the top-left '← Menu' button
    """
    sw, sh = screen.get_size()
    screen.fill(theme.BG_CANVAS)
    center_x = sw // 2

    back_label = font_mgr.font_nav.render("← Menu", True, theme.TEXT_SECONDARY)
    back_rect = pygame.Rect(32, 28, back_label.get_width() + 26, 34)
    is_back_hover = back_rect.collidepoint(mouse_pos)
    pygame.draw.rect(
        screen,
        theme.SURFACE_CARD_HOVER if is_back_hover else theme.SURFACE_CARD,
        back_rect, border_radius=8,
    )
    pygame.draw.rect(
        screen,
        theme.BORDER_ACCENT if is_back_hover else theme.BORDER_SUBTLE,
        back_rect, width=1, border_radius=8,
    )
    back_txt = font_mgr.font_nav.render(
        "← Menu", True, theme.ACCENT_GOLD_SOFT if is_back_hover else theme.TEXT_SECONDARY
    )
    screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

    title_surf = font_mgr.font_timer.render(spec["title"], True, theme.ACCENT_GOLD)
    screen.blit(title_surf, title_surf.get_rect(center=(center_x, 52)))

    sub_surf = font_mgr.font_small.render(spec["subtitle"], True, theme.TEXT_SECONDARY)
    screen.blit(sub_surf, sub_surf.get_rect(center=(center_x, 84)))

    container_w = min(740, sw - 72)
    container_x = center_x - container_w // 2
    pygame.draw.line(screen, theme.BORDER_SUBTLE, (container_x, 104), (container_x + container_w, 104), 1)

    sections = spec.get("sections", [])
    total_items = sum(len(s.get("items", [])) for s in sections)
    sec_count = len(sections)
    avail_h = max(360, sh - 168)
    overhead = sec_count * 24 + max(0, sec_count - 1) * 14 + max(0, total_items - sec_count) * 10
    card_h = max(84, min(104, (avail_h - overhead) // max(1, total_items)))
    card_gap = 10

    item_rects = []
    flat_idx = 0
    cursor_y = 120

    for sec in sections:
        sec_hdr = font_mgr.font_small.render(sec["heading"], True, theme.TEXT_MUTED)
        screen.blit(sec_hdr, (container_x + 2, cursor_y))
        cursor_y += 24

        items = sec.get("items", [])
        for item in items:
            card_rect = pygame.Rect(container_x, cursor_y, container_w, card_h)
            item_rects.append((card_rect, flat_idx, item["id"]))

            is_sel = (flat_idx == selected_idx)
            is_hover = card_rect.collidepoint(mouse_pos)
            active = is_sel or is_hover

            bg_col = theme.SURFACE_CARD_HOVER if active else theme.SURFACE_CARD
            border_col = theme.BORDER_ACCENT if is_sel else (theme.BORDER_HOVER if is_hover else theme.BORDER_SUBTLE)
            border_w = 2 if is_sel else 1

            pygame.draw.rect(screen, bg_col, card_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(screen, border_col, card_rect, width=border_w, border_radius=theme.RADIUS_MD)

            if is_sel:
                pygame.draw.rect(
                    screen,
                    theme.ACCENT_GOLD,
                    (card_rect.x + 1, card_rect.y + 14, 4, card_h - 28),
                    border_radius=2,
                )

            icon_size = 42
            icon_box = pygame.Rect(
                card_rect.x + 18,
                card_rect.y + (card_h - icon_size) // 2,
                icon_size,
                icon_size,
            )
            icon_bg = theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP
            icon_col = theme.ACCENT_GOLD if is_sel else theme.TEXT_SECONDARY
            pygame.draw.rect(screen, icon_bg, icon_box, border_radius=9)
            draw_hub_icon(screen, item.get("icon", ""), icon_box.centerx, icon_box.centery, icon_col)

            right_reserved = 20
            badge = item.get("badge")
            if badge:
                b_surf = font_mgr.font_small.render(badge, True, theme.ACCENT_GOLD if is_sel else theme.TEXT_MUTED)
                b_w = b_surf.get_width() + 16
                b_rect = pygame.Rect(card_rect.right - b_w - 18, card_rect.y + 14, b_w, 22)
                pygame.draw.rect(
                    screen,
                    theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP,
                    b_rect, border_radius=6,
                )
                pygame.draw.rect(
                    screen,
                    theme.BORDER_ACCENT if is_sel else theme.BORDER_SUBTLE,
                    b_rect, width=1, border_radius=6,
                )
                screen.blit(b_surf, b_surf.get_rect(center=b_rect.center))
                right_reserved = b_w + 32

            text_x = icon_box.right + 16
            title_max_w = max(120, card_rect.right - text_x - right_reserved)
            body_max_w = max(120, card_rect.right - text_x - (86 if is_sel else 24))

            title_col = theme.ACCENT_GOLD_SOFT if is_sel else theme.TEXT_PRIMARY
            title_font = font_mgr.font_label_bold if is_sel else font_mgr.font_label
            t_surf = _render_fitted_text(title_font, item["title"], title_col, title_max_w)
            screen.blit(t_surf, (text_x, card_rect.y + 13))

            s_surf = _render_fitted_text(font_mgr.font_small, item["subtitle"], theme.TEXT_SECONDARY, body_max_w)
            screen.blit(s_surf, (text_x, card_rect.y + 41))

            meta_txt = item.get("meta", "")
            if meta_txt:
                m_surf = _render_fitted_text(font_mgr.font_small, meta_txt, theme.TEXT_MUTED, body_max_w)
                screen.blit(m_surf, (text_x, card_rect.bottom - 26))

            if is_sel:
                launch_surf = font_mgr.font_small.render("enter →", True, theme.ACCENT_GOLD)
                screen.blit(launch_surf, launch_surf.get_rect(midright=(card_rect.right - 18, card_rect.bottom - 19)))

            flat_idx += 1
            cursor_y += card_h + card_gap

        cursor_y += 12

    footer = "↑/↓ navigate   ·   enter / space launch   ·   esc / backspace back"
    f_surf = font_mgr.font_small.render(footer, True, theme.TEXT_MUTED)
    screen.blit(f_surf, f_surf.get_rect(center=(center_x, sh - 28)))

    return item_rects, back_rect

"""
Shared Module Hub UI Renderer.

Reusable landing-page layout for KeySight modules (Practice Hub, Lessons Hub,
Evaluations Hub, etc.) with sectioned 2-column cards, keyboard-first navigation,
mouse hover/click hitboxes, and colorblind-friendly active indicators.
"""

import pygame
import theme


def draw_hub_icon(screen, icon_kind, cx, cy, color):
    """Draw a minimal geometric icon centered at (cx, cy) inside a card badge."""
    if icon_kind == "infinity":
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
    elif icon_kind == "falling":
        # Falling Words — descending arrow + stepped bars
        pygame.draw.line(screen, color, (cx - 6, cy - 7), (cx + 6, cy - 7), 2)
        pygame.draw.line(screen, color, (cx, cy - 4), (cx, cy + 6), 2)
        pygame.draw.lines(screen, color, False, [(cx - 5, cy + 2), (cx, cy + 7), (cx + 5, cy + 2)], 2)
    elif icon_kind == "bolt":
        # Combo Streak Sprint — lightning bolt
        pts = [(cx + 2, cy - 9), (cx - 5, cy + 1), (cx, cy + 1), (cx - 2, cy + 9), (cx + 5, cy - 1), (cx, cy - 1)]
        pygame.draw.polygon(screen, color, pts, width=2)
    else:
        pygame.draw.rect(screen, color, pygame.Rect(cx - 7, cy - 5, 14, 10), width=2, border_radius=3)


def build_practice_hub_spec(weak_keys=None):
    """Build the sectioned card specification for the Practice Hub."""
    if weak_keys:
        wk_meta = "Targets: " + "  ".join(k.upper() for k in weak_keys[:6])
    else:
        wk_meta = "Uses your top mistyped keys (default tricky set)"

    return {
        "title": "PRACTICE",
        "subtitle": "Guided drills, endless keyboard practice, and typing games",
        "sections": [
            {
                "heading": "SANDBOX & DRILLS",
                "items": [
                    {
                        "id": "free_practice",
                        "title": "Free Practice",
                        "subtitle": "Endless typing with live keyboard heatmap & finger zones",
                        "meta": "No word limit  ·  Pause anytime for summary",
                        "badge": "ENDLESS",
                        "icon": "infinity",
                    },
                    {
                        "id": "weak_keys",
                        "title": "Weak-Key Drills",
                        "subtitle": "Auto-weighted word sets focused on your hardest keys",
                        "meta": wk_meta,
                        "badge": "DRILL",
                        "icon": "target",
                    },
                ],
            },
            {
                "heading": "TYPING GAMES",
                "items": [
                    {
                        "id": "falling_words",
                        "title": "Falling Words",
                        "subtitle": "Type descending words before they reach the floor",
                        "meta": "5 lives  ·  Wave speed ramp  ·  High score",
                        "badge": "ARCADE",
                        "icon": "falling",
                    },
                    {
                        "id": "combo_sprint",
                        "title": "Combo Streak Sprint",
                        "subtitle": "Build clean accuracy streaks for up to 4x score multipliers",
                        "meta": "30s / 60s sprint  ·  Mistakes reset streak",
                        "badge": "SPRINT",
                        "icon": "bolt",
                    },
                ],
            },
        ],
    }


def flatten_hub_items(spec):
    """Return a flat ordered list of item dicts from a hub spec."""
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


def draw_module_hub(screen, font_mgr, spec, selected_idx, mouse_pos=(0, 0)):
    """Render a reusable single-column Module Hub screen.

    Returns (item_rects, back_rect) where:
      - item_rects: [(pygame.Rect, flat_idx, item_id), ...]
      - back_rect:  pygame.Rect for the top-left '← Menu' button
    """
    sw, sh = screen.get_size()
    screen.fill(theme.BG_CANVAS)
    center_x = sw // 2

    # Top-left Back button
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

    # Header
    title_surf = font_mgr.font_timer.render(spec["title"], True, theme.ACCENT_GOLD)
    screen.blit(title_surf, title_surf.get_rect(center=(center_x, 52)))

    sub_surf = font_mgr.font_small.render(spec["subtitle"], True, theme.TEXT_SECONDARY)
    screen.blit(sub_surf, sub_surf.get_rect(center=(center_x, 84)))

    container_w = min(740, sw - 72)
    container_x = center_x - container_w // 2
    pygame.draw.line(screen, theme.BORDER_SUBTLE, (container_x, 104), (container_x + container_w, 104), 1)

    # Single-column sectioned card layout (scales card height gently if window is tight)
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

            # Left accent bar when selected (non-color-only focus cue)
            if is_sel:
                pygame.draw.rect(
                    screen,
                    theme.ACCENT_GOLD,
                    (card_rect.x + 1, card_rect.y + 14, 4, card_h - 28),
                    border_radius=2,
                )

            # Icon container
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

            # Badge pill (top-right)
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

            # Title, subtitle & meta (safely fitted inside card width)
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

    # Footer controls hint
    footer = "↑/↓ navigate   ·   enter / space launch   ·   esc / backspace back"
    f_surf = font_mgr.font_small.render(footer, True, theme.TEXT_MUTED)
    screen.blit(f_surf, f_surf.get_rect(center=(center_x, sh - 28)))

    return item_rects, back_rect

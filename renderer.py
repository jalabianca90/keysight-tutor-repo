import math
import time
import pygame
from font_loader import FontManager
from model import CharState, InputMode, TestCategory, AppScreenState
from engine import GameState
import stats_manager
import theme
from hub_ui import draw_hero_panel, draw_hero_inner_shadow


def ease_out_cubic(u):
    u = max(0.0, min(1.0, u))
    return 1.0 - (1.0 - u) ** 3


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.font_mgr = FontManager()

        # Layout parameters
        self.max_test_width = 1000
        self.font_size = 48
        self.line_height = int(1.5 * self.font_size)  # 72px
        self.visible_lines = 3
        self.viewport_height = self.visible_lines * self.line_height  # 216px
        self.word_pad = round(self.font_size * 0.4)  # ~19px extra space pad

        # Pre-render glyph cache: (char_val, char_state) -> Surface
        self.glyph_cache = {}
        self._pre_render_glyphs()

        # Caret motion & blink state
        self.caret_start_x = 0.0
        self.caret_start_y = 0.0
        self.caret_target_x = 0.0
        self.caret_target_y = 0.0
        self.caret_curr_x = 0.0
        self.caret_curr_y = 0.0
        self.caret_move_start_time = 0.0
        self.caret_duration = 0.090  # 90ms ease-out glide

        # Scroll offset animation
        self.scroll_start_y = 0.0
        self.scroll_target_y = 0.0
        self.scroll_curr_y = 0.0
        self.scroll_start_time = 0.0
        self.scroll_duration = 0.120  # 120ms ease-out scroll

        # Zen chrome auto-fade (255 = full visibility, ~65 = dimmed while typing)
        self.zen_alpha = 255.0
        self._last_frame_time = time.monotonic()

        # Results overlay fade-in animation
        self.results_start_time = 0.0

        # Wrong-key micro-shake animation
        self.shake_start_time = 0.0
        self.shake_duration = 0.140

        # Unified interactive hitboxes (populated each frame during render)
        self.home_item_rects = []       # [(pygame.Rect, idx), ...]
        self.home_exit_rect = None      # pygame.Rect or None
        self.nav_hitboxes = []          # [(pygame.Rect, action, value), ...]
        self.pause_item_rects = []      # [(pygame.Rect, idx), ...]
        self.results_button_rects = []  # [(pygame.Rect, action), ...]
        self.settings_item_rects = []   # [(pygame.Rect, idx), ...]
        self.feedback_item_rects = []   # [(pygame.Rect, idx), ...]
        self.stats_tab_rects = []       # [(pygame.Rect, tab_idx), ...]
        self.stats_back_rect = None     # pygame.Rect or None
        self.settings_back_rect = None  # pygame.Rect or None
        self.feedback_back_rect = None  # pygame.Rect or None

    def trigger_error_shake(self):
        self.shake_start_time = time.monotonic()

    def refresh_theme(self):
        """Clear and rebuild cached glyph surfaces after a theme change."""
        self.glyph_cache.clear()
        self._pre_render_glyphs()

    def _pre_render_glyphs(self):
        """Pre-render character surfaces for all states so font.render is never called inside draw()."""
        char_set = [chr(i) for i in range(32, 127)]
        states = [
            (CharState.PENDING, theme.TEXT_MUTED, None),
            (CharState.CORRECT, theme.TEXT_PRIMARY, None),
            (CharState.INCORRECT, theme.ERROR_FG, theme.ERROR_BG),
            (CharState.EXTRA, theme.ERROR_FG, theme.ERROR_BG),
        ]
        for ch in char_set:
            for state, fg, bg in states:
                surf = self.font_mgr.render_tracked_char(ch, fg, self.font_size, bg)
                self.glyph_cache[(ch, state)] = surf

    def get_cached_glyph(self, char, state):
        key = (char, state)
        if key not in self.glyph_cache:
            fg = theme.ERROR_FG if state in (CharState.INCORRECT, CharState.EXTRA) else theme.TEXT_PRIMARY
            bg = theme.ERROR_BG if state in (CharState.INCORRECT, CharState.EXTRA) else None
            self.glyph_cache[key] = self.font_mgr.render_tracked_char(char, fg, self.font_size, bg)
        return self.glyph_cache[key]

    # ─────────────────────────────────────────────────────────────────────────
    # Main render dispatch
    # ─────────────────────────────────────────────────────────────────────────

    def render(self, engine=None, nav_options=None, app_screen=AppScreenState.HOME_MENU,
               pause_open=False, pause_selected_idx=0, home_selected_idx=0,
               keyboard_view=None, mouse_pos=(0, 0), settings=None,
               settings_selected_idx=0, settings_from_pause=False,
               feedback_selected_idx=0, results_selected_idx=0,
               stats_cache=None, stats_tab_idx=0, key_burner_ranked=None):
        now = time.monotonic()
        dt = max(0.001, min(0.1, now - self._last_frame_time))
        self._last_frame_time = now

        sw, sh = self.screen.get_size()
        self.home_item_rects = []
        self.home_exit_rect = None
        self.nav_hitboxes = []
        self.pause_item_rects = []
        self.results_button_rects = []
        self.settings_item_rects = []
        self.feedback_item_rects = []
        self.stats_tab_rects = []
        self.stats_back_rect = None
        self.settings_back_rect = None
        self.feedback_back_rect = None

        zen_enabled = bool(settings.get("zen_typing", False)) if settings else False

        # Update Zen fade alpha for typing screens (only fades when zen_typing is enabled)
        is_actively_typing = (
            zen_enabled
            and app_screen in (AppScreenState.TYPING_TEST, AppScreenState.PRACTICE_MODE)
            and engine is not None
            and engine.state == GameState.RUNNING
            and not pause_open
            and mouse_pos[1] > 105
        )
        target_alpha = 65.0 if is_actively_typing else 255.0
        fade_speed = 900.0 * dt
        if self.zen_alpha < target_alpha:
            self.zen_alpha = min(target_alpha, self.zen_alpha + fade_speed)
        elif self.zen_alpha > target_alpha:
            self.zen_alpha = max(target_alpha, self.zen_alpha - fade_speed)

        if app_screen == AppScreenState.HOME_MENU:
            self._draw_home_menu(sw, sh, home_selected_idx, mouse_pos)

        elif app_screen == AppScreenState.STATS_VIEW:
            self._draw_home_stats(sw, sh, mouse_pos, stats_cache=stats_cache, tab_idx=stats_tab_idx, keyboard_view=keyboard_view)

        elif app_screen == AppScreenState.SETTINGS_VIEW:
            self._draw_settings_view(sw, sh, settings, settings_selected_idx, mouse_pos, settings_from_pause)

        elif app_screen == AppScreenState.FEEDBACK_SETTINGS_VIEW:
            self._draw_feedback_settings_view(sw, sh, settings, feedback_selected_idx, mouse_pos)

        elif app_screen == AppScreenState.LESSONS_MODE:
            self._draw_lessons_placeholder(sw, sh)
            if pause_open:
                self._draw_contextual_pause_menu(
                    engine=None, nav_options=None,
                    app_screen=app_screen,
                    selected_idx=pause_selected_idx,
                    sw=sw, sh=sh
                )
            else:
                self._draw_footer_for_screen(app_screen, sw, sh, pause_open=False)

        elif app_screen in (AppScreenState.TYPING_TEST, AppScreenState.PRACTICE_MODE):
            self.screen.fill(theme.BG_TYPING)
            self._draw_module_screen(
                engine, nav_options, app_screen, sw, sh, now, keyboard_view, mouse_pos,
                settings=settings, key_burner_ranked=key_burner_ranked,
            )

            if pause_open:
                self._draw_contextual_pause_menu(
                    engine=engine, nav_options=nav_options,
                    app_screen=app_screen,
                    selected_idx=pause_selected_idx,
                    sw=sw, sh=sh
                )
            elif engine and engine.state == GameState.FINISHED:
                self._draw_results_overlay(
                    engine, now, sw, sh, mouse_pos,
                    selected_idx=results_selected_idx,
                    key_burner_ranked=key_burner_ranked,
                    app_screen=app_screen,
                )
            else:
                self._draw_footer_for_screen(
                    app_screen, sw, sh,
                    pause_open=False,
                    game_state=engine.state if engine else GameState.IDLE,
                    alpha=int(self.zen_alpha)
                )

    # ─────────────────────────────────────────────────────────────────────────
    # HOME MENU SCREEN
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_home_menu(self, sw, sh, selected_idx, mouse_pos):
        """Render the redesigned Main Menu: Top-left Exit, Hero with animated icon backdrop, 2x3 module grid."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2
        now_t = pygame.time.get_ticks() / 1000.0

        menu_items = [
            ("lessons",  "Lessons",     "Progressive finger drills",          "SOON"),
            ("practice", "Practice",    "Exercises, drills & typing games",   None),
            ("test",     "Evaluations", "Timed & word-count speed runs",      None),
            ("stats",    "Stats",       "Session history & key analytics",    None),
            ("settings", "Settings",    "Display & typing preferences",       None),
            ("story",    "Story Mode",  "Generative AI interactive story",    "SOON"),
        ]

        # Top-left Exit button (keyboard focusable when selected_idx == -1)
        exit_lbl = self.font_mgr.font_nav.render("Exit", True, theme.TEXT_SECONDARY)
        exit_rect = pygame.Rect(32, 24, exit_lbl.get_width() + 44, 34)
        self.home_exit_rect = exit_rect
        is_exit_sel = (selected_idx == -1)
        is_exit_hover = exit_rect.collidepoint(mouse_pos)
        exit_active = is_exit_sel or is_exit_hover

        pygame.draw.rect(
            self.screen,
            theme.SURFACE_CARD_HOVER if exit_active else theme.SURFACE_CARD,
            exit_rect, border_radius=8,
        )
        pygame.draw.rect(
            self.screen,
            theme.ERROR_FG if is_exit_sel else (theme.BORDER_HOVER if is_exit_hover else theme.BORDER_SUBTLE),
            exit_rect, width=2 if is_exit_sel else 1, border_radius=8,
        )
        if is_exit_sel:
            pygame.draw.rect(
                self.screen, theme.ERROR_FG,
                pygame.Rect(exit_rect.x + 1, exit_rect.y + 8, 3, exit_rect.h - 16),
                border_radius=2,
            )
        exit_icon_col = theme.ERROR_FG if exit_active else theme.TEXT_SECONDARY
        ex_cx, ex_cy = exit_rect.x + 18, exit_rect.centery
        pygame.draw.line(self.screen, exit_icon_col, (ex_cx - 4, ex_cy - 4), (ex_cx + 4, ex_cy + 4), 2)
        pygame.draw.line(self.screen, exit_icon_col, (ex_cx + 4, ex_cy - 4), (ex_cx - 4, ex_cy + 4), 2)
        exit_txt = self.font_mgr.font_nav_bold if is_exit_sel else self.font_mgr.font_nav
        exit_txt_surf = exit_txt.render(
            "Exit", True, theme.ERROR_FG if is_exit_sel else (theme.TEXT_PRIMARY if is_exit_hover else theme.TEXT_SECONDARY)
        )
        self.screen.blit(exit_txt_surf, exit_txt_surf.get_rect(midleft=(exit_rect.x + 30, exit_rect.centery)))

        # Compact Header matching Practice Hub
        title_surf = self.font_mgr.font_timer.render("KEYSIGHT", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, 42)))

        # Subtle top hairline aligned to the content container
        container_w = min(1120, sw - 56)
        container_x = center_x - container_w // 2
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (container_x, 70), (container_x + container_w, 70), 1)

        # Determine which icon animates in the Hero backdrop
        if is_exit_sel:
            hero_icon_kind = "exit"
            hero_caption = "EXIT  ·  Press Enter to close KeySight"
            hero_border = theme.ERROR_FG
        else:
            hi_idx = max(0, min(selected_idx, len(menu_items) - 1))
            hero_icon_kind, hi_label, hi_sub, hi_badge = menu_items[hi_idx]
            hero_caption = f"{hi_label.upper()}  ·  {hi_sub}"
            if hi_badge == "SOON":
                hero_caption += "  (Coming Soon)"
            hero_border = theme.BORDER_SUBTLE if hi_badge == "SOON" else theme.BORDER_ACCENT

        # ── Vertical Split: Top Hero Banner + Bottom 2x3 Module Grid ─────────
        content_top = 86
        content_bottom = sh - 48
        avail_h = max(420, content_bottom - content_top)
        section_gap = 20

        hero_h = max(210, min(285, int(avail_h * 0.48)))
        hero_rect = pygame.Rect(container_x, content_top, container_w, hero_h)

        # ── TOP HALF: HERO BANNER WITH ANIMATED ICON BACKDROP ────────────────
        screen_dst = self.screen
        draw_hero_panel(screen_dst, hero_rect)

        # Animated expanded icon layer clipped strictly to hero interior
        self._draw_home_hero_animation(hero_rect, hero_icon_kind, now_t)

        # Shared recessed inner shadow layered over the backdrop
        draw_hero_inner_shadow(screen_dst, hero_rect)

        # Subtle highlighted-module pill near bottom center of Hero
        cap_surf = self.font_mgr.font_small.render(
            hero_caption, True, theme.ERROR_FG if is_exit_sel else theme.TEXT_SECONDARY
        )
        cap_w = min(hero_rect.w - 40, cap_surf.get_width() + 28)
        cap_rect = pygame.Rect(hero_rect.centerx - cap_w // 2, hero_rect.bottom - 38, cap_w, 24)
        cap_bg = pygame.Surface((cap_rect.w, cap_rect.h), pygame.SRCALPHA)
        pygame.draw.rect(
            cap_bg,
            (theme.SURFACE_PILL[0], theme.SURFACE_PILL[1], theme.SURFACE_PILL[2], 220),
            cap_bg.get_rect(), border_radius=6,
        )
        pygame.draw.rect(cap_bg, hero_border, cap_bg.get_rect(), width=1, border_radius=6)
        screen_dst.blit(cap_bg, cap_rect)
        screen_dst.blit(cap_surf, cap_surf.get_rect(center=cap_rect.center))

        # ── BOTTOM HALF: 2-ROW × 3-COLUMN MODULE GRID ────────────────────────
        grid_top = hero_rect.bottom + section_gap
        grid_hdr = self.font_mgr.font_small.render("MODULES", True, theme.TEXT_MUTED)
        screen_dst.blit(grid_hdr, (container_x + 2, grid_top))
        grid_y0 = grid_top + 22

        cols = 3
        rows_count = 2
        col_gap = 14
        row_gap = 14
        card_w = (container_w - col_gap * (cols - 1)) // cols
        grid_avail_h = max(160, content_bottom - grid_y0)
        card_h = max(84, min(124, (grid_avail_h - row_gap * (rows_count - 1)) // rows_count))

        for i, (icon_kind, label, subtitle, badge) in enumerate(menu_items):
            r = i // cols
            c = i % cols
            cx = container_x + c * (card_w + col_gap)
            cy = grid_y0 + r * (card_h + row_gap)
            card_rect = pygame.Rect(cx, cy, card_w, card_h)
            self.home_item_rects.append((card_rect, i))

            is_soon = (badge == "SOON")
            is_sel = (i == selected_idx)
            is_hovered = card_rect.collidepoint(mouse_pos)
            active = is_sel or is_hovered

            if is_soon and not is_sel and not is_hovered:
                bg_col = theme.SURFACE_PILL
            else:
                bg_col = theme.SURFACE_CARD_HOVER if active else theme.SURFACE_CARD
            border_col = theme.BORDER_ACCENT if is_sel else (theme.BORDER_HOVER if is_hovered else theme.BORDER_SUBTLE)
            border_w = 2 if is_sel else 1

            pygame.draw.rect(screen_dst, bg_col, card_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(screen_dst, border_col, card_rect, width=border_w, border_radius=theme.RADIUS_MD)

            if is_sel:
                pygame.draw.rect(
                    screen_dst,
                    theme.TEXT_MUTED if is_soon else theme.ACCENT_GOLD,
                    pygame.Rect(card_rect.x + 1, card_rect.y + 14, 4, card_h - 28),
                    border_radius=2,
                )

            # Icon badge (top-left of card)
            icon_box = pygame.Rect(card_rect.x + 16, card_rect.y + 14, 38, 38)
            icon_bg = theme.SURFACE_PILL_ACTIVE if (is_sel and not is_soon) else theme.SURFACE_KEYCAP
            pygame.draw.rect(screen_dst, icon_bg, icon_box, border_radius=8)
            icon_col = (
                theme.TEXT_MUTED if (is_soon and not is_sel)
                else (theme.ACCENT_GOLD if is_sel else theme.TEXT_SECONDARY)
            )
            self._draw_menu_icon(icon_kind, icon_box, icon_col)

            # Optional SOON pill (top-right)
            if badge:
                b_surf = self.font_mgr.font_small.render(badge, True, theme.TEXT_MUTED)
                b_w = b_surf.get_width() + 14
                b_rect = pygame.Rect(card_rect.right - b_w - 14, card_rect.y + 16, b_w, 22)
                pygame.draw.rect(screen_dst, theme.SURFACE_KEYCAP, b_rect, border_radius=6)
                pygame.draw.rect(screen_dst, theme.BORDER_SUBTLE, b_rect, width=1, border_radius=6)
                screen_dst.blit(b_surf, b_surf.get_rect(center=b_rect.center))
            elif is_sel:
                ax = card_rect.right - 20
                ay = card_rect.y + 27
                pygame.draw.lines(
                    screen_dst, theme.ACCENT_GOLD, False,
                    [(ax - 4, ay - 4), (ax, ay), (ax - 4, ay + 4)], 2,
                )

            # Title & subtitle cleanly laid out below/beside icon
            text_x = icon_box.right + 12
            lbl_col = (
                theme.TEXT_MUTED if (is_soon and not is_sel)
                else (theme.ACCENT_GOLD_SOFT if is_sel else theme.TEXT_PRIMARY)
            )
            lbl_font = self.font_mgr.font_label_bold if is_sel else self.font_mgr.font_label
            lbl_surf = lbl_font.render(label, True, lbl_col)
            screen_dst.blit(lbl_surf, (text_x, icon_box.centery - lbl_surf.get_height() // 2))

            sub_col = theme.TEXT_SECONDARY if active else theme.TEXT_MUTED
            if is_soon and not active:
                sub_col = theme.TEXT_DIM
            sub_surf = self.font_mgr.font_small.render(subtitle, True, sub_col)
            screen_dst.blit(sub_surf, (card_rect.x + 16, card_rect.bottom - 28))

        # Bottom hint bar with contextual keycap pills
        self._draw_home_footer(sw, sh, exit_focused=is_exit_sel)

    def _draw_home_hero_animation(self, hero_rect, icon_kind, t):
        """Render a subtle, expanded, animated background version of the highlighted module's icon."""
        w, h = hero_rect.w - 4, hero_rect.h - 4
        if w <= 20 or h <= 20:
            return
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        cx, cy = w // 2, h // 2

        # Soft theme-aware accent & muted tones with low alpha so title stays dominant
        acc = (*theme.ACCENT_GOLD, 52)
        acc_strong = (*theme.ACCENT_GOLD_SOFT, 88)
        muted = (*theme.BORDER_HOVER, 60)
        err = (*theme.ERROR_FG, 65)

        if icon_kind == "practice":
            # Expanded 9x3 virtual keyboard keycap grid with gentle typing-wave ripple
            cols, rows = 9, 3
            kw, kh = 46, 36
            gap = 12
            grid_w = cols * kw + (cols - 1) * gap
            grid_h = rows * kh + (rows - 1) * gap
            x0 = cx - grid_w // 2
            y0 = cy - grid_h // 2
            for r in range(rows):
                row_offset = r * 14 - 14
                for c in range(cols):
                    wave = 0.5 + 0.5 * math.sin(t * 2.8 - c * 0.65 - r * 0.9)
                    rect = pygame.Rect(x0 + c * (kw + gap) + row_offset, y0 + r * (kh + gap), kw, kh)
                    fill_a = int(16 + wave * 34)
                    bdr_a = int(32 + wave * 68)
                    fill_col = (*theme.ACCENT_GOLD, fill_a) if wave > 0.72 else (*theme.BORDER_HOVER, fill_a)
                    bdr_col = (*theme.ACCENT_GOLD, bdr_a) if wave > 0.72 else (*theme.BORDER_HOVER, bdr_a)
                    pygame.draw.rect(layer, fill_col, rect, border_radius=7)
                    pygame.draw.rect(layer, bdr_col, rect, width=2 if wave > 0.85 else 1, border_radius=7)

        elif icon_kind == "lessons":
            # Expanded ascending mastery bars gently filling and stepping forward
            bar_specs = [
                (-66, 0.88, 0.0),
                (-22, 0.66, 1.1),
                (22,  0.46, 2.2),
                (66,  0.28, 3.3),
            ]
            max_bw = min(560, int(w * 0.62))
            x0 = cx - max_bw // 2
            for dy, base_frac, phase in bar_specs:
                prog = 0.5 + 0.5 * math.sin(t * 1.4 + phase)
                bw = int(max_bw * (base_frac * (0.78 + 0.22 * prog)))
                track = pygame.Rect(x0, cy + dy - 11, max_bw, 22)
                pygame.draw.rect(layer, (*theme.BORDER_HOVER, 28), track, border_radius=11)
                fill = pygame.Rect(x0, cy + dy - 11, max(24, bw), 22)
                fill_c = (*theme.ACCENT_GOLD, int(30 + prog * 42))
                pygame.draw.rect(layer, fill_c, fill, border_radius=11)
                pygame.draw.circle(layer, (*theme.ACCENT_GOLD_SOFT, 95), (fill.right - 11, fill.centery), 5)

        elif icon_kind == "test":
            # Expanded terminal chevron '>' + sweeping typing lines + blinking cursor
            lx = int(w * 0.20)
            chev_shift = int(math.sin(t * 2.2) * 8)
            pts = [
                (lx + chev_shift, cy - 58),
                (lx + 48 + chev_shift, cy),
                (lx + chev_shift, cy + 58),
            ]
            pygame.draw.lines(layer, acc_strong, False, pts, 7)

            # Echo chevron trailing behind
            pts_echo = [(px - 28, py) for px, py in pts]
            pygame.draw.lines(layer, (*theme.ACCENT_GOLD, 32), False, pts_echo, 4)

            # Sweeping text-line bars on the right half
            rx = int(w * 0.34)
            bar_max = int(w * 0.46)
            for idx, dy in enumerate((-48, -16, 16, 48)):
                sweep = (t * 0.42 + idx * 0.23) % 1.0
                bw = max(40, int(bar_max * (0.28 + 0.72 * math.sin(sweep * math.pi))))
                pygame.draw.rect(layer, muted if idx != 1 else acc, (rx, cy + dy - 6, bw, 12), border_radius=6)

            # Blinking tall caret
            caret_on = (math.sin(t * 5.2) > 0)
            if caret_on:
                cur_x = rx + int(bar_max * (0.35 + 0.35 * math.sin(t * 0.9)))
                pygame.draw.rect(layer, (*theme.ACCENT_GOLD_SOFT, 105), (cur_x, cy - 64, 6, 128), border_radius=3)

        elif icon_kind == "stats":
            # Expanded animated bar chart + faint trendline curve
            num_bars = 9
            bw = 34
            gap = 24
            total_bw = num_bars * bw + (num_bars - 1) * gap
            x0 = cx - total_bw // 2
            base_y = h - 28
            trend_pts = []
            for i in range(num_bars):
                base_h = 0.26 + 0.50 * (i / (num_bars - 1))
                osc = 0.16 * math.sin(t * 1.9 + i * 0.75)
                bh = max(22, int((h - 64) * max(0.15, min(0.95, base_h + osc))))
                rect = pygame.Rect(x0 + i * (bw + gap), base_y - bh, bw, bh)
                col = acc if i >= num_bars - 3 else (*theme.BORDER_HOVER, 48)
                pygame.draw.rect(layer, col, rect, border_radius=6)
                pygame.draw.rect(layer, (*theme.ACCENT_GOLD, 65 if i >= num_bars - 3 else 30), rect, width=1, border_radius=6)
                trend_pts.append((rect.centerx, rect.y - 6))
            pygame.draw.lines(layer, acc_strong, False, trend_pts, 3)
            for pt in trend_pts:
                pygame.draw.circle(layer, (*theme.ACCENT_GOLD_SOFT, 100), pt, 4)

        elif icon_kind == "settings":
            # Expanded 3 horizontal slider tracks with smoothly gliding knobs
            track_w = min(560, int(w * 0.64))
            x0 = cx - track_w // 2
            for dy, speed, phase, amp in (
                (-54, 1.15, 0.0, 0.36),
                (0,   0.85, 2.1, 0.42),
                (54,  1.45, 4.0, 0.30),
            ):
                ty = cy + dy
                pygame.draw.rect(layer, muted, (x0, ty - 5, track_w, 10), border_radius=5)
                frac = 0.5 + amp * math.sin(t * speed + phase)
                kx = x0 + int(track_w * frac)
                pygame.draw.rect(layer, acc, (x0, ty - 5, max(10, kx - x0), 10), border_radius=5)
                pygame.draw.circle(layer, (*theme.ACCENT_GOLD, 40), (kx, ty), 24)
                pygame.draw.circle(layer, acc_strong, (kx, ty), 15, width=3)
                pygame.draw.circle(layer, (*theme.SURFACE_CARD, 220), (kx, ty), 9)

        elif icon_kind == "story":
            # Expanded open book + drifting generative constellation nodes/sparks
            bw = 118
            bh = 72
            for sign in (-1, 1):
                pts = [
                    (cx, cy - bh // 2 + 12),
                    (cx + sign * bw, cy - bh // 2 - 4),
                    (cx + sign * bw, cy + bh // 2 + 6),
                    (cx, cy + bh // 2 + 18),
                ]
                pygame.draw.polygon(layer, (*theme.ACCENT_GOLD, 22), pts)
                pygame.draw.polygon(layer, (*theme.ACCENT_GOLD, 62), pts, width=2)

            # Floating branching nodes above & beside the book
            nodes = []
            for i in range(10):
                ang = i * (math.pi * 2 / 10) + t * 0.25
                rx = math.cos(ang) * (185 + 28 * math.sin(t * 1.1 + i))
                ry = math.sin(ang) * (66 + 14 * math.cos(t * 1.3 + i))
                nx, ny = int(cx + rx), int(cy + ry)
                nodes.append((nx, ny))
                pulse = 0.5 + 0.5 * math.sin(t * 2.4 + i * 0.9)
                pygame.draw.circle(layer, (*theme.ACCENT_GOLD_SOFT, int(45 + pulse * 60)), (nx, ny), int(3 + pulse * 3))
            for i in range(len(nodes)):
                pygame.draw.line(layer, (*theme.BORDER_HOVER, 38), nodes[i], nodes[(i + 1) % len(nodes)], 1)

        elif icon_kind == "exit":
            # Expanded subtle breathing geometric X
            pulse = 0.5 + 0.5 * math.sin(t * 2.6)
            arm = int(68 + pulse * 14)
            pygame.draw.circle(layer, (*theme.ERROR_FG, int(24 + pulse * 24)), (cx, cy), arm + 24, width=2)
            pygame.draw.line(layer, err, (cx - arm, cy - arm), (cx + arm, cy + arm), 8)
            pygame.draw.line(layer, err, (cx + arm, cy - arm), (cx - arm, cy + arm), 8)

        self.screen.blit(layer, (hero_rect.x + 2, hero_rect.y + 2))

    def _draw_menu_icon(self, kind, rect, color):
        """Draw crisp minimal geometric icons inside Home Hub icon badges."""
        cx, cy = rect.center
        if kind == "test":
            # Minimal typing cursor / terminal bar
            pygame.draw.line(self.screen, color, (cx - 7, cy - 4), (cx - 2, cy), 2)
            pygame.draw.line(self.screen, color, (cx - 7, cy + 4), (cx - 2, cy), 2)
            pygame.draw.line(self.screen, color, (cx + 1, cy + 4), (cx + 7, cy + 4), 2)
        elif kind == "practice":
            # Mini 3x2 keyboard keycap grid
            for row in range(2):
                for col in range(3):
                    kx = cx - 8 + col * 6
                    ky = cy - 5 + row * 6
                    pygame.draw.rect(self.screen, color, pygame.Rect(kx, ky, 4, 4), border_radius=1)
        elif kind == "lessons":
            # Three ascending progress bars / steps
            pygame.draw.line(self.screen, color, (cx - 7, cy - 5), (cx + 7, cy - 5), 2)
            pygame.draw.line(self.screen, color, (cx - 7, cy), (cx + 3, cy), 2)
            pygame.draw.line(self.screen, color, (cx - 7, cy + 5), (cx - 1, cy + 5), 2)
        elif kind == "stats":
            # Minimal bar chart
            pygame.draw.rect(self.screen, color, pygame.Rect(cx - 7, cy + 1, 3, 6), border_radius=1)
            pygame.draw.rect(self.screen, color, pygame.Rect(cx - 2, cy - 4, 3, 11), border_radius=1)
            pygame.draw.rect(self.screen, color, pygame.Rect(cx + 3, cy - 7, 3, 14), border_radius=1)
        elif kind == "settings":
            # Minimal 3-slider icon
            for dy, knob_dx in ((-5, -3), (0, 3), (5, -1)):
                pygame.draw.line(self.screen, color, (cx - 7, cy + dy), (cx + 7, cy + dy), 2)
                pygame.draw.circle(self.screen, color, (cx + knob_dx, cy + dy), 3)
        elif kind == "story":
            # Minimal open book + spark star
            pygame.draw.polygon(
                self.screen, color,
                [(cx, cy - 5), (cx - 8, cy - 7), (cx - 8, cy + 6), (cx, cy + 8)],
                width=2,
            )
            pygame.draw.polygon(
                self.screen, color,
                [(cx, cy - 5), (cx + 8, cy - 7), (cx + 8, cy + 6), (cx, cy + 8)],
                width=2,
            )
        elif kind == "exit":
            # Minimal X mark
            pygame.draw.line(self.screen, color, (cx - 5, cy - 5), (cx + 5, cy + 5), 2)
            pygame.draw.line(self.screen, color, (cx + 5, cy - 5), (cx - 5, cy + 5), 2)

    def _draw_home_footer(self, sw, sh, exit_focused=False):
        """Render clean keycap-style navigation hints at the bottom of Home Menu."""
        if exit_focused:
            segments = [
                ("↓ / tab", "modules"),
                ("enter", "exit"),
                ("esc", "exit"),
            ]
        else:
            segments = [
                ("←/→/↑/↓", "navigate"),
                ("↑ / tab", "exit btn"),
                ("enter", "select"),
                ("click", "launch"),
            ]
        items = []
        total_w = 0
        gap = 22
        for key_txt, desc_txt in segments:
            k_surf = self.font_mgr.font_small.render(key_txt, True, theme.TEXT_SECONDARY)
            d_surf = self.font_mgr.font_small.render(desc_txt, True, theme.TEXT_MUTED)
            pill_w = k_surf.get_width() + 12
            seg_w = pill_w + 8 + d_surf.get_width()
            items.append((k_surf, d_surf, pill_w, seg_w))
            total_w += seg_w
        total_w += gap * (len(segments) - 1)

        x = (sw - total_w) // 2
        y = sh - 26
        for k_surf, d_surf, pill_w, seg_w in items:
            pill_rect = pygame.Rect(x, y - 11, pill_w, 22)
            pygame.draw.rect(self.screen, theme.SURFACE_KEYCAP, pill_rect, border_radius=5)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, pill_rect, width=1, border_radius=5)
            self.screen.blit(k_surf, k_surf.get_rect(center=pill_rect.center))
            self.screen.blit(d_surf, d_surf.get_rect(midleft=(pill_rect.right + 8, y)))
            x += seg_w + gap

    # ─────────────────────────────────────────────────────────────────────────
    # STATS VIEW SCREEN (from Home)
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_home_stats(self, sw, sh, mouse_pos=(0, 0), stats_cache=None, tab_idx=0, keyboard_view=None):
        """Tabbed Stats Dashboard (Overview | Heatmap | History) using cached stats."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2
        stats = stats_cache if stats_cache is not None else stats_manager.compute_stats_summary()

        # Clickable Back pill in top-left
        back_label = self.font_mgr.font_nav.render("← Menu", True, theme.TEXT_SECONDARY)
        back_rect = pygame.Rect(32, 28, back_label.get_width() + 26, 34)
        self.stats_back_rect = back_rect
        is_back_hover = back_rect.collidepoint(mouse_pos)
        pygame.draw.rect(
            self.screen,
            theme.SURFACE_CARD_HOVER if is_back_hover else theme.SURFACE_CARD,
            back_rect, border_radius=8
        )
        pygame.draw.rect(
            self.screen,
            theme.BORDER_ACCENT if is_back_hover else theme.BORDER_SUBTLE,
            back_rect, width=1, border_radius=8
        )
        back_txt = self.font_mgr.font_nav.render(
            "← Menu", True, theme.ACCENT_GOLD_SOFT if is_back_hover else theme.TEXT_SECONDARY
        )
        self.screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

        # Title
        title_surf = self.font_mgr.font_timer.render("STATS DASHBOARD", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, 48)))

        # Segmented Tab Bar
        tabs = ["Overview", "Heatmap", "History"]
        tab_w, tab_h, tab_gap = 122, 30, 6
        bar_pad = 4
        bar_w = len(tabs) * tab_w + (len(tabs) - 1) * tab_gap + bar_pad * 2
        bar_h = tab_h + bar_pad * 2
        bar_x = center_x - bar_w // 2
        bar_y = 80
        bar_rect = pygame.Rect(bar_x, bar_y, bar_w, bar_h)
        pygame.draw.rect(self.screen, theme.SURFACE_PILL, bar_rect, border_radius=9)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, bar_rect, width=1, border_radius=9)

        for i, t_name in enumerate(tabs):
            tx = bar_x + bar_pad + i * (tab_w + tab_gap)
            t_rect = pygame.Rect(tx, bar_y + bar_pad, tab_w, tab_h)
            self.stats_tab_rects.append((t_rect, i))
            is_active = (i == tab_idx)
            is_hover = t_rect.collidepoint(mouse_pos)
            if is_active:
                pygame.draw.rect(self.screen, theme.SURFACE_PILL_ACTIVE, t_rect, border_radius=6)
                txt_col = theme.ACCENT_GOLD
                font = self.font_mgr.font_nav_bold
            elif is_hover:
                pygame.draw.rect(self.screen, theme.SURFACE_PILL_HOVER, t_rect, border_radius=6)
                txt_col = theme.TEXT_PRIMARY
                font = self.font_nav_font if hasattr(self, "font_nav_font") else self.font_mgr.font_nav
            else:
                txt_col = theme.TEXT_MUTED
                font = self.font_mgr.font_nav
            t_surf = font.render(t_name, True, txt_col)
            self.screen.blit(t_surf, t_surf.get_rect(center=t_rect.center))

        content_w = min(920, sw - 80)
        content_x = center_x - content_w // 2
        content_y = 138

        if tab_idx == 0:
            self._draw_stats_overview_tab(stats, content_x, content_y, content_w, sh, mouse_pos)
        elif tab_idx == 1:
            self._draw_stats_heatmap_tab(stats, content_x, content_y, content_w, sh, keyboard_view)
        else:
            self._draw_stats_history_tab(stats, content_x, content_y, content_w, sh)

        # Footer
        back_surf = self.font_mgr.font_small.render(
            "←/→ switch tab   ·   esc / backspace  return to main menu", True, theme.TEXT_MUTED
        )
        self.screen.blit(back_surf, back_surf.get_rect(center=(center_x, sh - 28)))

    def _draw_stats_overview_tab(self, stats, x, y, w, sh, mouse_pos):
        """Overview tab: KPI cards, WPM & Accuracy trend chart, and top mistyped keys."""
        # 3 Summary KPI tiles
        gap = 16
        box_w = (w - gap * 2) // 3
        box_h = 84
        box_data = [
            ("TESTS RUN",     str(stats["total_tests"]), theme.TEXT_PRIMARY),
            ("AVG / TOP WPM", f"{stats['avg_wpm']} / {stats['top_wpm']}", theme.ACCENT_GOLD),
            ("AVG ACCURACY",  f"{stats['avg_acc']}%", theme.SUCCESS_FG),
        ]
        for b_idx, (b_label, b_val, b_col) in enumerate(box_data):
            bx = x + b_idx * (box_w + gap)
            b_rect = pygame.Rect(bx, y, box_w, box_h)
            pygame.draw.rect(self.screen, theme.SURFACE_CARD, b_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, b_rect, width=1, border_radius=theme.RADIUS_MD)
            l_surf = self.font_mgr.font_small.render(b_label, True, theme.TEXT_MUTED)
            self.screen.blit(l_surf, (bx + 18, y + 14))
            v_surf = self.font_mgr.font_heading.render(b_val, True, b_col)
            self.screen.blit(v_surf, (bx + 18, y + 40))

        # Trend Chart Card
        chart_y = y + box_h + 20
        chart_h = max(220, sh - chart_y - 148)
        chart_rect = pygame.Rect(x, chart_y, w, chart_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, chart_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, chart_rect, width=1, border_radius=theme.RADIUS_MD)

        hdr = self.font_mgr.font_small.render("WPM & ACCURACY TREND", True, theme.TEXT_MUTED)
        self.screen.blit(hdr, (x + 18, chart_y + 14))

        # Series legend in top-right of chart card
        wpm_lbl = self.font_mgr.font_small.render("WPM", True, theme.ACCENT_GOLD)
        acc_lbl = self.font_mgr.font_small.render("ACC %", True, theme.SUCCESS_FG)
        leg_x = x + w - 20
        self.screen.blit(acc_lbl, acc_lbl.get_rect(midright=(leg_x, chart_y + 20)))
        pygame.draw.line(self.screen, theme.SUCCESS_FG, (leg_x - acc_lbl.get_width() - 18, chart_y + 20), (leg_x - acc_lbl.get_width() - 6, chart_y + 20), 2)
        wpm_right = leg_x - acc_lbl.get_width() - 36
        self.screen.blit(wpm_lbl, wpm_lbl.get_rect(midright=(wpm_right, chart_y + 20)))
        pygame.draw.line(self.screen, theme.ACCENT_GOLD, (wpm_right - wpm_lbl.get_width() - 18, chart_y + 20), (wpm_right - wpm_lbl.get_width() - 6, chart_y + 20), 2)

        chart_tests = stats.get("chart_tests", [])
        plot_rect = pygame.Rect(x + 52, chart_y + 44, w - 92, chart_h - 70)
        if len(chart_tests) >= 2:
            self._draw_trend_chart(chart_tests, plot_rect, mouse_pos)
        else:
            empty_txt = "Complete at least 2 sessions to plot your WPM & accuracy trend."
            e_surf = self.font_mgr.font_nav.render(empty_txt, True, theme.TEXT_MUTED)
            self.screen.blit(e_surf, e_surf.get_rect(center=plot_rect.center))

        # Most Mistyped Keys Card
        err_y = chart_y + chart_h + 18
        err_box = pygame.Rect(x, err_y, w, 68)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, err_box, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_ERROR, err_box, width=1, border_radius=theme.RADIUS_MD)
        err_title_surf = self.font_mgr.font_small.render("MOST MISTYPED KEYS", True, theme.ERROR_FG)
        self.screen.blit(err_title_surf, (x + 18, err_y + 12))

        top_errors = stats.get("top_errors", [])
        if top_errors:
            px = x + 18
            py = err_y + 34
            for k, cnt in top_errors[:8]:
                pill_surf = self.font_mgr.font_small.render(f"{k}  {cnt}x", True, theme.TEXT_PRIMARY)
                pw = pill_surf.get_width() + 16
                p_rect = pygame.Rect(px, py, pw, 22)
                if p_rect.right > x + w - 16:
                    break
                pygame.draw.rect(self.screen, theme.ERROR_BG, p_rect, border_radius=5)
                pygame.draw.rect(self.screen, theme.BORDER_ERROR, p_rect, width=1, border_radius=5)
                self.screen.blit(pill_surf, pill_surf.get_rect(center=p_rect.center))
                px += pw + 8
        else:
            err_val_surf = self.font_mgr.font_nav.render("No mistyped keys recorded yet.", True, theme.TEXT_MUTED)
            self.screen.blit(err_val_surf, (x + 18, err_y + 34))

    def _draw_trend_chart(self, sessions, plot_rect, mouse_pos):
        """Render native Pygame WPM + Accuracy line chart with subtle area fill and hover tooltip."""
        wpms = [float(s.get("wpm", 0.0)) for s in sessions]
        accs = [float(s.get("accuracy", 100.0)) for s in sessions]
        max_wpm = max(max(wpms, default=10.0) * 1.15, 20.0)
        n = len(sessions)

        # Horizontal gridlines (4 levels)
        for i in range(4):
            gy = plot_rect.bottom - int((i / 3.0) * plot_rect.height)
            pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (plot_rect.left, gy), (plot_rect.right, gy), 1)
            w_val = int(round((i / 3.0) * max_wpm))
            wl = self.font_mgr.font_small.render(str(w_val), True, theme.TEXT_DIM)
            self.screen.blit(wl, wl.get_rect(midright=(plot_rect.left - 8, gy)))
            a_val = int(round((i / 3.0) * 100))
            al = self.font_mgr.font_small.render(f"{a_val}%", True, theme.TEXT_DIM)
            self.screen.blit(al, al.get_rect(midleft=(plot_rect.right + 8, gy)))

        def pt_for(idx, val, max_v):
            px = plot_rect.left + int((idx / max(1, n - 1)) * plot_rect.width)
            py = plot_rect.bottom - int((max(0.0, min(max_v, val)) / max_v) * plot_rect.height)
            return (px, py)

        wpm_pts = [pt_for(i, v, max_wpm) for i, v in enumerate(wpms)]
        acc_pts = [pt_for(i, v, 100.0) for i, v in enumerate(accs)]

        # Subtle warm-gold area fill under WPM curve
        area_surf = pygame.Surface((plot_rect.width + 2, plot_rect.height + 2), pygame.SRCALPHA)
        poly = [(p[0] - plot_rect.left, p[1] - plot_rect.top) for p in wpm_pts]
        poly.append((wpm_pts[-1][0] - plot_rect.left, plot_rect.height))
        poly.append((wpm_pts[0][0] - plot_rect.left, plot_rect.height))
        pygame.draw.polygon(area_surf, (226, 183, 20, 26), poly)
        self.screen.blit(area_surf, (plot_rect.left, plot_rect.top))

        # Lines
        pygame.draw.aalines(self.screen, theme.SUCCESS_FG, False, acc_pts)
        pygame.draw.aalines(self.screen, theme.ACCENT_GOLD, False, wpm_pts)

        # Hover detection
        hovered_idx = None
        if plot_rect.inflate(24, 24).collidepoint(mouse_pos):
            best_d = 99999
            for i, p in enumerate(wpm_pts):
                d = abs(mouse_pos[0] - p[0])
                if d < best_d:
                    best_d = d
                    hovered_idx = i

        for i, (wp, ap) in enumerate(zip(wpm_pts, acc_pts)):
            if i == hovered_idx:
                pygame.draw.line(self.screen, theme.BORDER_HOVER, (wp[0], plot_rect.top), (wp[0], plot_rect.bottom), 1)
                pygame.draw.circle(self.screen, theme.SUCCESS_FG, ap, 4)
                pygame.draw.circle(self.screen, theme.ACCENT_GOLD, wp, 5)
            else:
                pygame.draw.circle(self.screen, theme.ACCENT_GOLD, wp, 3)

        # Tooltip on hover
        if hovered_idx is not None:
            s = sessions[hovered_idx]
            ts = s.get("timestamp", "")[-14:]
            w_s = f"{s.get('wpm', 0.0):.1f} wpm"
            a_s = f"{s.get('accuracy', 100.0):.1f}%"
            tip_txt = f"{w_s}  ·  {a_s}  ·  {ts}"
            tip_surf = self.font_mgr.font_small.render(tip_txt, True, theme.TEXT_PRIMARY)
            tw, th = tip_surf.get_width() + 18, 26
            anchor_x = wpm_pts[hovered_idx][0]
            tx = max(plot_rect.left, min(plot_rect.right - tw, anchor_x - tw // 2))
            ty = max(plot_rect.top, wpm_pts[hovered_idx][1] - th - 12)
            t_rect = pygame.Rect(tx, ty, tw, th)
            pygame.draw.rect(self.screen, theme.SURFACE_OVERLAY, t_rect, border_radius=6)
            pygame.draw.rect(self.screen, theme.BORDER_ACCENT, t_rect, width=1, border_radius=6)
            self.screen.blit(tip_surf, tip_surf.get_rect(center=t_rect.center))

    def _draw_stats_heatmap_tab(self, stats, x, y, w, sh, keyboard_view):
        """Heatmap tab: read-only ANSI keyboard tinted by historical error counts."""
        card_h = max(360, sh - y - 130)
        card_rect = pygame.Rect(x, y, w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, card_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_MD)

        hdr = self.font_mgr.font_small.render("HISTORICAL KEY ERROR HEATMAP", True, theme.TEXT_MUTED)
        self.screen.blit(hdr, hdr.get_rect(center=(x + w // 2, y + 20)))

        if keyboard_view is not None:
            keyboard_view.draw(
                area_x=x + 24,
                area_y=y + 38,
                area_w=w - 48,
                area_h=card_h - 56,
                heatmap_counts=stats.get("error_counts", {}),
            )

        # Compact top-keys breakdown bar underneath
        top_y = y + card_h + 16
        top_errors = stats.get("top_errors", [])
        if top_errors:
            label = self.font_mgr.font_small.render("FOCUS KEYS:", True, theme.ERROR_FG)
            px = x + 4
            self.screen.blit(label, (px, top_y + 4))
            px += label.get_width() + 14
            for k, cnt in top_errors[:8]:
                pill_surf = self.font_mgr.font_small.render(f"{k}  {cnt}x", True, theme.TEXT_PRIMARY)
                pw = pill_surf.get_width() + 16
                p_rect = pygame.Rect(px, top_y, pw, 24)
                if p_rect.right > x + w:
                    break
                pygame.draw.rect(self.screen, theme.ERROR_BG, p_rect, border_radius=5)
                pygame.draw.rect(self.screen, theme.BORDER_ERROR, p_rect, width=1, border_radius=5)
                self.screen.blit(pill_surf, pill_surf.get_rect(center=p_rect.center))
                px += pw + 8
        else:
            no_surf = self.font_mgr.font_nav.render("No error data yet — complete a session to populate the heatmap.", True, theme.TEXT_MUTED)
            self.screen.blit(no_surf, no_surf.get_rect(center=(x + w // 2, top_y + 12)))

    def _draw_stats_history_tab(self, stats, x, y, w, sh):
        """History tab: clean table of up to 12 most recent sessions."""
        card_h = max(360, sh - y - 62)
        card_rect = pygame.Rect(x, y, w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, card_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_MD)

        col_x = {
            "ts": x + 24,
            "wpm": x + 310,
            "acc": x + 440,
            "mode": x + 575,
            "err": x + 760,
        }
        hy = y + 18
        for key, label in [("ts", "DATE / TIME"), ("wpm", "WPM"), ("acc", "ACC"), ("mode", "MODE"), ("err", "ERRORS")]:
            h_surf = self.font_mgr.font_small.render(label, True, theme.TEXT_MUTED)
            self.screen.blit(h_surf, (col_x[key], hy))

        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (x + 18, hy + 24), (x + w - 18, hy + 24), 1)

        recent_tests = stats.get("recent_tests", [])
        ry = hy + 34
        row_h = 34
        if recent_tests:
            for i, r_test in enumerate(recent_tests):
                if ry + row_h > y + card_h - 10:
                    break
                if i % 2 == 1:
                    pygame.draw.rect(
                        self.screen, theme.SURFACE_PILL,
                        pygame.Rect(x + 12, ry - 4, w - 24, row_h - 2),
                        border_radius=5
                    )
                ts = r_test.get("timestamp", "N/A")
                wpm = float(r_test.get("wpm", 0.0))
                acc = float(r_test.get("accuracy", 100.0))
                cat = r_test.get("test_category", "time")
                tgt = r_test.get("target_val", 0)
                errs = r_test.get("errors", 0)
                mode_str = f"{cat.upper()} {tgt}{'s' if cat == 'time' else 'w'}" if tgt else "LEGACY"

                self.screen.blit(self.font_mgr.font_nav.render(ts, True, theme.TEXT_SECONDARY), (col_x["ts"], ry + 2))
                self.screen.blit(self.font_mgr.font_nav_bold.render(f"{wpm:.1f}", True, theme.ACCENT_GOLD), (col_x["wpm"], ry + 2))
                self.screen.blit(self.font_mgr.font_nav.render(f"{acc:.1f}%", True, theme.SUCCESS_FG if acc >= 95 else theme.TEXT_PRIMARY), (col_x["acc"], ry + 2))
                self.screen.blit(self.font_mgr.font_nav.render(mode_str, True, theme.TEXT_MUTED), (col_x["mode"], ry + 2))
                self.screen.blit(self.font_mgr.font_nav.render(str(errs), True, theme.ERROR_FG if errs > 0 else theme.TEXT_MUTED), (col_x["err"], ry + 2))
                ry += row_h
        else:
            no_surf = self.font_mgr.font_nav.render("No session logs yet. Complete a session to record stats.", True, theme.TEXT_MUTED)
            self.screen.blit(no_surf, no_surf.get_rect(center=card_rect.center))

    # ─────────────────────────────────────────────────────────────────────────
    # LESSONS PLACEHOLDER SCREEN
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_lessons_placeholder(self, sw, sh):
        """Clean placeholder UI for the Lessons module."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2

        card_w, card_h = 560, 300
        card_rect = pygame.Rect(center_x - card_w // 2, sh // 2 - card_h // 2, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        title_surf = self.font_mgr.font_heading.render("LESSONS MODE", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_rect.top + 48)))

        pygame.draw.line(
            self.screen, theme.BORDER_SUBTLE,
            (center_x - 200, card_rect.top + 74),
            (center_x + 200, card_rect.top + 74), 1
        )

        lines = [
            ("Progressive keybr-style lessons are in development.", theme.TEXT_PRIMARY),
            ("", theme.TEXT_MUTED),
            ("PLANNED FEATURES", theme.ACCENT_GOLD),
            ("  -  Guided finger-position drills", theme.TEXT_SECONDARY),
            ("  -  Home row, top row & bottom row unlocks", theme.TEXT_SECONDARY),
            ("  -  Accuracy-gated progression system", theme.TEXT_SECONDARY),
            ("  -  Per-key adaptive difficulty", theme.TEXT_SECONDARY),
        ]
        y = card_rect.top + 96
        for line, col in lines:
            l_surf = self.font_mgr.font_nav.render(line, True, col)
            self.screen.blit(l_surf, l_surf.get_rect(centerx=center_x, y=y))
            y += 24

    # ─────────────────────────────────────────────────────────────────────────
    # TYPING TEST / PRACTICE MODE SHARED SCREEN
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_module_screen(self, engine, nav_options, app_screen, sw, sh, now,
                            keyboard_view=None, mouse_pos=(0, 0), settings=None,
                            key_burner_ranked=None):
        """Render the shared Zen typing viewport for test and practice modes."""
        cfg = settings or {}
        pulse_target = bool(cfg.get("pulse_target", False))
        error_shake = bool(cfg.get("error_shake", True))
        caret_style = cfg.get("caret_style", "line")

        # Horizontal micro-shake offset on mistype
        shake_x = 0
        if error_shake and self.shake_start_time > 0.0:
            se = now - self.shake_start_time
            if se < self.shake_duration:
                decay = 1.0 - (se / self.shake_duration)
                shake_x = int(round(math.sin(se * 95.0) * 4.0 * decay))

        test_w = min(self.max_test_width, sw - 96)
        test_area_left = (sw - test_w) // 2 + shake_x

        kb_box = None
        if app_screen == AppScreenState.PRACTICE_MODE:
            metrics_top = 86
            min_test_top = metrics_top + 78  # generous gap below top stats row
            bottom_limit = sh - 44
            group_gap = 12
            kb_area_w = min(1040, sw - 64)
            kb_area_x = (sw - kb_area_w) // 2
            max_kb_h = max(180, bottom_limit - (min_test_top + self.viewport_height + group_gap))
            if keyboard_view is not None:
                _, _, _, _, deck_rect, _, _, _ = keyboard_view.compute_deck_rect(
                    area_x=kb_area_x,
                    area_y=0,
                    area_w=kb_area_w,
                    area_h=max_kb_h,
                    align="top",
                )
                legend_h = 28 if (keyboard_view.show_finger_zones or keyboard_view.show_live_heatmap) else 0
                combined_h = self.viewport_height + group_gap + deck_rect.height + legend_h
                avail_h = max(0, bottom_limit - min_test_top)
                test_area_top = max(min_test_top, min_test_top + (avail_h - combined_h) // 2)
                kb_area_y = test_area_top + self.viewport_height + group_gap
                kb_box = (kb_area_x, kb_area_y, kb_area_w, deck_rect.height + legend_h)
            else:
                test_area_top = min_test_top
        else:
            metrics_top = None
            test_area_top = (sh - self.viewport_height) // 2 - 16

        # Calculate word layout (line wrapping)
        line_layouts, target_caret_pos = self._calculate_layout(engine, test_area_left, test_w)

        # Handle viewport scrolling
        caret_line_idx = target_caret_pos['line_idx']
        target_scroll = max(0, caret_line_idx - 1) * self.line_height
        if target_scroll != self.scroll_target_y:
            self.scroll_start_y = self.scroll_curr_y
            self.scroll_target_y = target_scroll
            self.scroll_start_time = now

        if self.scroll_curr_y != self.scroll_target_y:
            scroll_u = (now - self.scroll_start_time) / self.scroll_duration
            if scroll_u >= 1.0:
                self.scroll_curr_y = float(self.scroll_target_y)
            else:
                factor = ease_out_cubic(scroll_u)
                self.scroll_curr_y = self.scroll_start_y + (self.scroll_target_y - self.scroll_start_y) * factor

        # Smooth caret motion over 90ms
        tx = float(target_caret_pos['x'])
        ty = float(target_caret_pos['y'])
        if tx != self.caret_target_x or ty != self.caret_target_y:
            self.caret_start_x = self.caret_curr_x
            self.caret_start_y = self.caret_curr_y
            self.caret_target_x = tx
            self.caret_target_y = ty
            self.caret_move_start_time = now

        caret_u = (now - self.caret_move_start_time) / self.caret_duration
        if caret_u >= 1.0:
            self.caret_curr_x = self.caret_target_x
            self.caret_curr_y = self.caret_target_y
        else:
            factor = ease_out_cubic(caret_u)
            self.caret_curr_x = self.caret_start_x + (self.caret_target_x - self.caret_start_x) * factor
            self.caret_curr_y = self.caret_start_y + (self.caret_target_y - self.caret_start_y) * factor

        # Subtle clickable top nav bar (fades smoothly while actively typing)
        self._draw_nav_strip(nav_options, app_screen, sw, top=32, mouse_pos=mouse_pos, alpha=int(self.zen_alpha))

        # Render 3-Line Test Viewport (padded clip so block caret borders never clip at edges)
        viewport_rect = pygame.Rect(test_area_left - 10, test_area_top - 10, test_w + 20, self.viewport_height + 20)
        self.screen.set_clip(viewport_rect)

        # Compute shared miss-pulse phase so word display & keyboard border stay in lockstep
        misses = getattr(engine, "consecutive_misses", 0) if engine is not None else 0
        miss_pulse = None
        if pulse_target and misses > 0 and engine is not None and engine.state != GameState.FINISHED:
            freq = 0.75 + min(misses - 1, 6) * 0.35  # 0.75 Hz gentle -> up to 2.85 Hz on 7+ misses
            miss_pulse = 0.5 + 0.5 * math.sin(now * math.tau * freq)

        for line_idx, line in enumerate(line_layouts):
            line_y = test_area_top + line_idx * self.line_height - self.scroll_curr_y
            if line_y + self.line_height < test_area_top - 50 or line_y > test_area_top + self.viewport_height + 50:
                continue
            for item in line['items']:
                word_x = item['x']
                word_obj = item['word']
                is_curr_word = (
                    engine is not None
                    and engine.current_word_idx < len(engine.words)
                    and word_obj is engine.words[engine.current_word_idx]
                )
                for c_idx, ch_data in enumerate(word_obj.chars):
                    display_ch = ch_data.char_val
                    if (
                        engine is not None
                        and engine.input_mode == InputMode.MODE_B
                        and ch_data.state == CharState.INCORRECT
                        and ch_data.typed_char
                    ):
                        display_ch = ch_data.typed_char
                    glyph_surf = self.get_cached_glyph(display_ch, ch_data.state)
                    gw = glyph_surf.get_width()
                    self.screen.blit(glyph_surf, (word_x, line_y))

                    # Heads-up cue for heated/problem keys in upcoming Practice Mode text (only when Heat is ON)
                    if (
                        app_screen == AppScreenState.PRACTICE_MODE
                        and keyboard_view is not None
                        and keyboard_view.show_live_heatmap
                        and ch_data.state == CharState.PENDING
                    ):
                        ch_heat = keyboard_view.get_key_heat(ch_data.char_val)
                        if ch_heat > 0.05:
                            is_hot_ch = ch_heat >= 0.65
                            bar_col = theme.ERROR_FG if is_hot_ch else theme.ACCENT_GOLD
                            bar_h = 2 + (1 if ch_heat >= 0.45 else 0) + (1 if is_hot_ch else 0)
                            bar_w = max(6, int(round((gw - 3) * (0.45 + 0.55 * min(1.0, ch_heat)))))
                            bar_x = word_x + (gw - bar_w) // 2
                            bar_y = line_y + self.font_mgr.cap_height + 11
                            pygame.draw.rect(
                                self.screen, bar_col,
                                pygame.Rect(bar_x, bar_y, bar_w, bar_h),
                                border_radius=1,
                            )

                    # Strictly red breathing pulse drawn ON TOP of glyph
                    if miss_pulse is not None and is_curr_word and c_idx == engine.current_char_idx:
                        expand = int(round(miss_pulse * 4))
                        base_rect = pygame.Rect(word_x - 2, line_y + 4, gw + 2, self.font_mgr.cap_height + 8)
                        p_rect = base_rect.inflate(expand * 2, expand * 2)
                        alpha_p = int(12 + miss_pulse * 65)
                        p_surf = pygame.Surface((p_rect.width, p_rect.height), pygame.SRCALPHA)
                        pygame.draw.rect(p_surf, (theme.ERROR_FG[0], theme.ERROR_FG[1], theme.ERROR_FG[2], alpha_p), p_surf.get_rect(), border_radius=7)
                        self.screen.blit(p_surf, p_rect.topleft)
                        border_w = 1 + int(round(miss_pulse * 2)) + (1 if misses >= 3 else 0)
                        pygame.draw.rect(self.screen, theme.ERROR_FG, p_rect, width=border_w, border_radius=7)

                    word_x += gw

        # Caret
        self._draw_caret(now, engine, test_area_top, caret_style=caret_style)

        # Reset clip
        self.screen.set_clip(None)

        # Live Metrics: above the word stream in Practice Mode, below in Evaluations
        if app_screen == AppScreenState.PRACTICE_MODE:
            is_ranked_kb = bool(key_burner_ranked and key_burner_ranked.active)
            prev_heat = keyboard_view.show_live_heatmap if keyboard_view is not None else False
            prev_bars = keyboard_view.show_heat_bars if keyboard_view is not None else False
            if is_ranked_kb and keyboard_view is not None:
                keyboard_view.show_live_heatmap = True
                keyboard_view.show_heat_bars = True
            self._draw_timer_and_labels(
                engine, test_area_left, metrics_top,
                max_w=test_w, keyboard_view=keyboard_view, now=now,
                key_burner_ranked=key_burner_ranked,
            )
            if keyboard_view is not None and kb_box is not None:
                kb_area_x, kb_area_y, kb_area_w, kb_area_h = kb_box
                keyboard_view.draw(
                    area_x=kb_area_x,
                    area_y=kb_area_y,
                    area_w=kb_area_w,
                    area_h=kb_area_h,
                    miss_pulse=miss_pulse,
                    align="top",
                )
            if is_ranked_kb and keyboard_view is not None:
                keyboard_view.show_live_heatmap = prev_heat
                keyboard_view.show_heat_bars = prev_bars
        else:
            self._draw_timer_and_labels(engine, test_area_left, test_area_top + self.viewport_height + 24)

    def _draw_nav_strip(self, nav_options, app_screen, screen_w, top, mouse_pos=(0, 0), alpha=255):
        """Draw sleek clickable top pill bar with Zen auto-fade."""
        if not nav_options:
            return

        groups = []
        cat = nav_options.get('category', TestCategory.TIME)
        mode = nav_options.get('mode', InputMode.MODE_B)
        punct = nav_options.get('punct', False)
        nums = nav_options.get('nums', False)

        # Group 0: Mode / Category
        is_kb_ranked = bool(nav_options.get('is_key_burner_ranked', False))
        if app_screen == AppScreenState.PRACTICE_MODE:
            if is_kb_ranked:
                stg = nav_options.get('ranked_stage', 1)
                groups.append([
                    ("key burner · ranked", True, None, None),
                    (f"stage {stg}", True, None, None),
                ])
            elif cat == TestCategory.ENDLESS:
                groups.append([
                    ("key burner · endless", True, None, None),
                    ("finish", False, "finish_endless", None),
                ])
            else:
                tag = "weak keys" if nav_options.get('is_weak_drill', False) else "practice"
                groups.append([(tag, True, None, None)])
                wc_curr = nav_options.get('word_count', 25)
                groups.append([(str(wc), wc == wc_curr, "word_count", wc) for wc in [10, 25, 50, 100]])
        else:
            groups.append([
                ("time",  cat == TestCategory.TIME,  "category", TestCategory.TIME),
                ("words", cat == TestCategory.WORDS, "category", TestCategory.WORDS),
            ])
            if cat == TestCategory.TIME:
                dur_curr = nav_options.get('duration', 15)
                groups.append([(f"{d}s", d == dur_curr, "duration", d) for d in [15, 30, 60]])
            else:
                wc_curr = nav_options.get('word_count', 25)
                groups.append([(str(wc), wc == wc_curr, "word_count", wc) for wc in [10, 25, 50, 100]])

        # Input mode group (Stop on Error first)
        groups.append([
            ("stop", mode == InputMode.MODE_A, "mode", InputMode.MODE_A),
            ("std",  mode == InputMode.MODE_B, "mode", InputMode.MODE_B),
            ("bksp", mode == InputMode.MODE_C, "mode", InputMode.MODE_C),
        ])

        # Modifiers group
        mods = [
            ("@ punct", punct, "punct", None),
            ("# nums",  nums,  "nums",  None),
        ]
        if app_screen == AppScreenState.PRACTICE_MODE:
            mods.append(("zones", bool(nav_options.get('finger_zones', False)), "zones", None))
            if not is_kb_ranked:
                mods.append(("heat", bool(nav_options.get('live_heatmap', False)), "heat", None))
        groups.append(mods)

        # Measure pill bar layout
        pill_h = 26
        pill_pad_x = 10
        pill_gap = 4
        group_gap = 18
        bar_pad_x = 12
        bar_h = 38

        measured_groups = []
        content_w = 0
        for g_idx, grp in enumerate(groups):
            g_items = []
            for label, is_active, action, val in grp:
                font = self.font_mgr.font_nav_bold if is_active else self.font_mgr.font_nav
                tw = font.size(label)[0]
                pw = tw + pill_pad_x * 2
                g_items.append((label, is_active, action, val, pw))
                content_w += pw + pill_gap
            if g_items:
                content_w -= pill_gap
            if g_idx < len(groups) - 1:
                content_w += group_gap
            measured_groups.append(g_items)

        bar_w = content_w + bar_pad_x * 2
        bar_x = (screen_w - bar_w) // 2
        bar_y = top

        # Render onto an SRCALPHA surface so Zen fade applies cleanly as one layer
        bar_surf = pygame.Surface((bar_w, bar_h), pygame.SRCALPHA)
        pygame.draw.rect(bar_surf, theme.SURFACE_PILL, pygame.Rect(0, 0, bar_w, bar_h), border_radius=10)
        pygame.draw.rect(bar_surf, theme.BORDER_SUBTLE, pygame.Rect(0, 0, bar_w, bar_h), width=1, border_radius=10)

        local_x = bar_pad_x
        pill_y = (bar_h - pill_h) // 2

        for g_idx, g_items in enumerate(measured_groups):
            for label, is_active, action, val, pw in g_items:
                local_rect = pygame.Rect(local_x, pill_y, pw, pill_h)
                screen_rect = pygame.Rect(bar_x + local_x, bar_y + pill_y, pw, pill_h)

                if action is not None:
                    self.nav_hitboxes.append((screen_rect, action, val))

                is_hovered = (action is not None) and screen_rect.collidepoint(mouse_pos)

                if is_active:
                    pygame.draw.rect(bar_surf, theme.SURFACE_PILL_ACTIVE, local_rect, border_radius=6)
                    txt_col = theme.ACCENT_GOLD
                    font = self.font_mgr.font_nav_bold
                elif is_hovered:
                    pygame.draw.rect(bar_surf, theme.SURFACE_PILL_HOVER, local_rect, border_radius=6)
                    txt_col = theme.TEXT_PRIMARY
                    font = self.font_mgr.font_nav
                else:
                    txt_col = theme.TEXT_MUTED
                    font = self.font_mgr.font_nav

                t_surf = font.render(label, True, txt_col)
                bar_surf.blit(t_surf, t_surf.get_rect(center=local_rect.center))
                local_x += pw + pill_gap

            local_x -= pill_gap
            if g_idx < len(measured_groups) - 1:
                div_x = local_x + group_gap // 2
                pygame.draw.line(bar_surf, theme.BORDER_SUBTLE, (div_x, 9), (div_x, bar_h - 9), 1)
                local_x += group_gap

        bar_surf.set_alpha(alpha)
        self.screen.blit(bar_surf, (bar_x, bar_y))

    # ─────────────────────────────────────────────────────────────────────────
    # SETTINGS SCREEN (from Home or Pause Menu)
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_settings_view(self, sw, sh, settings, selected_idx, mouse_pos=(0, 0), from_pause=False):
        """Render the Settings screen for display and typing preferences."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2
        cfg = settings or {}

        back_txt_str = "← Back" if from_pause else "← Menu"
        back_label = self.font_mgr.font_nav.render(back_txt_str, True, theme.TEXT_SECONDARY)
        back_rect = pygame.Rect(32, 28, back_label.get_width() + 26, 34)
        self.settings_back_rect = back_rect
        is_back_hover = back_rect.collidepoint(mouse_pos)
        pygame.draw.rect(
            self.screen,
            theme.SURFACE_CARD_HOVER if is_back_hover else theme.SURFACE_CARD,
            back_rect, border_radius=8
        )
        pygame.draw.rect(
            self.screen,
            theme.BORDER_ACCENT if is_back_hover else theme.BORDER_SUBTLE,
            back_rect, width=1, border_radius=8
        )
        back_txt = self.font_mgr.font_nav.render(
            back_txt_str, True, theme.ACCENT_GOLD_SOFT if is_back_hover else theme.TEXT_SECONDARY
        )
        self.screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

        title_surf = self.font_mgr.font_timer.render("SETTINGS", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, 65)))

        card_w = min(680, sw - 64)
        card_x = center_x - card_w // 2
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (card_x, 100), (card_x + card_w, 100), 1)

        m_map = {
            InputMode.MODE_A: "stop on error",
            InputMode.MODE_B: "standard",
            InputMode.MODE_C: "req backspace",
        }
        theme_val = theme.THEME_LABELS.get(cfg.get("theme", "monkey_dark"), "dark")
        theme_opts = [theme.THEME_LABELS[k] for k in theme.THEME_ORDER]
        zen_val = "on" if cfg.get("zen_typing", False) else "off"
        zones_val = "on" if cfg.get("finger_zones", False) else "off"
        mode_val = m_map.get(cfg.get("default_input_mode", InputMode.MODE_A), "stop on error")
        punct_val = "on" if cfg.get("use_punctuation", False) else "off"
        num_val = "on" if cfg.get("use_numbers", False) else "off"

        items = [
            ("Theme",           "Curated color palette across all screens",  theme_val,  theme_opts),
            ("Visual Feedback", "Heat borders, fades, miss pulse, shake, caret", "open  →",  []),
            ("Zen Typing",      "Fade top bar & footer while typing",        zen_val,    ["off", "on"]),
            ("Finger Zones",    "Color-coded touch-typing key guides",       zones_val,  ["off", "on"]),
            ("Input Mode",      "Default error-handling behavior",           mode_val,   ["stop on error", "standard", "req backspace"]),
            ("Punctuation",     "Include capitals & punctuation marks",      punct_val,  ["off", "on"]),
            ("Numbers",         "Mix random numbers into word lists",        num_val,    ["off", "on"]),
            ("Return" if from_pause else "Back to Menu", "Save & go back",   "",         []),
        ]

        item_h = 52
        row_gap = 6
        card_h = len(items) * (item_h + row_gap) - row_gap + 24
        card_y = max(110, (sh - card_h) // 2)
        panel_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, panel_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, panel_rect, width=1, border_radius=theme.RADIUS_LG)

        row_y = card_y + 13

        for i, (label, subtitle, curr_val, opts) in enumerate(items):
            row_rect = pygame.Rect(card_x + 16, row_y, card_w - 32, item_h)
            self.settings_item_rects.append((row_rect, i))
            is_sel = (i == selected_idx)

            if is_sel:
                pygame.draw.rect(self.screen, theme.SURFACE_CARD_HOVER, row_rect, border_radius=8)
                pygame.draw.rect(self.screen, theme.ACCENT_GOLD, (row_rect.x + 1, row_rect.y + 10, 3, item_h - 20), border_radius=2)

            lbl_col = theme.ACCENT_GOLD_SOFT if is_sel else theme.TEXT_PRIMARY
            lbl_surf = (self.font_mgr.font_label_bold if is_sel else self.font_mgr.font_label).render(label, True, lbl_col)
            self.screen.blit(lbl_surf, (row_rect.x + 18, row_rect.y + 10))

            sub_surf = self.font_mgr.font_small.render(subtitle, True, theme.TEXT_MUTED)
            self.screen.blit(sub_surf, (row_rect.x + 18, row_rect.y + 33))

            if opts:
                opt_x = row_rect.right - 14
                for opt in reversed(opts):
                    is_active = (opt == curr_val)
                    opt_col = theme.ACCENT_GOLD if is_active else (theme.TEXT_SECONDARY if is_sel else theme.TEXT_MUTED)
                    opt_surf = (self.font_mgr.font_nav_bold if is_active else self.font_mgr.font_nav).render(opt, True, opt_col)
                    opt_w = opt_surf.get_width()
                    opt_x -= opt_w
                    pill_h = 26
                    pill_y = row_rect.centery - pill_h // 2
                    if is_active:
                        b_rect = pygame.Rect(opt_x - 7, pill_y, opt_w + 14, pill_h)
                        pygame.draw.rect(
                            self.screen,
                            theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP,
                            b_rect, border_radius=6
                        )
                    self.screen.blit(opt_surf, opt_surf.get_rect(midleft=(opt_x, row_rect.centery)))
                    opt_x -= 14
            else:
                tag_txt = curr_val if curr_val else "enter"
                act_surf = self.font_mgr.font_small.render(
                    tag_txt, True, theme.ACCENT_GOLD if is_sel else theme.TEXT_MUTED
                )
                self.screen.blit(act_surf, act_surf.get_rect(midright=(row_rect.right - 16, row_rect.centery)))

            row_y += item_h + row_gap

        footer_hint = "↑/↓ navigate  ·  ←/→ or space change  ·  enter open / save & back  ·  esc back"
        hint_surf = self.font_mgr.font_small.render(footer_hint, True, theme.TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, sh - 34)))

    def _draw_feedback_settings_view(self, sw, sh, settings, selected_idx, mouse_pos=(0, 0)):
        """Render the Visual Feedback submenu with independent non-color-only toggles."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2
        cfg = settings or {}

        back_label = self.font_mgr.font_nav.render("← Settings", True, theme.TEXT_SECONDARY)
        back_rect = pygame.Rect(32, 28, back_label.get_width() + 26, 34)
        self.feedback_back_rect = back_rect
        is_back_hover = back_rect.collidepoint(mouse_pos)
        pygame.draw.rect(
            self.screen,
            theme.SURFACE_CARD_HOVER if is_back_hover else theme.SURFACE_CARD,
            back_rect, border_radius=8
        )
        pygame.draw.rect(
            self.screen,
            theme.BORDER_ACCENT if is_back_hover else theme.BORDER_SUBTLE,
            back_rect, width=1, border_radius=8
        )
        back_txt = self.font_mgr.font_nav.render(
            "← Settings", True, theme.ACCENT_GOLD_SOFT if is_back_hover else theme.TEXT_SECONDARY
        )
        self.screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

        title_surf = self.font_mgr.font_timer.render("VISUAL FEEDBACK", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, 54)))

        card_w = min(740, sw - 64)
        card_x = center_x - card_w // 2
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (card_x, 86), (card_x + card_w, 86), 1)

        items = [
            ("Live Heat Borders", "Growing bright border on hot keys",       "on" if cfg.get("live_heatmap", False) else "off", ["off", "on"]),
            ("Heat Bars",         "Top meter bar inside hot keycaps",        "on" if cfg.get("heat_bars", False) else "off", ["off", "on"]),
            ("Correct Fade",      "Release fade after green key release",    f"{int(cfg.get('flash_release_ms', 280))}ms", ["80ms", "180ms", "280ms", "420ms", "600ms"]),
            ("Wrong/Other Fade",  "Release fade for red / blue key flash",   f"{int(cfg.get('other_flash_release_ms', 0))}ms", ["0ms", "60ms", "120ms", "200ms", "320ms"]),
            ("Pulse on Miss",     "Red pulse speeds up on repeated misses",  "on" if cfg.get("pulse_target", False) else "off", ["off", "on"]),
            ("Wrong-Key Shake",   "Subtle horizontal nudge on mistype",      "on" if cfg.get("error_shake", True) else "off", ["off", "on"]),
            ("Caret Style",       "Shape of the active typing caret",        cfg.get("caret_style", "line"), ["line", "block", "underline"]),
            ("Back to Settings",  "Save & return",                           "", []),
        ]

        item_h = 52
        row_gap = 6
        card_h = len(items) * (item_h + row_gap) - row_gap + 24
        card_y = max(108, (sh - card_h) // 2)
        panel_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, panel_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, panel_rect, width=1, border_radius=theme.RADIUS_LG)

        row_y = card_y + 10
        for i, (label, subtitle, curr_val, opts) in enumerate(items):
            row_rect = pygame.Rect(card_x + 14, row_y, card_w - 28, item_h)
            self.feedback_item_rects.append((row_rect, i))
            is_sel = (i == selected_idx)

            if is_sel:
                pygame.draw.rect(self.screen, theme.SURFACE_CARD_HOVER, row_rect, border_radius=7)
                pygame.draw.rect(self.screen, theme.ACCENT_GOLD, (row_rect.x + 1, row_rect.y + 8, 3, item_h - 16), border_radius=2)

            lbl_col = theme.ACCENT_GOLD_SOFT if is_sel else theme.TEXT_PRIMARY
            lbl_surf = (self.font_mgr.font_nav_bold if is_sel else self.font_mgr.font_nav).render(label, True, lbl_col)
            self.screen.blit(lbl_surf, (row_rect.x + 16, row_rect.y + 6))

            sub_surf = self.font_mgr.font_small.render(subtitle, True, theme.TEXT_MUTED)
            self.screen.blit(sub_surf, (row_rect.x + 16, row_rect.y + 24))

            if opts:
                opt_x = row_rect.right - 12
                for opt in reversed(opts):
                    is_active = (opt == curr_val)
                    opt_col = theme.ACCENT_GOLD if is_active else (theme.TEXT_SECONDARY if is_sel else theme.TEXT_MUTED)
                    opt_surf = (self.font_mgr.font_small if not is_active else self.font_mgr.font_nav_bold).render(opt, True, opt_col)
                    opt_w = opt_surf.get_width()
                    opt_x -= opt_w
                    pill_h = 22
                    pill_y = row_rect.centery - pill_h // 2
                    if is_active:
                        b_rect = pygame.Rect(opt_x - 6, pill_y, opt_w + 12, pill_h)
                        pygame.draw.rect(
                            self.screen,
                            theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP,
                            b_rect, border_radius=5
                        )
                    self.screen.blit(opt_surf, opt_surf.get_rect(midleft=(opt_x, row_rect.centery)))
                    opt_x -= 14
            else:
                act_surf = self.font_mgr.font_small.render("enter", True, theme.ACCENT_GOLD if is_sel else theme.TEXT_MUTED)
                self.screen.blit(act_surf, act_surf.get_rect(midright=(row_rect.right - 14, row_rect.centery)))

            row_y += item_h + row_gap

        footer_hint = "↑/↓ navigate  ·  ←/→ or space change  ·  enter save & back  ·  esc back"
        hint_surf = self.font_mgr.font_small.render(footer_hint, True, theme.TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, sh - 26)))

    # ─────────────────────────────────────────────────────────────────────────
    # CONTEXTUAL PAUSE MENU
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_contextual_pause_menu(self, engine, nav_options, app_screen, selected_idx, sw, sh):
        """Render a contextual pause menu overlay appropriate to the current module."""
        backdrop = pygame.Surface((sw, sh), pygame.SRCALPHA)
        backdrop.fill(theme.BACKDROP_PAUSE)
        self.screen.blit(backdrop, (0, 0))

        center_x = sw // 2

        if app_screen == AppScreenState.TYPING_TEST:
            self._draw_test_pause_menu(engine, nav_options, selected_idx, center_x, sw, sh)
        elif app_screen == AppScreenState.PRACTICE_MODE:
            self._draw_practice_pause_menu(engine, nav_options, selected_idx, center_x, sw, sh)
        elif app_screen == AppScreenState.LESSONS_MODE:
            self._draw_lessons_pause_menu(selected_idx, center_x, sw, sh)

    def _draw_test_pause_menu(self, engine, nav_options, selected_idx, center_x, sw, sh):
        """Evaluations contextual pause menu (session options + actions)."""
        card_w, card_h = 560, 360
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_OVERLAY, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        title_surf = self.font_mgr.font_label_bold.render("EVALUATIONS  —  PAUSED", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 28)))
        pygame.draw.line(
            self.screen, theme.BORDER_SUBTLE,
            (card_x + 24, card_y + 48),
            (card_x + card_w - 24, card_y + 48), 1
        )

        cat_val = nav_options.get('category', TestCategory.TIME) if nav_options else TestCategory.TIME

        if cat_val == TestCategory.TIME:
            target_val = f"{nav_options.get('duration', 15)}s"
            target_opts = ["15s", "30s", "60s"]
        else:
            target_val = str(nav_options.get('word_count', 25))
            target_opts = ["10", "25", "50", "100"]

        items = [
            ("Mode Category", cat_val, ["time", "words"]),
            ("Target",        target_val, target_opts),
            ("Resume",        "", []),
            ("Restart",       "", []),
            ("Settings",      "", []),
            ("Main Menu",     "", []),
        ]

        self._draw_pause_rows(items, selected_idx, card_x, card_y + 60, card_w, item_h=43)

        hint_surf = self.font_mgr.font_small.render(
            "↑/↓ navigate  ·  ←/→ or click to change  ·  esc resume", True, theme.TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, card_y + card_h - 18)))

    def _draw_practice_pause_menu(self, engine, nav_options, selected_idx, center_x, sw, sh):
        """Practice module contextual pause menu."""
        is_ranked = bool(nav_options and nav_options.get('is_key_burner_ranked', False))
        is_endless = (engine is not None and engine.test_category == TestCategory.ENDLESS)
        card_w, card_h = 520, (318 if is_ranked else 360)
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_OVERLAY, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        if is_ranked:
            title_txt = "KEY BURNER (RANKED)  —  PAUSED"
        elif is_endless:
            title_txt = "KEY BURNER (ENDLESS)  —  PAUSED"
        else:
            title_txt = "PRACTICE  —  PAUSED"
        title_surf = self.font_mgr.font_label_bold.render(title_txt, True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 28)))
        pygame.draw.line(
            self.screen, theme.BORDER_SUBTLE,
            (card_x + 24, card_y + 48),
            (card_x + card_w - 24, card_y + 48), 1
        )

        if is_ranked:
            items = [
                ("Resume",       "", []),
                ("Restart",      "", []),
                ("Settings",     "", []),
                ("Practice Hub", "", []),
                ("Main Menu",    "", []),
            ]
        else:
            if is_endless:
                first_row = ("Finish & Summary", "", [])
            else:
                wc_val = str(nav_options.get('word_count', 25)) if nav_options else "25"
                first_row = ("Word Count", wc_val, ["10", "25", "50", "100"])

            items = [
                first_row,
                ("Resume",       "", []),
                ("Restart",      "", []),
                ("Settings",     "", []),
                ("Practice Hub", "", []),
                ("Main Menu",    "", []),
            ]

        self._draw_pause_rows(items, selected_idx, card_x, card_y + 60, card_w, item_h=43)

        hint_surf = self.font_mgr.font_small.render(
            "↑/↓ navigate  ·  ←/→ or click to change  ·  esc resume", True, theme.TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, card_y + card_h - 18)))

    def _draw_lessons_pause_menu(self, selected_idx, center_x, sw, sh):
        """Lessons module minimal pause menu."""
        card_w, card_h = 420, 240
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_OVERLAY, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        title_surf = self.font_mgr.font_label_bold.render("LESSONS  —  PAUSED", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 28)))
        pygame.draw.line(
            self.screen, theme.BORDER_SUBTLE,
            (card_x + 24, card_y + 48),
            (card_x + card_w - 24, card_y + 48), 1
        )

        items = [
            ("Resume", "", []),
            ("Settings", "", []),
            ("Main Menu", "", []),
        ]
        self._draw_pause_rows(items, selected_idx, card_x, card_y + 62, card_w, item_h=46)

        hint_surf = self.font_mgr.font_small.render("↑/↓ navigate  ·  enter select  ·  esc resume", True, theme.TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, card_y + card_h - 18)))

    def _draw_pause_rows(self, items, selected_idx, card_x, start_y, card_w, item_h=42):
        """Shared row renderer for contextual pause menus with unified hitbox registration."""
        for i, (label, curr_val, opts) in enumerate(items):
            row_y = start_y + i * item_h
            row_rect = pygame.Rect(card_x + 20, row_y, card_w - 40, item_h - 4)
            self.pause_item_rects.append((row_rect, i))
            is_sel = (i == selected_idx)

            if is_sel:
                pygame.draw.rect(self.screen, theme.SURFACE_CARD_HOVER, row_rect, border_radius=7)
                pygame.draw.rect(self.screen, theme.ACCENT_GOLD, (card_x + 20, row_y + 6, 3, item_h - 16), border_radius=2)

            lbl_col = theme.TEXT_PRIMARY if is_sel else theme.TEXT_SECONDARY
            lbl_surf = (self.font_mgr.font_label_bold if is_sel else self.font_mgr.font_label).render(label, True, lbl_col)
            self.screen.blit(lbl_surf, (card_x + 36, row_y + (item_h - 4 - lbl_surf.get_height()) // 2))

            if opts:
                opt_x = card_x + card_w - 30
                for opt in reversed(opts):
                    is_active = (opt == curr_val)
                    opt_col = theme.ACCENT_GOLD if is_active else (theme.TEXT_SECONDARY if is_sel else theme.TEXT_MUTED)
                    opt_surf = (self.font_mgr.font_nav_bold if is_active else self.font_mgr.font_nav).render(opt, True, opt_col)
                    opt_w = opt_surf.get_width()
                    opt_x -= opt_w
                    pill_h = item_h - 18
                    pill_y = row_y + (item_h - 4 - pill_h) // 2
                    if is_active:
                        b_rect = pygame.Rect(opt_x - 7, pill_y, opt_w + 14, pill_h)
                        pygame.draw.rect(
                            self.screen,
                            theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP,
                            b_rect, border_radius=5
                        )
                    self.screen.blit(opt_surf, opt_surf.get_rect(midleft=(opt_x, row_rect.centery)))
                    opt_x -= 16
            else:
                act_surf = self.font_mgr.font_small.render(
                    "enter", True, theme.ACCENT_GOLD if is_sel else theme.TEXT_MUTED
                )
                self.screen.blit(act_surf, act_surf.get_rect(midright=(card_x + card_w - 32, row_rect.centery)))

    # ─────────────────────────────────────────────────────────────────────────
    # FOOTER
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_footer_for_screen(self, app_screen, sw, sh, pause_open=False, game_state=GameState.IDLE, alpha=255):
        """Draw contextual footer hint with Zen fade support."""
        bottom_y = sh - 34

        if app_screen == AppScreenState.TYPING_TEST:
            if game_state == GameState.FINISHED:
                text = "enter / tab  restart   ·   esc  menu"
            else:
                text = "tab  restart   ·   esc  pause / settings"
        elif app_screen == AppScreenState.PRACTICE_MODE:
            if game_state == GameState.FINISHED:
                text = "enter / tab  restart   ·   esc  menu"
            else:
                text = "tab  restart   ·   esc  pause / settings"
        elif app_screen == AppScreenState.LESSONS_MODE:
            text = "esc  pause / main menu"
        else:
            text = ""

        if text:
            surf = self.font_mgr.font_small.render(text, True, theme.TEXT_MUTED)
            surf.set_alpha(alpha)
            self.screen.blit(surf, surf.get_rect(center=(sw // 2, bottom_y)))

    # ─────────────────────────────────────────────────────────────────────────
    # TEST VIEWPORT HELPERS
    # ─────────────────────────────────────────────────────────────────────────

    def _calculate_layout(self, engine, left_margin, max_width=None):
        """Compute line wrapping layout for all words and find exact caret target position."""
        wrap_w = max_width if max_width is not None else self.max_test_width
        line_layouts = []
        current_line_items = []
        current_x = left_margin
        current_line_idx = 0

        space_adv = self.font_mgr.get_glyph_advance(" ", self.font_size) + self.word_pad
        target_caret_pos = {'x': left_margin, 'y': 0, 'line_idx': 0}

        for w_idx, word in enumerate(engine.words):
            word_w = 0
            for ch_data in word.chars:
                word_w += self.font_mgr.get_glyph_advance(ch_data.char_val, self.font_size)

            if current_x + word_w > left_margin + wrap_w and current_line_items:
                line_layouts.append({'items': current_line_items})
                current_line_items = []
                current_x = left_margin
                current_line_idx += 1

            word_x = current_x
            current_line_items.append({'word': word, 'x': word_x, 'w': word_w})

            if w_idx == engine.current_word_idx:
                caret_x = word_x
                for c_idx in range(engine.current_char_idx):
                    if c_idx < len(word.chars):
                        caret_x += self.font_mgr.get_glyph_advance(word.chars[c_idx].char_val, self.font_size)
                    else:
                        caret_x += space_adv
                target_caret_pos = {'x': caret_x, 'y': current_line_idx * self.line_height, 'line_idx': current_line_idx}

            current_x += word_w + space_adv

        if current_line_items:
            line_layouts.append({'items': current_line_items})

        return line_layouts, target_caret_pos

    def _draw_caret(self, now, engine, test_area_top, caret_style="line"):
        """Draw caret in line, block, or underline style with 1Hz idle blink."""
        caret_y = test_area_top + (self.caret_curr_y - self.scroll_curr_y)
        caret_h = self.font_mgr.cap_height
        caret_x = round(self.caret_curr_x)

        visible = True
        if engine.state in (GameState.IDLE, GameState.RUNNING):
            time_since_keypress = now - engine.last_keypress_time
            if time_since_keypress > 0.5:
                cycle = int((time_since_keypress - 0.5) / 0.5)
                visible = (cycle % 2 == 1)

        if visible and engine.state != GameState.FINISHED:
            char_w = self.font_mgr.get_glyph_advance("M", self.font_size) - 2
            if caret_style == "block":
                rect = pygame.Rect(caret_x - 1, round(caret_y + 6), char_w, caret_h + 4)
                pygame.draw.rect(self.screen, theme.CARET_COLOR, rect, width=2, border_radius=4)
            elif caret_style == "underline":
                rect = pygame.Rect(caret_x, round(caret_y + caret_h + 8), char_w, 4)
                pygame.draw.rect(self.screen, theme.CARET_COLOR, rect, border_radius=2)
            else:
                rect = pygame.Rect(caret_x, round(caret_y + 8), 3, caret_h)
                pygame.draw.rect(self.screen, theme.CARET_COLOR, rect, border_radius=1)

    def _draw_flame_icon(self, cx, bottom_y, intensity, now):
        """Draw a subtle, non-distracting 2-layer geometric flame scaled by intensity [0..1]."""
        intensity = max(0.2, min(1.0, intensity))
        sway = math.sin(now * 6.5) * (1.2 + intensity * 1.2)
        breathe = 1.0 + math.sin(now * 9.0) * 0.06
        h = (13.0 + intensity * 10.0) * breathe
        w = 6.5 + intensity * 3.0

        outer_col = theme.ERROR_FG if intensity >= 0.65 else theme.ACCENT_GOLD
        inner_col = theme.ACCENT_GOLD_SOFT if intensity >= 0.65 else theme.TEXT_PRIMARY

        outer_pts = [
            (cx, bottom_y),
            (cx - w, bottom_y - h * 0.36),
            (cx - w * 0.55, bottom_y - h * 0.72),
            (cx + sway, bottom_y - h),
            (cx + w * 0.62, bottom_y - h * 0.68),
            (cx + w, bottom_y - h * 0.34),
        ]
        pygame.draw.polygon(self.screen, outer_col, outer_pts)

        ih = h * 0.54
        iw = w * 0.48
        inner_pts = [
            (cx, bottom_y - 1),
            (cx - iw, bottom_y - ih * 0.42),
            (cx + sway * 0.5, bottom_y - ih),
            (cx + iw, bottom_y - ih * 0.40),
        ]
        pygame.draw.polygon(self.screen, inner_col, inner_pts)

    def _draw_fires_hud(self, right_edge, top, keyboard_view, now):
        """Render active fire count, hottest key, mini heat bar, and dynamic flame in Endless mode."""
        heat_map = getattr(keyboard_view, "session_heat", {}) if keyboard_view is not None else {}
        fires = sorted(
            [(k, v) for k, v in heat_map.items() if len(k) == 1 and v > 0.05],
            key=lambda item: item[1],
            reverse=True,
        )

        if not fires:
            chip_w, chip_h = 188, 44
            chip_rect = pygame.Rect(right_edge - chip_w, top + 2, chip_w, chip_h)
            pygame.draw.rect(self.screen, theme.SURFACE_CARD, chip_rect, border_radius=8)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, chip_rect, width=1, border_radius=8)
            # Calm green dot + ALL CLEAR label
            pygame.draw.circle(self.screen, theme.SUCCESS_FG, (chip_rect.x + 18, chip_rect.centery), 5)
            t1 = self.font_mgr.font_nav_bold.render("ALL CLEAR", True, theme.SUCCESS_FG)
            t2 = self.font_mgr.font_small.render("0 fires active", True, theme.TEXT_MUTED)
            self.screen.blit(t1, (chip_rect.x + 32, chip_rect.y + 6))
            self.screen.blit(t2, (chip_rect.x + 32, chip_rect.y + 24))
            return

        fire_count = len(fires)
        worst_key, worst_heat = fires[0]
        chip_w, chip_h = 264, 46
        chip_rect = pygame.Rect(right_edge - chip_w, top + 1, chip_w, chip_h)
        is_hot = worst_heat >= 0.65
        border_col = theme.ERROR_FG if is_hot else theme.BORDER_ACCENT
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, chip_rect, border_radius=8)
        pygame.draw.rect(self.screen, border_col, chip_rect, width=2 if is_hot else 1, border_radius=8)

        # Subtle dynamic flame icon on left
        self._draw_flame_icon(chip_rect.x + 22, chip_rect.bottom - 10, worst_heat, now)

        # Middle: fire count
        fire_word = "FIRE" if fire_count == 1 else "FIRES"
        cnt_surf = self.font_mgr.font_nav_bold.render(
            f"{fire_count} {fire_word}", True, theme.ERROR_FG if is_hot else theme.ACCENT_GOLD
        )
        sub_surf = self.font_mgr.font_small.render("put them out", True, theme.TEXT_MUTED)
        self.screen.blit(cnt_surf, (chip_rect.x + 42, chip_rect.y + 6))
        self.screen.blit(sub_surf, (chip_rect.x + 42, chip_rect.y + 25))

        # Divider
        div_x = chip_rect.x + 146
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (div_x, chip_rect.y + 8), (div_x, chip_rect.bottom - 8), 1)

        # Right: hottest/worst key + mini heat bar
        wk_lbl = self.font_mgr.font_small.render("WORST", True, theme.TEXT_MUTED)
        wk_val = self.font_mgr.font_nav_bold.render(
            f"{worst_key.upper()}  {int(round(worst_heat * 100))}%", True, theme.TEXT_PRIMARY
        )
        self.screen.blit(wk_lbl, (div_x + 12, chip_rect.y + 5))
        self.screen.blit(wk_val, (div_x + 12, chip_rect.y + 19))

        # Mini severity meter bar along bottom-right
        bar_rect = pygame.Rect(div_x + 12, chip_rect.bottom - 8, chip_rect.right - (div_x + 24), 4)
        pygame.draw.rect(self.screen, theme.SURFACE_KEYCAP, bar_rect, border_radius=2)
        fill_w = max(4, int(round(bar_rect.width * min(1.0, worst_heat))))
        pygame.draw.rect(
            self.screen, border_col,
            pygame.Rect(bar_rect.x, bar_rect.y, fill_w, bar_rect.height),
            border_radius=2,
        )

    def _draw_ranked_hp_and_fires_hud(self, right_edge, top, keyboard_view, ranked, now):
        """Draw compact Health Bar + Fires Threshold chip on the right of the Practice metrics row."""
        chip_w, chip_h = 376, 52
        chip_rect = pygame.Rect(right_edge - chip_w, top, chip_w, chip_h)

        dmg_flash = max(0.0, 1.0 - (now - ranked.damage_flash_time) / 0.35) if ranked.damage_flash_time > 0 else 0.0
        heal_flash = max(0.0, 1.0 - (now - ranked.heal_flash_time) / 0.45) if ranked.heal_flash_time > 0 else 0.0

        stage_num, fire_thresh, chip_dmg = ranked.stage_info
        active_fires = ranked.count_active_fires(keyboard_view.session_heat if keyboard_view else {})
        over_thresh = active_fires > fire_thresh

        if dmg_flash > 0.1 or over_thresh:
            bdr_col = theme.ERROR_FG
            bdr_w = 2
        elif heal_flash > 0.1:
            bdr_col = theme.SUCCESS_FG
            bdr_w = 2
        else:
            bdr_col = theme.BORDER_SUBTLE
            bdr_w = 1

        pygame.draw.rect(self.screen, theme.SURFACE_CARD, chip_rect, border_radius=8)
        pygame.draw.rect(self.screen, bdr_col, chip_rect, width=bdr_w, border_radius=8)

        # Left half: Health Bar (HP 0..100)
        hp_frac = max(0.0, min(1.0, ranked.hp / ranked.MAX_HP))
        hp_col = theme.SUCCESS_FG if hp_frac > 0.55 else (theme.ACCENT_GOLD if hp_frac > 0.25 else theme.ERROR_FG)
        if dmg_flash > 0.25:
            hp_col = theme.ERROR_FG
        elif heal_flash > 0.25:
            hp_col = theme.SUCCESS_FG

        hp_lbl = self.font_mgr.font_nav_bold.render(f"HP  {int(round(ranked.hp))}/100", True, hp_col)
        self.screen.blit(hp_lbl, (chip_rect.x + 12, chip_rect.y + 7))

        bar_w = 188
        bar_r = pygame.Rect(chip_rect.x + 12, chip_rect.y + 30, bar_w, 12)
        pygame.draw.rect(self.screen, theme.SURFACE_KEYCAP, bar_r, border_radius=4)
        fill_w = int(round(bar_w * hp_frac))
        if fill_w > 0:
            pygame.draw.rect(self.screen, hp_col, pygame.Rect(bar_r.x, bar_r.y, fill_w, bar_r.height), border_radius=4)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, bar_r, width=1, border_radius=4)

        # Divider
        div_x = chip_rect.x + 214
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (div_x, chip_rect.y + 8), (div_x, chip_rect.bottom - 8), 1)

        # Right half: Dynamic flame + Fires vs Stage Threshold
        worst_heat = max(keyboard_view.session_heat.values(), default=0.0) if (keyboard_view and keyboard_view.session_heat) else 0.0
        if active_fires > 0:
            self._draw_flame_icon(div_x + 18, chip_rect.bottom - 12, max(0.35, worst_heat), now)
        f_col = theme.ERROR_FG if over_thresh else (theme.ACCENT_GOLD if active_fires > 0 else theme.SUCCESS_FG)
        f_lbl = self.font_mgr.font_nav_bold.render(f"FIRES {active_fires}/{fire_thresh}", True, f_col)
        self.screen.blit(f_lbl, (div_x + 36, chip_rect.y + 7))

        sub_txt = f"CHIP -{chip_dmg:g}/KEY!" if over_thresh else f"STAGE {stage_num} SAFE"
        sub_col = theme.ERROR_FG if over_thresh else theme.TEXT_MUTED
        s_surf = self.font_mgr.font_small.render(sub_txt, True, sub_col)
        self.screen.blit(s_surf, (div_x + 36, chip_rect.y + 28))

        # Brief event toast right below the chip if recent
        if ranked.event_text and (now - ranked.event_time) < 1.35:
            ev_s = self.font_mgr.font_small.render(ranked.event_text, True, ranked.event_col or theme.ACCENT_GOLD)
            self.screen.blit(ev_s, ev_s.get_rect(topright=(chip_rect.right, chip_rect.bottom + 4)))

    def _draw_timer_and_labels(self, engine, left, top, max_w=None, keyboard_view=None, now=0.0, key_burner_ranked=None):
        """Draw live tabular metrics (plus Fires HUD in Endless or HP/Fires HUD in Ranked)."""
        is_ranked = bool(key_burner_ranked and key_burner_ranked.active)
        metrics = []
        if is_ranked:
            mult, mult_lbl = key_burner_ranked.multiplier_info
            stage_num, _, _ = key_burner_ranked.stage_info
            metrics.append((f"{key_burner_ranked.score}", "SCORE", theme.ACCENT_GOLD))
            metrics.append((mult_lbl, "MULT", theme.ACCENT_GOLD if mult >= 2 else theme.TEXT_SECONDARY))
            metrics.append((f"{key_burner_ranked.fires_extinguished}", "EXTING.", theme.SUCCESS_FG))
            if engine.state == GameState.RUNNING:
                metrics.append((f"{int(round(engine.live_wpm))}", "WPM", theme.TEXT_PRIMARY))
        else:
            if engine.test_category == TestCategory.ENDLESS:
                metrics.append((f"{engine.current_word_idx}", "WORDS (∞)", theme.ACCENT_GOLD))
                el = int(engine.elapsed_seconds)
                metrics.append((f"{el // 60}:{el % 60:02d}", "ELAPSED", theme.TEXT_SECONDARY))
            elif engine.test_category == TestCategory.WORDS:
                curr_w = min(engine.current_word_idx, engine.word_count_target)
                metrics.append((f"{curr_w}/{engine.word_count_target}", "WORDS", theme.ACCENT_GOLD))
                metrics.append((f"{engine.elapsed_seconds:.1f}s", "ELAPSED", theme.TEXT_SECONDARY))
            else:
                metrics.append((str(engine.time_remaining), "TIME", theme.ACCENT_GOLD))

            if engine.state == GameState.RUNNING:
                metrics.append((f"{int(round(engine.live_wpm))}", "WPM", theme.TEXT_PRIMARY))
                metrics.append((f"{int(round(engine.live_acc))}%", "ACC", theme.TEXT_SECONDARY))
                w_acc = int(round(getattr(engine, "live_word_acc", 100.0)))
                metrics.append((f"{w_acc}%", "W-ACC", theme.TEXT_SECONDARY))

        x = left
        for val_str, lbl_str, val_col in metrics:
            val_surf = self.font_mgr.render_tabular_number(val_str, val_col)
            self.screen.blit(val_surf, (x, top))
            lbl_surf = self.font_mgr.font_small.render(lbl_str, True, theme.TEXT_MUTED)
            self.screen.blit(lbl_surf, (x, top + val_surf.get_height() + 2))
            x += max(val_surf.get_width(), lbl_surf.get_width()) + 32

        if is_ranked and max_w is not None:
            self._draw_ranked_hp_and_fires_hud(left + max_w, top, keyboard_view, key_burner_ranked, now)
        elif (
            engine.test_category == TestCategory.ENDLESS
            and max_w is not None
            and keyboard_view is not None
            and keyboard_view.show_live_heatmap
        ):
            self._draw_fires_hud(left + max_w, top, keyboard_view, now)
        # Weak-Key Drills: show compact target-keys chip
        elif getattr(engine, "target_error_keys", None):
            keys_str = "  ".join(str(k).upper() for k in engine.target_error_keys[:6])
            tag_surf = self.font_mgr.font_nav_bold.render(keys_str, True, theme.ACCENT_GOLD)
            lbl_surf = self.font_mgr.font_small.render("TARGET KEYS", True, theme.TEXT_MUTED)
            pill_r = pygame.Rect(x, top + 6, tag_surf.get_width() + 20, 28)
            pygame.draw.rect(self.screen, theme.SURFACE_PILL_ACTIVE, pill_r, border_radius=6)
            pygame.draw.rect(self.screen, theme.BORDER_ACCENT, pill_r, width=1, border_radius=6)
            self.screen.blit(tag_surf, tag_surf.get_rect(center=pill_r.center))
            self.screen.blit(lbl_surf, (x, pill_r.bottom + 6))

    # ─────────────────────────────────────────────────────────────────────────
    # RESULTS OVERLAY
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_results_overlay(self, engine, now, screen_w, screen_h, mouse_pos=(0, 0), selected_idx=0, key_burner_ranked=None, app_screen=None):
        """Render 200ms fade-in results overlay with clickable Restart / Hub / Menu actions."""
        if self.results_start_time == 0.0:
            self.results_start_time = now

        elapsed = now - self.results_start_time
        alpha = min(235, int((elapsed / 0.200) * 235))

        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((theme.BG_CANVAS[0], theme.BG_CANVAS[1], theme.BG_CANVAS[2], alpha))
        self.screen.blit(overlay, (0, 0))

        if alpha < 100:
            return

        is_ranked = bool(key_burner_ranked and key_burner_ranked.active)
        is_practice = (app_screen == AppScreenState.PRACTICE_MODE)
        center_x = screen_w // 2
        card_w, card_h = (740 if is_practice else 680), (466 if is_ranked else 446)
        card_x = center_x - card_w // 2
        card_y = (screen_h - card_h) // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        y = card_y + 30
        title_txt = "KEY BURNER (RANKED)  —  OVERHEATED" if is_ranked else "RESULTS"
        title_surf = self.font_mgr.font_heading.render(title_txt, True, theme.ERROR_FG if is_ranked else theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, y)))

        if is_ranked:
            stg, _, _ = key_burner_ranked.stage_info
            sub = f"SCORE: {key_burner_ranked.score:,}   ·   FIRES OUT: {key_burner_ranked.fires_extinguished}   ·   STAGE {stg}"
            if key_burner_ranked.made_top5:
                sub += "   ·   ★ NEW TOP 5!"
            sub_s = self.font_mgr.font_small.render(sub, True, theme.ACCENT_GOLD)
            self.screen.blit(sub_s, sub_s.get_rect(center=(center_x, y + 24)))

        # 5 clean metric tiles
        wpm_val = f"{int(round(engine.live_wpm))}"
        raw_val = f"{int(round(engine.live_raw))}"
        acc_val = f"{int(round(engine.live_acc))}%"
        w_acc_val = f"{int(round(getattr(engine, 'live_word_acc', 100.0)))}%"
        time_val = f"{engine.elapsed_seconds:.1f}s"

        tiles = [
            ("WPM",   wpm_val,   theme.ACCENT_GOLD),
            ("RAW",   raw_val,   theme.TEXT_PRIMARY),
            ("ACC",   acc_val,   theme.TEXT_PRIMARY),
            ("W-ACC", w_acc_val, theme.TEXT_SECONDARY),
            ("TIME",  time_val,  theme.TEXT_SECONDARY),
        ]
        tile_w, tile_h = 112, 72
        tile_gap = 12
        tiles_total_w = len(tiles) * tile_w + (len(tiles) - 1) * tile_gap
        tx = center_x - tiles_total_w // 2
        ty = card_y + (76 if is_ranked else 68)

        for lbl, val, col in tiles:
            t_rect = pygame.Rect(tx, ty, tile_w, tile_h)
            pygame.draw.rect(self.screen, theme.SURFACE_PILL, t_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, t_rect, width=1, border_radius=theme.RADIUS_MD)
            l_surf = self.font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
            self.screen.blit(l_surf, l_surf.get_rect(center=(t_rect.centerx, ty + 18)))
            v_surf = self.font_mgr.font_heading.render(val, True, col)
            self.screen.blit(v_surf, v_surf.get_rect(center=(t_rect.centerx, ty + 46)))
            tx += tile_w + tile_gap

        # WPM Sparkline box
        spark_y = ty + tile_h + 16
        spark_rect = pygame.Rect(card_x + 36, spark_y, card_w - 72, 78)
        pygame.draw.rect(self.screen, theme.SURFACE_PILL, spark_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, spark_rect, width=1, border_radius=theme.RADIUS_MD)
        s_lbl = self.font_mgr.font_small.render("WPM PACE", True, theme.TEXT_MUTED)
        self.screen.blit(s_lbl, (spark_rect.left + 12, spark_rect.top + 8))

        wpm_hist = getattr(engine, "wpm_history", [])
        if len(wpm_hist) >= 2:
            sp_plot = pygame.Rect(spark_rect.left + 16, spark_rect.top + 28, spark_rect.width - 32, spark_rect.height - 38)
            peak = max(max(wpm_hist), 10.0)
            pts = [
                (
                    sp_plot.left + int((i / (len(wpm_hist) - 1)) * sp_plot.width),
                    sp_plot.bottom - int((v / peak) * sp_plot.height),
                )
                for i, v in enumerate(wpm_hist)
            ]
            area_s = pygame.Surface((sp_plot.width + 2, sp_plot.height + 2), pygame.SRCALPHA)
            poly = [(p[0] - sp_plot.left, p[1] - sp_plot.top) for p in pts]
            poly.append((pts[-1][0] - sp_plot.left, sp_plot.height))
            poly.append((pts[0][0] - sp_plot.left, sp_plot.height))
            pygame.draw.polygon(area_s, (226, 183, 20, 32), poly)
            self.screen.blit(area_s, (sp_plot.left, sp_plot.top))
            pygame.draw.aalines(self.screen, theme.ACCENT_GOLD, False, pts)
            pk_surf = self.font_mgr.font_small.render(f"peak {int(round(peak))}", True, theme.ACCENT_GOLD_DIM)
            self.screen.blit(pk_surf, pk_surf.get_rect(topright=(spark_rect.right - 12, spark_rect.top + 8)))
        else:
            flat_surf = self.font_mgr.font_small.render("short session — pace curve available on longer runs", True, theme.TEXT_DIM)
            self.screen.blit(flat_surf, flat_surf.get_rect(center=(spark_rect.centerx, spark_rect.centery + 8)))

        # Mistyped keys summary
        err_y = spark_rect.bottom + 18
        has_weak_keys = False
        if engine.error_map:
            top_errors = sorted(
                [(k, d) for k, d in engine.error_map.items() if k != "[overflow]"],
                key=lambda item: sum(item[1].values()),
                reverse=True,
            )[:3]
            if top_errors:
                has_weak_keys = True
                err_title = self.font_mgr.font_small.render("TOP MISTYPED KEYS", True, theme.ERROR_FG)
                self.screen.blit(err_title, err_title.get_rect(center=(center_x, err_y)))
                err_y += 22
                for target, pressed_dict in top_errors:
                    pressed_str = ", ".join([f"'{k}': {v}x" for k, v in pressed_dict.items()])
                    err_line = f"'{target}'  ->  {pressed_str}"
                    el_surf = self.font_mgr.font_nav.render(err_line, True, theme.TEXT_SECONDARY)
                    self.screen.blit(el_surf, el_surf.get_rect(center=(center_x, err_y)))
                    err_y += 22
        if not has_weak_keys:
            perf_surf = self.font_mgr.font_nav.render("Flawless run — zero mistyped keys.", True, theme.SUCCESS_FG)
            self.screen.blit(perf_surf, perf_surf.get_rect(center=(center_x, err_y + 22)))

        # Clickable & keyboard-navigable action buttons
        btn_y = card_y + card_h - 62
        buttons = []
        if has_weak_keys:
            buttons.append(("Weak Keys [W]", "weak_keys"))
        buttons.append(("Restart [Enter]", "restart"))
        if is_practice:
            buttons.append(("Practice Hub [P]", "practice_hub"))
        buttons.append(("Main Menu [M]", "menu"))

        btn_h = 38
        if len(buttons) >= 4:
            btn_w, btn_gap = 168, 10
        elif len(buttons) == 3:
            btn_w, btn_gap = 192, 12
        else:
            btn_w, btn_gap = 198, 16

        sel_idx = max(0, min(selected_idx, len(buttons) - 1))
        total_bw = len(buttons) * btn_w + (len(buttons) - 1) * btn_gap
        bx = center_x - total_bw // 2
        for i, (label, action) in enumerate(buttons):
            b_rect = pygame.Rect(bx, btn_y, btn_w, btn_h)
            self.results_button_rects.append((b_rect, action))
            is_sel = (i == sel_idx)
            is_hover = b_rect.collidepoint(mouse_pos)
            if is_sel:
                bg = theme.ACCENT_GOLD_SOFT if is_hover else theme.ACCENT_GOLD
                fg = theme.TEXT_ON_ACCENT
                pygame.draw.rect(self.screen, bg, b_rect, border_radius=8)
                pygame.draw.rect(self.screen, theme.TEXT_PRIMARY, b_rect.inflate(4, 4), width=2, border_radius=10)
            else:
                bg = theme.SURFACE_CARD_HOVER if is_hover else theme.SURFACE_KEYCAP
                fg = theme.TEXT_PRIMARY
                pygame.draw.rect(self.screen, bg, b_rect, border_radius=8)
                pygame.draw.rect(
                    self.screen,
                    theme.BORDER_ACCENT if is_hover else theme.BORDER_SUBTLE,
                    b_rect, width=1, border_radius=8
                )
            b_surf = self.font_mgr.font_nav_bold.render(label, True, fg)
            self.screen.blit(b_surf, b_surf.get_rect(center=b_rect.center))
            bx += btn_w + btn_gap

        nav_hint = self.font_mgr.font_small.render("←/→ select  ·  enter confirm  ·  tab quick restart", True, theme.TEXT_MUTED)
        self.screen.blit(nav_hint, nav_hint.get_rect(center=(center_x, card_y + card_h - 14)))

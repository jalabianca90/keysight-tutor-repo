import time
import pygame
from font_loader import FontManager
from model import CharState, InputMode, TestCategory, AppScreenState
from engine import GameState
import stats_manager
import theme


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

        # Unified interactive hitboxes (populated each frame during render)
        self.home_item_rects = []       # [(pygame.Rect, idx), ...]
        self.nav_hitboxes = []          # [(pygame.Rect, action, value), ...]
        self.pause_item_rects = []      # [(pygame.Rect, idx), ...]
        self.results_button_rects = []  # [(pygame.Rect, action), ...]
        self.settings_item_rects = []   # [(pygame.Rect, idx), ...]
        self.stats_back_rect = None     # pygame.Rect or None
        self.settings_back_rect = None  # pygame.Rect or None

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
               settings_selected_idx=0, settings_from_pause=False):
        now = time.monotonic()
        dt = max(0.001, min(0.1, now - self._last_frame_time))
        self._last_frame_time = now

        sw, sh = self.screen.get_size()
        self.home_item_rects = []
        self.nav_hitboxes = []
        self.pause_item_rects = []
        self.results_button_rects = []
        self.settings_item_rects = []
        self.stats_back_rect = None
        self.settings_back_rect = None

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
            self._draw_home_stats(sw, sh, mouse_pos)

        elif app_screen == AppScreenState.SETTINGS_VIEW:
            self._draw_settings_view(sw, sh, settings, settings_selected_idx, mouse_pos, settings_from_pause)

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
            self._draw_module_screen(engine, nav_options, app_screen, sw, sh, now, keyboard_view, mouse_pos)

            if pause_open:
                self._draw_contextual_pause_menu(
                    engine=engine, nav_options=nav_options,
                    app_screen=app_screen,
                    selected_idx=pause_selected_idx,
                    sw=sw, sh=sh
                )
            elif engine and engine.state == GameState.FINISHED:
                self._draw_results_overlay(engine, now, sw, sh, mouse_pos)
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
        """Render the refined minimal Linear/Monkeytype Home Hub."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2

        menu_items = [
            ("lessons",  "Lessons",     "Progressive finger drills",       "SOON"),
            ("practice", "Practice",    "Live virtual keyboard guidance",  None),
            ("test",     "Evaluations", "Timed & word-count speed runs",   None),
            ("stats",    "Stats",       "Session history & key analytics", None),
            ("settings", "Settings",    "Display & typing preferences",    None),
            ("exit",     "Exit",        "Close KeySight",                  None),
        ]

        card_w = min(480, sw - 64)
        item_h = 56
        item_gap = 8
        list_total_h = len(menu_items) * item_h + (len(menu_items) - 1) * item_gap

        # Vertically balance header + menu list
        header_h = 100
        total_block_h = header_h + list_total_h
        block_top = max(36, (sh - total_block_h) // 2 - 12)

        # Brand Header
        title_surf = self.font_mgr.font_title.render("KEYSIGHT", True, theme.TEXT_PRIMARY)
        title_rect = title_surf.get_rect(center=(center_x, block_top + 22))
        self.screen.blit(title_surf, title_rect)

        # Minimal warm gold accent bar under title
        accent_w = 36
        pygame.draw.rect(
            self.screen, theme.ACCENT_GOLD,
            pygame.Rect(center_x - accent_w // 2, title_rect.bottom + 8, accent_w, 3),
            border_radius=2
        )

        tagline_surf = self.font_mgr.font_small.render("VISUAL TYPING TUTOR", True, theme.TEXT_MUTED)
        self.screen.blit(tagline_surf, tagline_surf.get_rect(center=(center_x, title_rect.bottom + 26)))

        # Subtle full-width card-aligned hairline
        card_x = center_x - card_w // 2
        divider_y = block_top + header_h - 18
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (card_x, divider_y), (card_x + card_w, divider_y), 1)

        # Menu Cards
        list_top = block_top + header_h
        for i, (icon_kind, label, subtitle, badge) in enumerate(menu_items):
            row_y = list_top + i * (item_h + item_gap)
            card_rect = pygame.Rect(card_x, row_y, card_w, item_h)
            self.home_item_rects.append((card_rect, i))

            is_sel = (i == selected_idx)
            is_hovered = card_rect.collidepoint(mouse_pos)
            active = is_sel or is_hovered

            bg_col = theme.SURFACE_CARD_HOVER if active else theme.SURFACE_CARD
            border_col = theme.BORDER_ACCENT if is_sel else (theme.BORDER_HOVER if is_hovered else theme.BORDER_SUBTLE)

            pygame.draw.rect(self.screen, bg_col, card_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(self.screen, border_col, card_rect, width=1, border_radius=theme.RADIUS_MD)

            if is_sel:
                # Slim gold left accent indicator
                pygame.draw.rect(
                    self.screen, theme.ACCENT_GOLD,
                    pygame.Rect(card_x + 1, row_y + 12, 3, item_h - 24),
                    border_radius=2
                )

            # Vector icon badge on the left
            icon_box = pygame.Rect(card_x + 16, row_y + (item_h - 34) // 2, 34, 34)
            icon_bg = theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP
            pygame.draw.rect(self.screen, icon_bg, icon_box, border_radius=7)
            icon_col = theme.ACCENT_GOLD if is_sel else theme.TEXT_SECONDARY
            self._draw_menu_icon(icon_kind, icon_box, icon_col)

            # Title & subtitle
            text_x = icon_box.right + 14
            lbl_col = theme.TEXT_PRIMARY if active else theme.TEXT_PRIMARY
            if is_sel:
                lbl_col = theme.ACCENT_GOLD_SOFT
            lbl_surf = self.font_mgr.font_label_bold.render(label, True, lbl_col)
            self.screen.blit(lbl_surf, (text_x, row_y + 10))

            sub_col = theme.TEXT_SECONDARY if active else theme.TEXT_MUTED
            sub_surf = self.font_mgr.font_small.render(subtitle, True, sub_col)
            self.screen.blit(sub_surf, (text_x, row_y + 32))

            # Right-side badge or subtle chevron
            if badge:
                b_surf = self.font_mgr.font_small.render(badge, True, theme.TEXT_MUTED)
                b_w = b_surf.get_width() + 14
                b_rect = pygame.Rect(card_x + card_w - b_w - 16, row_y + (item_h - 22) // 2, b_w, 22)
                pygame.draw.rect(self.screen, theme.SURFACE_KEYCAP, b_rect, border_radius=6)
                pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, b_rect, width=1, border_radius=6)
                self.screen.blit(b_surf, b_surf.get_rect(center=b_rect.center))
            elif is_sel:
                # Subtle right arrow indicator
                ax = card_x + card_w - 22
                ay = row_y + item_h // 2
                pygame.draw.lines(
                    self.screen, theme.ACCENT_GOLD, False,
                    [(ax - 4, ay - 4), (ax, ay), (ax - 4, ay + 4)], 2
                )

        # Bottom hint bar with subtle keycap pills
        self._draw_home_footer(sw, sh)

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
        elif kind == "exit":
            # Minimal X mark
            pygame.draw.line(self.screen, color, (cx - 5, cy - 5), (cx + 5, cy + 5), 2)
            pygame.draw.line(self.screen, color, (cx + 5, cy - 5), (cx - 5, cy + 5), 2)

    def _draw_home_footer(self, sw, sh):
        """Render clean keycap-style navigation hints at the bottom of Home Menu."""
        segments = [
            ("↑/↓", "navigate"),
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
        y = sh - 38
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

    def _draw_home_stats(self, sw, sh, mouse_pos=(0, 0)):
        """Full stats dashboard view launched from the Home Menu."""
        self.screen.fill(theme.BG_CANVAS)
        center_x = sw // 2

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
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, 65)))

        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (center_x - 340, 100), (center_x + 340, 100), 1)

        stats = stats_manager.compute_stats_summary()
        y = 130

        # Summary row
        box_w, box_h = 216, 86
        box_data = [
            ("TESTS RUN",     str(stats["total_tests"])),
            ("AVG / TOP WPM", f"{stats['avg_wpm']} / {stats['top_wpm']}"),
            ("AVG ACCURACY",  f"{stats['avg_acc']}%"),
        ]
        total_boxes_w = len(box_data) * box_w + (len(box_data) - 1) * 16
        boxes_x = center_x - total_boxes_w // 2
        for b_idx, (b_label, b_val) in enumerate(box_data):
            bx = boxes_x + b_idx * (box_w + 16)
            b_rect = pygame.Rect(bx, y, box_w, box_h)
            pygame.draw.rect(self.screen, theme.SURFACE_CARD, b_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, b_rect, width=1, border_radius=theme.RADIUS_MD)
            l_surf = self.font_mgr.font_small.render(b_label, True, theme.TEXT_MUTED)
            self.screen.blit(l_surf, (bx + 16, y + 14))
            v_surf = self.font_mgr.font_heading.render(b_val, True, theme.ACCENT_GOLD)
            self.screen.blit(v_surf, (bx + 16, y + 42))

        y += box_h + 24

        # Top errors
        err_box = pygame.Rect(center_x - 340, y, 680, 72)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, err_box, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_ERROR, err_box, width=1, border_radius=theme.RADIUS_MD)
        err_title_surf = self.font_mgr.font_small.render("MOST MISTYPED KEYS", True, theme.ERROR_FG)
        self.screen.blit(err_title_surf, (center_x - 324, y + 12))
        if stats["top_errors"]:
            err_str = "    ".join([f"'{t}': {c}x" for t, c in stats["top_errors"][:6]])
        else:
            err_str = "No mistyped keys recorded yet."
        err_val_surf = self.font_mgr.font_nav.render(err_str, True, theme.TEXT_PRIMARY)
        self.screen.blit(err_val_surf, (center_x - 324, y + 38))
        y += 96

        # Recent sessions
        rec_title = self.font_mgr.font_label_bold.render("RECENT SESSIONS", True, theme.TEXT_SECONDARY)
        self.screen.blit(rec_title, rec_title.get_rect(center=(center_x, y + 8)))
        pygame.draw.line(self.screen, theme.BORDER_SUBTLE, (center_x - 340, y + 26), (center_x + 340, y + 26), 1)
        y += 40

        recent_tests = stats.get("recent_tests", [])[:8]
        if recent_tests:
            for r_test in recent_tests:
                ts = r_test.get("timestamp", "N/A")
                wpm = r_test.get("wpm", 0.0)
                acc = r_test.get("accuracy", 100.0)
                cat = r_test.get("test_category", "time")
                tgt = r_test.get("target_val", 0)
                tgt_str = f"{tgt}s" if cat == "time" else f"{tgt}w"
                r_str = f"{ts}    WPM: {wpm:<6.1f}  ACC: {acc:<5.1f}%  [{cat.upper()} {tgt_str}]"
                r_surf = self.font_mgr.font_nav.render(r_str, True, theme.TEXT_PRIMARY)
                self.screen.blit(r_surf, r_surf.get_rect(centerx=center_x, y=y))
                y += 24
        else:
            no_surf = self.font_mgr.font_nav.render("No session logs yet. Complete a test to record stats.", True, theme.TEXT_MUTED)
            self.screen.blit(no_surf, no_surf.get_rect(center=(center_x, y + 10)))

        # Footer
        back_surf = self.font_mgr.font_small.render("esc / backspace  —  return to main menu", True, theme.TEXT_MUTED)
        self.screen.blit(back_surf, back_surf.get_rect(center=(center_x, sh - 34)))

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

    def _draw_module_screen(self, engine, nav_options, app_screen, sw, sh, now, keyboard_view=None, mouse_pos=(0, 0)):
        """Render the shared Zen typing viewport for test and practice modes."""
        test_w = min(self.max_test_width, sw - 96)
        test_area_left = (sw - test_w) // 2

        if app_screen == AppScreenState.PRACTICE_MODE:
            test_area_top = max(86, sh // 2 - self.viewport_height - 62)
        else:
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

        # Render 3-Line Test Viewport
        viewport_rect = pygame.Rect(test_area_left, test_area_top, test_w, self.viewport_height)
        self.screen.set_clip(viewport_rect)

        for line_idx, line in enumerate(line_layouts):
            line_y = test_area_top + line_idx * self.line_height - self.scroll_curr_y
            if line_y + self.line_height < test_area_top - 50 or line_y > test_area_top + self.viewport_height + 50:
                continue
            for item in line['items']:
                word_x = item['x']
                for ch_data in item['word'].chars:
                    glyph_surf = self.get_cached_glyph(ch_data.char_val, ch_data.state)
                    self.screen.blit(glyph_surf, (word_x, line_y))
                    word_x += glyph_surf.get_width()

        # Caret
        self._draw_caret(now, engine, test_area_top)

        # Reset clip
        self.screen.set_clip(None)

        # Live Metrics tucked neatly below the typing viewport
        self._draw_timer_and_labels(engine, test_area_left, test_area_top + self.viewport_height + 24)

        # Virtual keyboard for practice mode (generous sizing to fill lower canvas)
        if app_screen == AppScreenState.PRACTICE_MODE and keyboard_view is not None:
            kb_area_y = test_area_top + self.viewport_height + 92
            kb_area_h = max(180, sh - kb_area_y - 46)
            kb_area_w = min(1040, sw - 64)
            kb_area_x = (sw - kb_area_w) // 2
            keyboard_view.draw(
                area_x=kb_area_x,
                area_y=kb_area_y,
                area_w=kb_area_w,
                area_h=kb_area_h
            )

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
        if app_screen == AppScreenState.PRACTICE_MODE:
            groups.append([("practice", True, None, None)])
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
        zen_val = "on" if cfg.get("zen_typing", False) else "off"
        zones_val = "on" if cfg.get("finger_zones", False) else "off"
        mode_val = m_map.get(cfg.get("default_input_mode", InputMode.MODE_A), "stop on error")
        punct_val = "on" if cfg.get("use_punctuation", False) else "off"
        num_val = "on" if cfg.get("use_numbers", False) else "off"

        items = [
            ("Zen Typing",   "Fade top bar & footer while typing",   zen_val,   ["off", "on"]),
            ("Finger Zones", "Color-coded touch-typing key guides",  zones_val, ["off", "on"]),
            ("Input Mode",   "Default error-handling behavior",      mode_val,  ["stop on error", "standard", "req backspace"]),
            ("Punctuation",  "Include capitals & punctuation marks", punct_val, ["off", "on"]),
            ("Numbers",      "Mix random numbers into word lists",   num_val,   ["off", "on"]),
            ("Return" if from_pause else "Back to Menu", "Save & go back", "", []),
        ]

        card_h = len(items) * 68 + 28
        card_y = max(130, (sh - card_h) // 2)
        panel_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, panel_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, panel_rect, width=1, border_radius=theme.RADIUS_LG)

        item_h = 60
        row_gap = 8
        row_y = card_y + 14

        for i, (label, subtitle, curr_val, opts) in enumerate(items):
            row_rect = pygame.Rect(card_x + 16, row_y, card_w - 32, item_h)
            self.settings_item_rects.append((row_rect, i))
            is_sel = (i == selected_idx)

            if is_sel:
                pygame.draw.rect(self.screen, theme.SURFACE_CARD_HOVER, row_rect, border_radius=8)
                pygame.draw.rect(self.screen, theme.ACCENT_GOLD, (row_rect.x + 1, row_rect.y + 10, 3, item_h - 20), border_radius=2)

            lbl_col = theme.ACCENT_GOLD_SOFT if is_sel else theme.TEXT_PRIMARY
            lbl_surf = (self.font_mgr.font_label_bold if is_sel else self.font_mgr.font_label).render(label, True, lbl_col)
            self.screen.blit(lbl_surf, (row_rect.x + 18, row_rect.y + 11))

            sub_surf = self.font_mgr.font_small.render(subtitle, True, theme.TEXT_MUTED)
            self.screen.blit(sub_surf, (row_rect.x + 18, row_rect.y + 34))

            if opts:
                opt_x = row_rect.right - 14
                for opt in reversed(opts):
                    is_active = (opt == curr_val)
                    opt_col = theme.ACCENT_GOLD if is_active else (theme.TEXT_SECONDARY if is_sel else theme.TEXT_MUTED)
                    opt_surf = (self.font_mgr.font_nav_bold if is_active else self.font_mgr.font_nav).render(opt, True, opt_col)
                    opt_w = opt_surf.get_width()
                    opt_x -= opt_w
                    pill_h = 28
                    pill_y = row_rect.centery - pill_h // 2
                    if is_active:
                        b_rect = pygame.Rect(opt_x - 8, pill_y, opt_w + 16, pill_h)
                        pygame.draw.rect(
                            self.screen,
                            theme.SURFACE_PILL_ACTIVE if is_sel else theme.SURFACE_KEYCAP,
                            b_rect, border_radius=6
                        )
                    self.screen.blit(opt_surf, opt_surf.get_rect(midleft=(opt_x, row_rect.centery)))
                    opt_x -= 18
            else:
                act_surf = self.font_mgr.font_small.render(
                    "enter", True, theme.ACCENT_GOLD if is_sel else theme.TEXT_MUTED
                )
                self.screen.blit(act_surf, act_surf.get_rect(midright=(row_rect.right - 16, row_rect.centery)))

            row_y += item_h + row_gap

        footer_hint = "↑/↓ navigate  ·  ←/→ or click to change  ·  esc return"
        hint_surf = self.font_mgr.font_small.render(footer_hint, True, theme.TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, sh - 34)))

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
        card_w, card_h = 520, 318
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_OVERLAY, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        title_surf = self.font_mgr.font_label_bold.render("PRACTICE  —  PAUSED", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 28)))
        pygame.draw.line(
            self.screen, theme.BORDER_SUBTLE,
            (card_x + 24, card_y + 48),
            (card_x + card_w - 24, card_y + 48), 1
        )

        wc_val = str(nav_options.get('word_count', 25)) if nav_options else "25"

        items = [
            ("Word Count", wc_val, ["10", "25", "50", "100"]),
            ("Resume",     "", []),
            ("Restart",    "", []),
            ("Settings",   "", []),
            ("Main Menu",  "", []),
        ]

        self._draw_pause_rows(items, selected_idx, card_x, card_y + 60, card_w, item_h=44)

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

    def _draw_caret(self, now, engine, test_area_top):
        """Draw sleek 3px warm-gold caret with 1Hz blink when idle, resetting on keypress."""
        caret_y = test_area_top + (self.caret_curr_y - self.scroll_curr_y)
        caret_h = self.font_mgr.cap_height
        caret_w = 3

        visible = True
        if engine.state in (GameState.IDLE, GameState.RUNNING):
            time_since_keypress = now - engine.last_keypress_time
            if time_since_keypress > 0.5:
                cycle = int((time_since_keypress - 0.5) / 0.5)
                visible = (cycle % 2 == 1)

        if visible and engine.state != GameState.FINISHED:
            rect = pygame.Rect(round(self.caret_curr_x), round(caret_y + 8), caret_w, caret_h)
            pygame.draw.rect(self.screen, theme.CARET_COLOR, rect, border_radius=1)

    def _draw_timer_and_labels(self, engine, left, top):
        """Draw live tabular metrics tucked neatly below the typing canvas."""
        metrics = []
        if engine.test_category == TestCategory.WORDS:
            curr_w = min(engine.current_word_idx, engine.word_count_target)
            metrics.append((f"{curr_w}/{engine.word_count_target}", "WORDS", theme.ACCENT_GOLD))
            metrics.append((f"{engine.elapsed_seconds:.1f}s", "ELAPSED", theme.TEXT_SECONDARY))
        else:
            metrics.append((str(engine.time_remaining), "TIME", theme.ACCENT_GOLD))

        if engine.state == GameState.RUNNING:
            metrics.append((f"{int(round(engine.live_wpm))}", "WPM", theme.TEXT_PRIMARY))
            metrics.append((f"{int(round(engine.live_acc))}%", "ACC", theme.TEXT_SECONDARY))

        x = left
        for val_str, lbl_str, val_col in metrics:
            val_surf = self.font_mgr.render_tabular_number(val_str, val_col)
            self.screen.blit(val_surf, (x, top))
            lbl_surf = self.font_mgr.font_small.render(lbl_str, True, theme.TEXT_MUTED)
            self.screen.blit(lbl_surf, (x, top + val_surf.get_height() + 2))
            x += max(val_surf.get_width(), lbl_surf.get_width()) + 44

    # ─────────────────────────────────────────────────────────────────────────
    # RESULTS OVERLAY
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_results_overlay(self, engine, now, screen_w, screen_h, mouse_pos=(0, 0)):
        """Render 200ms fade-in results overlay with clickable Restart / Menu actions."""
        if self.results_start_time == 0.0:
            self.results_start_time = now

        elapsed = now - self.results_start_time
        alpha = min(235, int((elapsed / 0.200) * 235))

        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((theme.BG_CANVAS[0], theme.BG_CANVAS[1], theme.BG_CANVAS[2], alpha))
        self.screen.blit(overlay, (0, 0))

        if alpha < 100:
            return

        center_x = screen_w // 2
        card_w, card_h = 640, 380
        card_x = center_x - card_w // 2
        card_y = (screen_h - card_h) // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, theme.SURFACE_CARD, card_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

        y = card_y + 38
        title_surf = self.font_mgr.font_heading.render("RESULTS", True, theme.ACCENT_GOLD)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, y)))

        # 4 clean metric tiles
        wpm_val = f"{int(round(engine.live_wpm))}"
        raw_val = f"{int(round(engine.live_raw))}"
        acc_val = f"{int(round(engine.live_acc))}%"
        time_val = f"{engine.elapsed_seconds:.1f}s"

        tiles = [
            ("WPM",  wpm_val,  theme.ACCENT_GOLD),
            ("RAW",  raw_val,  theme.TEXT_PRIMARY),
            ("ACC",  acc_val,  theme.TEXT_PRIMARY),
            ("TIME", time_val, theme.TEXT_SECONDARY),
        ]
        tile_w, tile_h = 132, 76
        tile_gap = 14
        tiles_total_w = len(tiles) * tile_w + (len(tiles) - 1) * tile_gap
        tx = center_x - tiles_total_w // 2
        ty = card_y + 78

        for lbl, val, col in tiles:
            t_rect = pygame.Rect(tx, ty, tile_w, tile_h)
            pygame.draw.rect(self.screen, theme.SURFACE_PILL, t_rect, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, t_rect, width=1, border_radius=theme.RADIUS_MD)
            l_surf = self.font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
            self.screen.blit(l_surf, l_surf.get_rect(center=(t_rect.centerx, ty + 20)))
            v_surf = self.font_mgr.font_heading.render(val, True, col)
            self.screen.blit(v_surf, v_surf.get_rect(center=(t_rect.centerx, ty + 48)))
            tx += tile_w + tile_gap

        # Mistyped keys summary
        err_y = ty + tile_h + 26
        if engine.error_map:
            err_title = self.font_mgr.font_small.render("TOP MISTYPED KEYS", True, theme.ERROR_FG)
            self.screen.blit(err_title, err_title.get_rect(center=(center_x, err_y)))
            err_y += 22

            top_errors = sorted(engine.error_map.items(), key=lambda item: sum(item[1].values()), reverse=True)[:3]
            for target, pressed_dict in top_errors:
                pressed_str = ", ".join([f"'{k}': {v}x" for k, v in pressed_dict.items()])
                err_line = f"'{target}'  ->  {pressed_str}"
                el_surf = self.font_mgr.font_nav.render(err_line, True, theme.TEXT_SECONDARY)
                self.screen.blit(el_surf, el_surf.get_rect(center=(center_x, err_y)))
                err_y += 22
        else:
            perf_surf = self.font_mgr.font_nav.render("Flawless run — zero mistyped keys.", True, theme.SUCCESS_FG)
            self.screen.blit(perf_surf, perf_surf.get_rect(center=(center_x, err_y + 18)))

        # Clickable action buttons
        btn_y = card_y + card_h - 62
        buttons = [
            ("Restart  [Enter]", "restart", True),
            ("Main Menu",        "menu",    False),
        ]
        btn_w, btn_h, btn_gap = 190, 38, 16
        bx = center_x - (btn_w * 2 + btn_gap) // 2
        for label, action, is_primary in buttons:
            b_rect = pygame.Rect(bx, btn_y, btn_w, btn_h)
            self.results_button_rects.append((b_rect, action))
            is_hover = b_rect.collidepoint(mouse_pos)
            if is_primary:
                bg = theme.ACCENT_GOLD_SOFT if is_hover else theme.ACCENT_GOLD
                fg = theme.TEXT_ON_ACCENT
                pygame.draw.rect(self.screen, bg, b_rect, border_radius=8)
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

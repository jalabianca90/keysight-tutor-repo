import time
import pygame
from font_loader import FontManager
from model import CharState, InputMode, TestCategory, AppScreenState
from engine import GameState
import stats_manager

# Color Palette (Dark default)
COLOR_BG = (50, 52, 55)           # #323437 flat
COLOR_FUTURE = (100, 102, 105)     # #646669 untyped / dim
COLOR_CORRECT = (209, 208, 197)    # #d1d0c5 typed correctly (brightest)
COLOR_ERROR = (202, 71, 81)        # #ca4751 typed wrong
COLOR_ERROR_BG = (126, 42, 51)     # #7e2a33 subtle error background fill
COLOR_CARET = (198, 198, 198)      # #c6c6c6 caret
COLOR_ACCENT = (226, 183, 20)      # #e2b714 monkey yellow accent
COLOR_HOME_BG = (38, 40, 44)       # Slightly darker for home screen
COLOR_CARD = (44, 46, 50)          # Card background
COLOR_CARD_HOVER = (56, 59, 65)    # Card hover state
COLOR_MUTED = (70, 73, 80)         # Muted border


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

        # Results overlay fade-in animation
        self.results_start_time = 0.0

        # Home menu animation (subtle glow pulse)
        self._home_anim_start = time.monotonic()

    def _pre_render_glyphs(self):
        """Pre-render character surfaces for all states so font.render is never called inside draw()."""
        char_set = [chr(i) for i in range(32, 127)]
        states = [
            (CharState.PENDING, COLOR_FUTURE, None),
            (CharState.CORRECT, COLOR_CORRECT, None),
            (CharState.INCORRECT, COLOR_ERROR, COLOR_ERROR_BG),
            (CharState.EXTRA, COLOR_ERROR, COLOR_ERROR_BG),
        ]
        for ch in char_set:
            for state, fg, bg in states:
                surf = self.font_mgr.render_tracked_char(ch, fg, self.font_size, bg)
                self.glyph_cache[(ch, state)] = surf

    def get_cached_glyph(self, char, state):
        key = (char, state)
        if key not in self.glyph_cache:
            fg = COLOR_ERROR if state in (CharState.INCORRECT, CharState.EXTRA) else COLOR_CORRECT
            bg = COLOR_ERROR_BG if state in (CharState.INCORRECT, CharState.EXTRA) else None
            self.glyph_cache[key] = self.font_mgr.render_tracked_char(char, fg, self.font_size, bg)
        return self.glyph_cache[key]

    # ─────────────────────────────────────────────────────────────────────────
    # Main render dispatch
    # ─────────────────────────────────────────────────────────────────────────

    def render(self, engine=None, nav_options=None, app_screen=AppScreenState.HOME_MENU,
               pause_open=False, pause_selected_idx=0, home_selected_idx=0, keyboard_view=None):
        now = time.monotonic()
        sw, sh = self.screen.get_size()
        self.screen.fill(COLOR_BG)

        if app_screen == AppScreenState.HOME_MENU:
            self._draw_home_menu(sw, sh, home_selected_idx, now)

        elif app_screen == AppScreenState.STATS_VIEW:
            self._draw_home_stats(sw, sh)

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
            # Shared test/practice viewport rendering
            self._draw_module_screen(engine, nav_options, app_screen, sw, sh, now, keyboard_view)

            if pause_open:
                self._draw_contextual_pause_menu(
                    engine=engine, nav_options=nav_options,
                    app_screen=app_screen,
                    selected_idx=pause_selected_idx,
                    sw=sw, sh=sh
                )
            elif engine and engine.state == GameState.FINISHED:
                self._draw_results_overlay(engine, now, sw, sh)
            else:
                self._draw_footer_for_screen(app_screen, sw, sh, pause_open=False, game_state=engine.state if engine else GameState.IDLE)

    # ─────────────────────────────────────────────────────────────────────────
    # HOME MENU SCREEN
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_home_menu(self, sw, sh, selected_idx, now):
        """Render the main hub Home Menu screen."""
        self.screen.fill(COLOR_HOME_BG)

        center_x = sw // 2

        # Pulsing subtle glow under logo
        pulse = 0.5 + 0.5 * abs(((now - self._home_anim_start) % 3.0) / 1.5 - 1.0)
        glow_alpha = int(40 + pulse * 30)
        glow_surf = pygame.Surface((440, 120), pygame.SRCALPHA)
        glow_surf.fill((226, 183, 20, glow_alpha))
        self.screen.blit(glow_surf, glow_surf.get_rect(center=(center_x, sh // 2 - 160)))

        # Title
        title_font = self.font_mgr.font_timer
        title_surf = title_font.render("KEYSIGHT", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, sh // 2 - 185)))

        tagline_surf = self.font_mgr.font_label.render("VISUAL TYPING TUTOR", True, COLOR_FUTURE)
        self.screen.blit(tagline_surf, tagline_surf.get_rect(center=(center_x, sh // 2 - 148)))

        # Separator line
        pygame.draw.line(self.screen, COLOR_MUTED,
                         (center_x - 180, sh // 2 - 132),
                         (center_x + 180, sh // 2 - 132), 1)

        # Menu items
        menu_items = [
            ("⌨  TYPING TEST",    "Timed & word-count tests"),
            ("⬡  PRACTICE MODE",  "Virtual keyboard guidance"),
            ("✦  LESSONS",        "Progressive drills  [coming soon]"),
            ("◈  STATS",          "Session history & analytics"),
            ("✕  EXIT",           "Quit KeySight"),
        ]

        card_w = 420
        card_x = center_x - card_w // 2
        card_y_start = sh // 2 - 115
        item_h = 52
        item_gap = 4

        for i, (label, subtitle) in enumerate(menu_items):
            row_y = card_y_start + i * (item_h + item_gap)
            is_sel = (i == selected_idx)

            bg_col = COLOR_CARD_HOVER if is_sel else COLOR_CARD
            border_col = COLOR_ACCENT if is_sel else COLOR_MUTED

            card_rect = pygame.Rect(card_x, row_y, card_w, item_h)
            pygame.draw.rect(self.screen, bg_col, card_rect, border_radius=8)
            pygame.draw.rect(self.screen, border_col, card_rect, width=2, border_radius=8)

            if is_sel:
                # Gold left accent bar
                pygame.draw.rect(self.screen, COLOR_ACCENT,
                                 (card_x + 2, row_y + 6, 4, item_h - 12), border_radius=2)

            lbl_col = COLOR_ACCENT if is_sel else COLOR_CORRECT
            lbl_surf = self.font_mgr.font_label.render(label, True, lbl_col)
            self.screen.blit(lbl_surf, (card_x + 20, row_y + 8))

            sub_col = COLOR_FUTURE
            sub_surf = self.font_mgr.font_nav.render(subtitle, True, sub_col)
            self.screen.blit(sub_surf, (card_x + 20, row_y + 30))

        # Footer hint
        hint = "↑ / ↓  navigate    |    [space] / [enter]  select"
        hint_surf = self.font_mgr.font_nav.render(hint, True, COLOR_FUTURE)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, sh - 38)))

    # ─────────────────────────────────────────────────────────────────────────
    # STATS VIEW SCREEN (from Home)
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_home_stats(self, sw, sh):
        """Full stats dashboard view launched from the Home Menu."""
        self.screen.fill(COLOR_HOME_BG)
        center_x = sw // 2

        # Title
        title_surf = self.font_mgr.font_timer.render("STATS DASHBOARD", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, 65)))

        pygame.draw.line(self.screen, COLOR_MUTED, (center_x - 300, 100), (center_x + 300, 100), 1)

        stats = stats_manager.compute_stats_summary()
        y = 130

        # Summary row
        box_w, box_h = 220, 85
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
            pygame.draw.rect(self.screen, COLOR_CARD, b_rect, border_radius=10)
            pygame.draw.rect(self.screen, COLOR_MUTED, b_rect, width=1, border_radius=10)
            l_surf = self.font_mgr.font_nav.render(b_label, True, COLOR_FUTURE)
            self.screen.blit(l_surf, (bx + 14, y + 12))
            v_surf = self.font_mgr.font_label.render(b_val, True, COLOR_ACCENT)
            self.screen.blit(v_surf, (bx + 14, y + 44))

        y += box_h + 28

        # Top errors
        err_box = pygame.Rect(center_x - 340, y, 680, 70)
        pygame.draw.rect(self.screen, COLOR_CARD, err_box, border_radius=10)
        pygame.draw.rect(self.screen, (80, 40, 44), err_box, width=1, border_radius=10)
        err_title_surf = self.font_mgr.font_nav.render("MOST MISTYPED KEYS:", True, COLOR_ERROR)
        self.screen.blit(err_title_surf, (center_x - 326, y + 10))
        if stats["top_errors"]:
            err_str = "    ".join([f"'{t}': {c}x" for t, c in stats["top_errors"][:6]])
        else:
            err_str = "No mistyped keys recorded yet."
        err_val_surf = self.font_mgr.font_nav.render(err_str, True, COLOR_CORRECT)
        self.screen.blit(err_val_surf, (center_x - 326, y + 36))
        y += 90

        # Recent sessions
        rec_title = self.font_mgr.font_label.render("RECENT SESSIONS", True, COLOR_FUTURE)
        self.screen.blit(rec_title, rec_title.get_rect(center=(center_x, y + 10)))
        pygame.draw.line(self.screen, COLOR_MUTED, (center_x - 300, y + 28), (center_x + 300, y + 28), 1)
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
                r_str = f"  {ts}    WPM: {wpm:<6.1f}  ACC: {acc:<5.1f}%  [{cat.upper()} {tgt_str}]"
                r_surf = self.font_mgr.font_nav.render(r_str, True, COLOR_CORRECT)
                self.screen.blit(r_surf, r_surf.get_rect(centerx=center_x, y=y))
                y += 22
        else:
            no_surf = self.font_mgr.font_nav.render("No session logs yet. Complete a test to record stats.", True, COLOR_FUTURE)
            self.screen.blit(no_surf, no_surf.get_rect(center=(center_x, y + 10)))

        # Footer
        back_surf = self.font_mgr.font_nav.render("esc / backspace  —  return to main menu", True, COLOR_FUTURE)
        self.screen.blit(back_surf, back_surf.get_rect(center=(center_x, sh - 38)))

    # ─────────────────────────────────────────────────────────────────────────
    # LESSONS PLACEHOLDER SCREEN
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_lessons_placeholder(self, sw, sh):
        """Clean placeholder UI for the Lessons module."""
        self.screen.fill(COLOR_HOME_BG)
        center_x = sw // 2

        card_w, card_h = 600, 320
        card_rect = pygame.Rect(center_x - card_w // 2, sh // 2 - card_h // 2, card_w, card_h)
        pygame.draw.rect(self.screen, COLOR_CARD, card_rect, border_radius=14)
        pygame.draw.rect(self.screen, COLOR_MUTED, card_rect, width=2, border_radius=14)

        # Icon / heading
        icon_surf = self.font_mgr.font_timer.render("✦", True, COLOR_ACCENT)
        self.screen.blit(icon_surf, icon_surf.get_rect(center=(center_x, sh // 2 - 110)))

        title_surf = self.font_mgr.font_label.render("LESSONS MODE", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, sh // 2 - 65)))

        pygame.draw.line(self.screen, COLOR_MUTED,
                         (center_x - 200, sh // 2 - 48),
                         (center_x + 200, sh // 2 - 48), 1)

        lines = [
            "Progressive keybr-style lessons are in development.",
            "",
            "Coming soon:",
            "  •  Guided finger-position drills",
            "  •  Home row, top row & bottom row unlocks",
            "  •  Accuracy-gated progression system",
            "  •  Per-key adaptive difficulty",
        ]
        y = sh // 2 - 35
        for line in lines:
            col = COLOR_FUTURE if line.startswith("  •") else (COLOR_CORRECT if line else COLOR_FUTURE)
            if "Coming soon" in line:
                col = COLOR_ACCENT
            l_surf = self.font_mgr.font_nav.render(line, True, col)
            self.screen.blit(l_surf, l_surf.get_rect(centerx=center_x, y=y))
            y += 20

        # Footer
        hint = "esc  —  pause menu"
        hint_surf = self.font_mgr.font_nav.render(hint, True, COLOR_FUTURE)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, sh - 38)))

    # ─────────────────────────────────────────────────────────────────────────
    # TYPING TEST / PRACTICE MODE SHARED SCREEN
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_module_screen(self, engine, nav_options, app_screen, sw, sh, now, keyboard_view=None):
        """Render the shared typing viewport for test and practice modes."""
        # Center test viewport
        test_area_left = (sw - self.max_test_width) // 2

        # In practice mode, shift the viewport upward slightly to make room for keyboard
        if app_screen == AppScreenState.PRACTICE_MODE:
            test_area_top = max(60, sh // 2 - self.viewport_height - 80)
        else:
            test_area_top = (sh - self.viewport_height) // 2 - 20

        # Calculate word layout (line wrapping)
        line_layouts, target_caret_pos = self._calculate_layout(engine, test_area_left)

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

        # Top Nav Strip
        self._draw_nav_strip(nav_options, sw, top=35)

        # Module label
        if app_screen == AppScreenState.PRACTICE_MODE:
            lbl = self.font_mgr.font_nav.render("PRACTICE MODE", True, COLOR_ACCENT)
            self.screen.blit(lbl, (test_area_left, test_area_top - 24))

        # Render 3-Line Test Viewport
        viewport_rect = pygame.Rect(test_area_left, test_area_top, self.max_test_width, self.viewport_height)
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

        # Timer / Metrics
        self._draw_timer_and_labels(engine, test_area_left, test_area_top + self.viewport_height + 30)

        # Virtual keyboard for practice mode
        if app_screen == AppScreenState.PRACTICE_MODE and keyboard_view is not None:
            kb_area_h = min(200, sh - (test_area_top + self.viewport_height + 100) - 50)
            kb_area_y = test_area_top + self.viewport_height + 100
            if kb_area_h > 80:
                keyboard_view.draw(
                    area_x=test_area_left,
                    area_y=kb_area_y,
                    area_w=self.max_test_width,
                    area_h=kb_area_h
                )

    # ─────────────────────────────────────────────────────────────────────────
    # CONTEXTUAL PAUSE MENU
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_contextual_pause_menu(self, engine, nav_options, app_screen, selected_idx, sw, sh):
        """Render a contextual pause menu overlay appropriate to the current module."""
        # Backdrop
        backdrop = pygame.Surface((sw, sh), pygame.SRCALPHA)
        backdrop.fill((20, 22, 25, 210))
        self.screen.blit(backdrop, (0, 0))

        center_x = sw // 2

        if app_screen == AppScreenState.TYPING_TEST:
            self._draw_test_pause_menu(engine, nav_options, selected_idx, center_x, sw, sh)
        elif app_screen == AppScreenState.PRACTICE_MODE:
            self._draw_practice_pause_menu(engine, nav_options, selected_idx, center_x, sw, sh)
        elif app_screen == AppScreenState.LESSONS_MODE:
            self._draw_lessons_pause_menu(selected_idx, center_x, sw, sh)

    def _draw_test_pause_menu(self, engine, nav_options, selected_idx, center_x, sw, sh):
        """Test module contextual pause menu (settings + actions)."""
        card_w, card_h = 620, 440
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        # Card background
        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, (40, 42, 46), card_rect, border_radius=14)
        pygame.draw.rect(self.screen, COLOR_MUTED, card_rect, width=2, border_radius=14)

        # Title bar
        title_surf = self.font_mgr.font_label.render("TYPING TEST  —  PAUSED", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 26)))
        pygame.draw.line(self.screen, COLOR_MUTED,
                         (card_x + 24, card_y + 46),
                         (card_x + card_w - 24, card_y + 46), 1)

        m_map = {InputMode.MODE_B: "standard", InputMode.MODE_A: "stop on error", InputMode.MODE_C: "req backspace"}
        cat_val = nav_options.get('category', TestCategory.TIME) if nav_options else TestCategory.TIME
        mode_val = m_map.get(nav_options.get('mode'), 'standard') if nav_options else "standard"
        punct_val = "on" if (nav_options and nav_options.get('punct')) else "off"
        num_val = "on" if (nav_options and nav_options.get('nums')) else "off"

        if cat_val == TestCategory.TIME:
            target_val = f"{nav_options.get('duration', 15)}s"
            target_opts = ["15s", "30s", "60s"]
        else:
            target_val = str(nav_options.get('word_count', 25))
            target_opts = ["10", "25", "50", "100"]

        # 8 items: 0-4 settings, 5 resume, 6 restart, 7 main menu
        items = [
            ("Mode Category", cat_val, ["time", "words"]),
            ("Target",        target_val, target_opts),
            ("Input Mode",    mode_val, ["standard", "stop on error", "req backspace"]),
            ("Punctuation",   punct_val, ["off", "on"]),
            ("Numbers",       num_val, ["off", "on"]),
            ("Resume Test",   "", []),
            ("Restart Test",  "", []),
            ("Main Menu",     "", []),
        ]

        item_start_y = card_y + 60
        item_h = 42

        for i, (label, curr_val, opts) in enumerate(items):
            row_y = item_start_y + i * item_h
            is_sel = (i == selected_idx)

            if is_sel:
                row_rect = pygame.Rect(card_x + 20, row_y, card_w - 40, item_h - 4)
                pygame.draw.rect(self.screen, (55, 58, 68), row_rect, border_radius=6)
                pygame.draw.rect(self.screen, COLOR_ACCENT, (card_x + 20, row_y + 4, 4, item_h - 12), border_radius=2)

            lbl_col = COLOR_CORRECT if is_sel else COLOR_FUTURE
            prefix = "> " if is_sel else "  "
            lbl_surf = self.font_mgr.font_label.render(f"{prefix}{label}", True, lbl_col)
            self.screen.blit(lbl_surf, (card_x + 36, row_y + 10))

            if opts:
                opt_x = card_x + card_w - 32
                for opt in reversed(opts):
                    is_active = (opt == curr_val)
                    opt_col = COLOR_ACCENT if is_active else (COLOR_CORRECT if is_sel else COLOR_FUTURE)
                    opt_surf = self.font_mgr.font_nav.render(opt, True, opt_col)
                    opt_w = opt_surf.get_width()
                    opt_x -= opt_w
                    if is_active:
                        b_rect = pygame.Rect(opt_x - 6, row_y + 8, opt_w + 12, item_h - 20)
                        pygame.draw.rect(self.screen, (70, 60, 20) if is_sel else (50, 52, 58), b_rect, border_radius=4)
                    self.screen.blit(opt_surf, (opt_x, row_y + 11))
                    opt_x -= 14
            elif label in ("Resume Test", "Restart Test", "Main Menu"):
                act_surf = self.font_mgr.font_nav.render("[space] / [enter]", True, COLOR_ACCENT if is_sel else COLOR_FUTURE)
                self.screen.blit(act_surf, (card_x + card_w - 32 - act_surf.get_width(), row_y + 11))

        # Hint bar
        hint_surf = self.font_mgr.font_nav.render(
            "↑/↓: navigate  •  ←/→ or [space]/[enter]: change value  •  esc: resume", True, COLOR_FUTURE)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, card_y + card_h - 16)))

    def _draw_practice_pause_menu(self, engine, nav_options, selected_idx, center_x, sw, sh):
        """Practice module contextual pause menu."""
        card_w, card_h = 500, 312
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, (40, 42, 46), card_rect, border_radius=14)
        pygame.draw.rect(self.screen, COLOR_MUTED, card_rect, width=2, border_radius=14)

        title_surf = self.font_mgr.font_label.render("PRACTICE MODE  —  PAUSED", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 26)))
        pygame.draw.line(self.screen, COLOR_MUTED,
                         (card_x + 24, card_y + 46),
                         (card_x + card_w - 24, card_y + 46), 1)

        m_map = {InputMode.MODE_B: "standard", InputMode.MODE_A: "stop on error", InputMode.MODE_C: "req backspace"}
        mode_val = m_map.get(nav_options.get('mode'), 'standard') if nav_options else "standard"
        wc_val = str(nav_options.get('word_count', 25)) if nav_options else "25"

        # 5 items: Word Count(0), Input Mode(1), Resume(2), Restart(3), Main Menu(4)
        items = [
            ("Word Count",       wc_val, ["10", "25", "50", "100"]),
            ("Input Mode",       mode_val, ["standard", "stop on error", "req backspace"]),
            ("Resume Practice",  "", []),
            ("Restart Practice", "", []),
            ("Main Menu",        "", []),
        ]

        item_start_y = card_y + 58
        item_h = 44

        for i, (label, curr_val, opts) in enumerate(items):
            row_y = item_start_y + i * item_h
            is_sel = (i == selected_idx)

            if is_sel:
                row_rect = pygame.Rect(card_x + 20, row_y, card_w - 40, item_h - 4)
                pygame.draw.rect(self.screen, (55, 58, 68), row_rect, border_radius=6)
                pygame.draw.rect(self.screen, COLOR_ACCENT, (card_x + 20, row_y + 4, 4, item_h - 12), border_radius=2)

            lbl_col = COLOR_CORRECT if is_sel else COLOR_FUTURE
            prefix = "> " if is_sel else "  "
            lbl_surf = self.font_mgr.font_label.render(f"{prefix}{label}", True, lbl_col)
            self.screen.blit(lbl_surf, (card_x + 36, row_y + 12))

            if opts:
                opt_x = card_x + card_w - 32
                for opt in reversed(opts):
                    is_active = (opt == curr_val)
                    opt_col = COLOR_ACCENT if is_active else (COLOR_CORRECT if is_sel else COLOR_FUTURE)
                    opt_surf = self.font_mgr.font_nav.render(opt, True, opt_col)
                    opt_w = opt_surf.get_width()
                    opt_x -= opt_w
                    if is_active:
                        b_rect = pygame.Rect(opt_x - 6, row_y + 9, opt_w + 12, item_h - 22)
                        pygame.draw.rect(self.screen, (70, 60, 20) if is_sel else (50, 52, 58), b_rect, border_radius=4)
                    self.screen.blit(opt_surf, (opt_x, row_y + 13))
                    opt_x -= 14
            else:
                act_surf = self.font_mgr.font_nav.render("[space] / [enter]", True, COLOR_ACCENT if is_sel else COLOR_FUTURE)
                self.screen.blit(act_surf, (card_x + card_w - 32 - act_surf.get_width(), row_y + 13))

        hint_surf = self.font_mgr.font_nav.render(
            "↑/↓: navigate  •  ←/→ or [space]/[enter]: change value  •  esc: resume", True, COLOR_FUTURE)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, card_y + card_h - 16)))

    def _draw_lessons_pause_menu(self, selected_idx, center_x, sw, sh):
        """Lessons module minimal pause menu."""
        card_w, card_h = 420, 190
        card_x = center_x - card_w // 2
        card_y = sh // 2 - card_h // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, (40, 42, 46), card_rect, border_radius=14)
        pygame.draw.rect(self.screen, COLOR_MUTED, card_rect, width=2, border_radius=14)

        title_surf = self.font_mgr.font_label.render("LESSONS  —  PAUSED", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, card_y + 26)))
        pygame.draw.line(self.screen, COLOR_MUTED,
                         (card_x + 24, card_y + 46),
                         (card_x + card_w - 24, card_y + 46), 1)

        items = ["Resume Lessons", "Main Menu"]
        item_start_y = card_y + 60
        item_h = 48
        for i, label in enumerate(items):
            row_y = item_start_y + i * item_h
            is_sel = (i == selected_idx)
            if is_sel:
                row_rect = pygame.Rect(card_x + 20, row_y, card_w - 40, item_h - 4)
                pygame.draw.rect(self.screen, (55, 58, 68), row_rect, border_radius=6)
                pygame.draw.rect(self.screen, COLOR_ACCENT, (card_x + 20, row_y + 4, 4, item_h - 12), border_radius=2)

            lbl_col = COLOR_CORRECT if is_sel else COLOR_FUTURE
            prefix = "> " if is_sel else "  "
            lbl_surf = self.font_mgr.font_label.render(f"{prefix}{label}", True, lbl_col)
            self.screen.blit(lbl_surf, (card_x + 36, row_y + 13))

            act_surf = self.font_mgr.font_nav.render("[space] / [enter]", True, COLOR_ACCENT if is_sel else COLOR_FUTURE)
            # Draw a subtle bordered background around the key labels to make them stand out
            act_w = act_surf.get_width()
            b_rect = pygame.Rect(card_x + card_w - 32 - act_w - 8, row_y + 8, act_w + 12, item_h - 18)
            pygame.draw.rect(self.screen, (30, 30, 32), b_rect, border_radius=4)
            pygame.draw.rect(self.screen, COLOR_MUTED, b_rect, width=1, border_radius=4)
            self.screen.blit(act_surf, (card_x + card_w - 32 - act_surf.get_width(), row_y + 13))

        hint_surf = self.font_mgr.font_nav.render(
            "↑/↓: navigate  •  ←/→ or [space]/[enter]: change value  •  esc: resume", True, COLOR_FUTURE)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, card_y + card_h - 16)))

    # ─────────────────────────────────────────────────────────────────────────
    # FOOTER
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_footer_for_screen(self, app_screen, sw, sh, pause_open=False, game_state=GameState.IDLE):
        """Draw contextual footer hint based on the current module and state."""
        bottom_y = sh - 38

        if app_screen == AppScreenState.TYPING_TEST:
            if game_state == GameState.FINISHED:
                text = "enter / tab  —  restart    |    esc  —  settings menu"
            else:
                text = "esc  —  pause / menu    |    tab  —  restart test"
        elif app_screen == AppScreenState.PRACTICE_MODE:
            if game_state == GameState.FINISHED:
                text = "enter / tab  —  restart practice    |    esc  —  menu"
            else:
                text = "esc  —  pause / menu    |    tab  —  restart practice"
        elif app_screen == AppScreenState.LESSONS_MODE:
            text = "esc  —  pause / menu"
        else:
            text = ""

        if text:
            surf = self.font_mgr.font_nav.render(text, True, COLOR_FUTURE)
            self.screen.blit(surf, surf.get_rect(center=(sw // 2, bottom_y)))

    # ─────────────────────────────────────────────────────────────────────────
    # TEST VIEWPORT HELPERS (shared with module screen)
    # ─────────────────────────────────────────────────────────────────────────

    def _calculate_layout(self, engine, left_margin):
        """Compute line wrapping layout for all words and find exact caret target position."""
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

            if current_x + word_w > left_margin + self.max_test_width and current_line_items:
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
        """Draw 3px wide caret with 1Hz hard-cut blink when idle, resetting on keypress."""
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
            pygame.draw.rect(self.screen, COLOR_CARET, rect)

    def _draw_timer_and_labels(self, engine, left, top):
        """Draw timer digits and mode indicator sitting below test area."""
        if engine.test_category == TestCategory.WORDS:
            time_val = f"{engine.elapsed_seconds:.1f}s"
            timer_surf = self.font_mgr.render_tabular_number(time_val, COLOR_ACCENT)
            self.screen.blit(timer_surf, (left, top))

            label_surf = self.font_mgr.font_label.render("ELAPSED", True, COLOR_FUTURE)
            self.screen.blit(label_surf, (left, top + timer_surf.get_height() + 4))

            prog_x = left + 180
            curr_w = min(engine.current_word_idx, engine.word_count_target)
            prog_val = f"{curr_w} / {engine.word_count_target}"
            prog_surf = self.font_mgr.render_tabular_number(prog_val, COLOR_ACCENT)
            self.screen.blit(prog_surf, (prog_x, top))

            prog_lbl = self.font_mgr.font_label.render("WORDS", True, COLOR_FUTURE)
            self.screen.blit(prog_lbl, (prog_x, top + prog_surf.get_height() + 4))

            if engine.state == GameState.RUNNING:
                wpm_str = f"{int(round(engine.live_wpm))}"
                wpm_surf = self.font_mgr.render_tabular_number(wpm_str, COLOR_ACCENT)
                wpm_x = left + 380
                self.screen.blit(wpm_surf, (wpm_x, top))
                wpm_lbl = self.font_mgr.font_label.render("WPM", True, COLOR_FUTURE)
                self.screen.blit(wpm_lbl, (wpm_x, top + wpm_surf.get_height() + 4))
        else:
            time_str = str(engine.time_remaining)
            timer_surf = self.font_mgr.render_tabular_number(time_str, COLOR_ACCENT)
            self.screen.blit(timer_surf, (left, top))

            label_surf = self.font_mgr.font_label.render("TIME", True, COLOR_FUTURE)
            self.screen.blit(label_surf, (label_surf.get_rect(centerx=left + timer_surf.get_width() // 2).x,
                                          top + timer_surf.get_height() + 4))

            if engine.state == GameState.RUNNING:
                wpm_str = f"{int(round(engine.live_wpm))}"
                wpm_surf = self.font_mgr.render_tabular_number(wpm_str, COLOR_ACCENT)
                wpm_x = left + 140
                self.screen.blit(wpm_surf, (wpm_x, top))
                wpm_lbl = self.font_mgr.font_label.render("WPM", True, COLOR_FUTURE)
                self.screen.blit(wpm_lbl, (wpm_x, top + wpm_surf.get_height() + 4))

    def _draw_nav_strip(self, nav_options, screen_w, top):
        """Draw top navigation strip in 14px dim with monkey yellow accent on active selections."""
        if not nav_options:
            return

        items = []
        cat = nav_options.get('category', TestCategory.TIME)
        if cat == TestCategory.TIME:
            cat_str = "mode: [time]  words"
        else:
            cat_str = "mode: time  [words]"
        items.append(('category', cat_str))

        if cat == TestCategory.TIME:
            dur_str = "target: "
            for d in [15, 30, 60]:
                dur_str += f"[{d}s] " if d == nav_options.get('duration') else f"{d}s "
            items.append(('target', dur_str.strip()))
        else:
            wc_str = "target: "
            for wc in [10, 25, 50, 100]:
                wc_str += f"[{wc}] " if wc == nav_options.get('word_count') else f"{wc} "
            items.append(('target', wc_str.strip()))

        m_map = {InputMode.MODE_B: "standard", InputMode.MODE_A: "stop on error", InputMode.MODE_C: "req backspace"}
        mode_str = f"input: {m_map.get(nav_options.get('mode'), 'standard')}"
        items.append(('mode', mode_str))

        punct_str = f"@ punct: {'on' if nav_options.get('punct') else 'off'}"
        items.append(('punct', punct_str))

        num_str = f"# numbers: {'on' if nav_options.get('nums') else 'off'}"
        items.append(('nums', num_str))

        full_text = "   |   ".join([text for _, text in items])
        nav_surf = self.font_mgr.font_nav.render(full_text, True, COLOR_FUTURE)
        nav_rect = nav_surf.get_rect(center=(screen_w // 2, top))
        self.screen.blit(nav_surf, nav_rect)

    # ─────────────────────────────────────────────────────────────────────────
    # RESULTS OVERLAY
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_results_overlay(self, engine, now, screen_w, screen_h):
        """Render 200ms fade-in results overlay displaying final WPM, RAW, Accuracy, and key errors."""
        if self.results_start_time == 0.0:
            self.results_start_time = now

        elapsed = now - self.results_start_time
        alpha = min(230, int((elapsed / 0.200) * 230))

        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((50, 52, 55, alpha))
        self.screen.blit(overlay, (0, 0))

        if alpha < 100:
            return

        center_x = screen_w // 2
        y = screen_h // 2 - 120

        title_surf = self.font_mgr.font_timer.render("TEST COMPLETED", True, COLOR_ACCENT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(center_x, y)))
        y += 60

        wpm_val = f"{int(round(engine.live_wpm))}"
        raw_val = f"{int(round(engine.live_raw))}"
        acc_val = f"{int(round(engine.live_acc))}%"
        time_taken_val = f"{engine.elapsed_seconds:.1f}s"

        if engine.test_category == TestCategory.WORDS:
            metrics_str = f"WPM: {wpm_val}    RAW: {raw_val}    ACC: {acc_val}    TIME TAKEN: {time_taken_val}"
        else:
            metrics_str = f"WPM: {wpm_val}    RAW: {raw_val}    ACC: {acc_val}    TIME: {time_taken_val}"

        m_surf = self.font_mgr.render_tracked_string(metrics_str, COLOR_CORRECT, font_size=24)
        self.screen.blit(m_surf, m_surf.get_rect(center=(center_x, y)))
        y += 50

        if engine.error_map:
            err_title = self.font_mgr.font_label.render("TOP MISTYPED KEYS", True, COLOR_ERROR)
            self.screen.blit(err_title, err_title.get_rect(center=(center_x, y)))
            y += 30

            top_errors = sorted(engine.error_map.items(), key=lambda item: sum(item[1].values()), reverse=True)[:3]
            for target, pressed_dict in top_errors:
                pressed_str = ", ".join([f"'{k}': {v}x" for k, v in pressed_dict.items()])
                err_line = f"'{target}' mistyped as {pressed_str}"
                el_surf = self.font_mgr.font_nav.render(err_line, True, COLOR_FUTURE)
                self.screen.blit(el_surf, el_surf.get_rect(center=(center_x, y)))
                y += 24

        y += 30
        prompt_surf = self.font_mgr.font_label.render("PRESS ENTER OR TAB TO RESTART", True, COLOR_ACCENT)
        self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(center_x, y)))

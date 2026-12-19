"""
Practice Module Typing Games:
  1. FallingWordsGame  — Arcade word-drop survival (lives, waves, lock-on typing, score)
  2. ComboSprintGame   — Timed accuracy-streak multiplier challenge (1x -> 4x combo meter)

Both games are self-contained, theme-aware, keyboard-first + mouse-friendly,
and follow KeySight's colorblind-friendly design principles.
"""

import math
import random
import time
import pygame
import theme
from model import TOP_200_WORDS, WordGenerator


# ═════════════════════════════════════════════════════════════════════════════
# 1. FALLING WORDS (ARCADE SURVIVAL)
# ═════════════════════════════════════════════════════════════════════════════

class FallingWord:
    def __init__(self, text, x_norm, y_norm, speed):
        self.text = text
        self.x_norm = x_norm      # Normalized horizontal position [0.10, 0.90]
        self.y_norm = y_norm      # Normalized vertical progress [0.0, 1.0] (1.0 = floor)
        self.speed = speed        # Progress per second
        self.typed_idx = 0


class ScorePopup:
    def __init__(self, text, x_norm, y_norm, created_at):
        self.text = text
        self.x_norm = x_norm
        self.y_norm = y_norm
        self.created_at = created_at


class FallingWordsGame:
    MAX_LIVES = 5

    def __init__(self):
        self.active_words = []
        self.locked_word = None
        self.popups = []
        self.score = 0
        self.high_score = 0
        self.lives = self.MAX_LIVES
        self.wave = 1
        self.words_cleared = 0
        self.streak = 0
        self.best_streak = 0
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.is_paused = False
        self.is_game_over = False
        self.last_update = time.monotonic()
        self.spawn_timer = 0.0
        self.damage_flash_time = 0.0
        self.shake_start_time = 0.0

        # Interactive hitboxes populated during draw()
        self.pause_item_rects = []
        self.gameover_button_rects = []

        self.reset()

    def reset(self):
        self.active_words = []
        self.locked_word = None
        self.popups = []
        self.score = 0
        self.lives = self.MAX_LIVES
        self.wave = 1
        self.words_cleared = 0
        self.streak = 0
        self.best_streak = 0
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.is_paused = False
        self.is_game_over = False
        self.last_update = time.monotonic()
        self.spawn_timer = 0.35  # Spawn first word quickly
        self.damage_flash_time = 0.0
        self.shake_start_time = 0.0
        self._spawn_word()

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False
        self.last_update = time.monotonic()

    @property
    def accuracy(self):
        if self.total_keystrokes <= 0:
            return 100.0
        return (self.correct_keystrokes / self.total_keystrokes) * 100.0

    def _spawn_interval(self):
        return max(0.95, 2.35 - (self.wave - 1) * 0.16)

    def _fall_speed(self):
        return min(0.22, 0.072 + (self.wave - 1) * 0.015)

    def _pick_word(self):
        # Unlock longer words as waves advance; avoid duplicate starting letters on screen when possible
        max_len = min(10, 4 + self.wave)
        min_len = 2 if self.wave <= 2 else 3
        active_starts = {w.text[0].lower() for w in self.active_words if w.text}
        candidates = [w for w in TOP_200_WORDS if min_len <= len(w) <= max_len]
        distinct = [w for w in candidates if w[0].lower() not in active_starts]
        pool = distinct if distinct else (candidates if candidates else TOP_200_WORDS)
        return random.choice(pool)

    def _spawn_word(self):
        if len(self.active_words) >= 8:
            return
        text = self._pick_word()
        # Pick x_norm spaced away from recent top words
        top_xs = [w.x_norm for w in self.active_words if w.y_norm < 0.25]
        best_x = random.uniform(0.14, 0.86)
        for _ in range(8):
            cand = random.uniform(0.14, 0.86)
            if all(abs(cand - tx) > 0.16 for tx in top_xs):
                best_x = cand
                break
        speed = self._fall_speed() * random.uniform(0.90, 1.12)
        self.active_words.append(FallingWord(text, best_x, 0.0, speed))

    def update(self):
        now = time.monotonic()
        dt = min(0.08, max(0.0, now - self.last_update))
        self.last_update = now

        if self.is_paused or self.is_game_over:
            return

        # Clean expired score popups
        self.popups = [p for p in self.popups if (now - p.created_at) < 0.75]

        # Advance falling words
        reached_floor = []
        for w in self.active_words:
            w.y_norm += w.speed * dt
            if w.y_norm >= 1.0:
                reached_floor.append(w)

        for w in reached_floor:
            self.active_words.remove(w)
            if self.locked_word is w:
                self.locked_word = None
            self.lives = max(0, self.lives - 1)
            self.streak = 0
            self.damage_flash_time = now
            self.shake_start_time = now
            if self.lives <= 0:
                self.is_game_over = True
                self.high_score = max(self.high_score, self.score)
                return

        # Spawn timer
        self.spawn_timer -= dt
        if self.spawn_timer <= 0.0 or not self.active_words:
            self._spawn_word()
            self.spawn_timer = self._spawn_interval()

    def process_key(self, char_str):
        if self.is_paused or self.is_game_over:
            return
        now = time.monotonic()

        if char_str == "backspace":
            if self.locked_word is not None:
                if self.locked_word.typed_idx > 0:
                    self.locked_word.typed_idx -= 1
                if self.locked_word.typed_idx == 0:
                    self.locked_word = None
            return

        if len(char_str) != 1 or ord(char_str) < 32:
            return

        self.total_keystrokes += 1
        ch = char_str.lower()

        # Lock onto the lowest matching word if not currently locked
        if self.locked_word is None:
            matches = [w for w in self.active_words if w.text[0].lower() == ch]
            if matches:
                # Prioritize the word closest to the floor (highest y_norm)
                self.locked_word = max(matches, key=lambda w: w.y_norm)
                self.locked_word.typed_idx = 1
                self.correct_keystrokes += 1
                if self.locked_word.typed_idx >= len(self.locked_word.text):
                    self._complete_word(self.locked_word, now)
            else:
                self.streak = 0
                self.shake_start_time = now
            return

        # Already locked on a word
        expected = self.locked_word.text[self.locked_word.typed_idx].lower()
        if ch == expected:
            self.locked_word.typed_idx += 1
            self.correct_keystrokes += 1
            if self.locked_word.typed_idx >= len(self.locked_word.text):
                self._complete_word(self.locked_word, now)
        else:
            self.streak = 0
            self.shake_start_time = now

    def _complete_word(self, word, now):
        self.words_cleared += 1
        self.streak += 1
        self.best_streak = max(self.best_streak, self.streak)
        pts = 10 * len(word.text) * self.wave + min(50, self.streak * 2)
        self.score += pts
        self.high_score = max(self.high_score, self.score)
        self.popups.append(ScorePopup(f"+{pts}", word.x_norm, word.y_norm, now))
        if word in self.active_words:
            self.active_words.remove(word)
        self.locked_word = None
        self.wave = 1 + (self.words_cleared // 8)

    def draw(self, screen, font_mgr, pause_open=False, pause_selected_idx=0,
             gameover_selected_idx=0, mouse_pos=(0, 0)):
        sw, sh = screen.get_size()
        now = time.monotonic()
        self.pause_item_rects = []
        self.gameover_button_rects = []

        screen.fill(theme.BG_TYPING)

        # Shake offset on miss/damage
        shake_x = 0
        if self.shake_start_time > 0.0:
            se = now - self.shake_start_time
            if se < 0.14:
                shake_x = int(round(math.sin(se * 95.0) * 4.5 * (1.0 - se / 0.14)))

        # Header HUD bar
        hud_rect = pygame.Rect(40, 22, sw - 80, 52)
        pygame.draw.rect(screen, theme.SURFACE_CARD, hud_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, hud_rect, width=1, border_radius=theme.RADIUS_MD)

        title_s = font_mgr.font_label_bold.render("FALLING WORDS", True, theme.ACCENT_GOLD)
        screen.blit(title_s, title_s.get_rect(midleft=(hud_rect.x + 18, hud_rect.centery)))

        # Center stats: SCORE · WAVE · CLEARED · ACC
        stats_items = [
            ("SCORE", str(self.score), theme.ACCENT_GOLD),
            ("WAVE",  str(self.wave), theme.TEXT_PRIMARY),
            ("WORDS", str(self.words_cleared), theme.TEXT_PRIMARY),
            ("ACC",   f"{int(round(self.accuracy))}%", theme.TEXT_SECONDARY),
        ]
        sx = hud_rect.centerx - 190
        for lbl, val, col in stats_items:
            l_s = font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
            v_s = font_mgr.font_nav_bold.render(val, True, col)
            screen.blit(l_s, (sx, hud_rect.y + 8))
            screen.blit(v_s, (sx, hud_rect.y + 24))
            sx += 98

        # Right: Lives (shapes + numeric count for colorblind accessibility)
        lives_lbl = font_mgr.font_small.render(f"LIVES {self.lives}/{self.MAX_LIVES}", True, theme.TEXT_SECONDARY)
        screen.blit(lives_lbl, lives_lbl.get_rect(midright=(hud_rect.right - 18, hud_rect.y + 15)))
        pip_right = hud_rect.right - 18
        for i in range(self.MAX_LIVES):
            idx_from_left = self.MAX_LIVES - 1 - i
            alive = idx_from_left < self.lives
            pip_r = pygame.Rect(pip_right - 16, hud_rect.y + 29, 14, 12)
            if alive:
                pygame.draw.rect(screen, theme.ERROR_FG, pip_r, border_radius=3)
            else:
                pygame.draw.rect(screen, theme.SURFACE_KEYCAP, pip_r, border_radius=3)
                pygame.draw.rect(screen, theme.BORDER_SUBTLE, pip_r, width=1, border_radius=3)
            pip_right -= 18

        # Arena bounds
        arena_rect = pygame.Rect(40 + shake_x, 90, sw - 80, sh - 152)
        pygame.draw.rect(screen, theme.BG_CANVAS, arena_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, arena_rect, width=1, border_radius=theme.RADIUS_LG)

        # Danger floor zone
        floor_y = arena_rect.bottom - 26
        flash_u = max(0.0, 1.0 - (now - self.damage_flash_time) / 0.35) if self.damage_flash_time > 0 else 0.0
        floor_col = theme.ERROR_FG if flash_u > 0.1 else theme.BORDER_ERROR
        pygame.draw.line(screen, floor_col, (arena_rect.x + 16, floor_y), (arena_rect.right - 16, floor_y), 3 if flash_u > 0.1 else 2)
        floor_lbl = font_mgr.font_small.render("DANGER LINE", True, theme.ERROR_FG if flash_u > 0.1 else theme.TEXT_DIM)
        screen.blit(floor_lbl, floor_lbl.get_rect(midright=(arena_rect.right - 20, floor_y + 13)))

        # Draw falling words
        usable_top = arena_rect.y + 28
        usable_h = max(120, (floor_y - 26) - usable_top)
        word_font = font_mgr.font_label_bold

        for w in self.active_words:
            is_locked = (w is self.locked_word)
            is_danger = (w.y_norm >= 0.72)

            cx = arena_rect.x + int(w.x_norm * arena_rect.width)
            cy = usable_top + int(w.y_norm * usable_h)

            tw, th = word_font.size(w.text)
            pad_x, pad_y = 14, 7
            pill_w = tw + pad_x * 2
            pill_h = th + pad_y * 2
            cx = max(arena_rect.x + pill_w // 2 + 12, min(arena_rect.right - pill_w // 2 - 12, cx))
            pill_rect = pygame.Rect(cx - pill_w // 2, cy - pill_h // 2, pill_w, pill_h)

            bg_col = theme.SURFACE_PILL_ACTIVE if is_locked else theme.SURFACE_CARD
            if is_locked:
                border_col = theme.ACCENT_GOLD
                border_w = 2
            elif is_danger:
                border_col = theme.ERROR_FG
                border_w = 2
            else:
                border_col = theme.BORDER_SUBTLE
                border_w = 1

            pygame.draw.rect(screen, bg_col, pill_rect, border_radius=8)
            pygame.draw.rect(screen, border_col, pill_rect, width=border_w, border_radius=8)

            # Danger triangle marker on left of pill when close to floor (non-color cue)
            if is_danger and not is_locked:
                tx = pill_rect.x - 10
                ty = pill_rect.centery
                pygame.draw.polygon(screen, theme.ERROR_FG, [(tx, ty - 5), (tx + 7, ty), (tx, ty + 5)])

            # Render typed prefix, next char, and remaining suffix
            typed_str = w.text[:w.typed_idx]
            next_str = w.text[w.typed_idx:w.typed_idx + 1]
            rem_str = w.text[w.typed_idx + 1:]

            cur_x = pill_rect.x + pad_x
            text_y = pill_rect.y + pad_y
            if typed_str:
                ts = word_font.render(typed_str, True, theme.SUCCESS_FG)
                screen.blit(ts, (cur_x, text_y))
                cur_x += ts.get_width()
            if next_str:
                nc_col = theme.ACCENT_GOLD if is_locked else theme.TEXT_PRIMARY
                ns = word_font.render(next_str, True, nc_col)
                screen.blit(ns, (cur_x, text_y))
                if is_locked:
                    pygame.draw.line(
                        screen, theme.ACCENT_GOLD,
                        (cur_x, text_y + th + 1), (cur_x + ns.get_width(), text_y + th + 1), 2
                    )
                cur_x += ns.get_width()
            if rem_str:
                rs = word_font.render(rem_str, True, theme.TEXT_SECONDARY if is_locked else theme.TEXT_PRIMARY)
                screen.blit(rs, (cur_x, text_y))

        # Floating score popups
        for p in self.popups:
            age = (now - p.created_at) / 0.75
            px = arena_rect.x + int(p.x_norm * arena_rect.width)
            py = usable_top + int(p.y_norm * usable_h) - int(age * 28)
            ps = font_mgr.font_nav_bold.render(p.text, True, theme.SUCCESS_FG)
            ps.set_alpha(max(0, int(255 * (1.0 - age))))
            screen.blit(ps, ps.get_rect(center=(px, py)))

        # Footer hint
        footer = "type to lock & clear words   ·   backspace unlock   ·   tab restart   ·   esc pause"
        f_surf = font_mgr.font_small.render(footer, True, theme.TEXT_MUTED)
        screen.blit(f_surf, f_surf.get_rect(center=(sw // 2, sh - 28)))

        # Overlays
        if self.is_game_over:
            self.gameover_button_rects = _draw_game_results_overlay(
                screen, font_mgr,
                title="FALLING WORDS  —  GAME OVER",
                tiles=[
                    ("SCORE", str(self.score), theme.ACCENT_GOLD),
                    ("WAVE",  str(self.wave), theme.TEXT_PRIMARY),
                    ("WORDS", str(self.words_cleared), theme.TEXT_PRIMARY),
                    ("ACC",   f"{int(round(self.accuracy))}%", theme.TEXT_SECONDARY),
                ],
                extra_line=f"Best Streak: {self.best_streak}   ·   High Score: {self.high_score}",
                selected_idx=gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif pause_open:
            self.pause_item_rects = _draw_simple_game_pause(
                screen, font_mgr, "FALLING WORDS  —  PAUSED",
                ["Resume", "Restart", "Settings", "Practice Hub", "Main Menu"],
                pause_selected_idx,
            )


# ═════════════════════════════════════════════════════════════════════════════
# 2. COMBO STREAK SPRINT (TIMED MULTIPLIER CHALLENGE)
# ═════════════════════════════════════════════════════════════════════════════

class ComboSprintGame:
    TIERS = [
        (0,  1, "1x"),
        (15, 2, "2x"),
        (35, 3, "3x"),
        (65, 4, "4x MAX"),
    ]

    def __init__(self, duration_sec=30):
        self.duration_sec = duration_sec
        self.generator = WordGenerator()
        self.words = []
        self.current_word_idx = 0
        self.current_char_idx = 0

        self.started = False
        self.is_paused = False
        self.is_finished = False
        self.start_time = 0.0
        self.pause_start = 0.0
        self.end_time = 0.0

        self.score = 0
        self.high_score = 0
        self.streak = 0
        self.best_streak = 0
        self.max_multiplier = 1
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.words_completed = 0
        self.shake_start_time = 0.0
        self.combo_break_time = 0.0

        self.nav_hitboxes = []
        self.pause_item_rects = []
        self.gameover_button_rects = []

        self.reset()

    def reset(self):
        self.words = self.generator.generate_block(40)
        self.current_word_idx = 0
        self.current_char_idx = 0
        self.started = False
        self.is_paused = False
        self.is_finished = False
        self.start_time = 0.0
        self.pause_start = 0.0
        self.end_time = 0.0
        self.score = 0
        self.streak = 0
        self.best_streak = 0
        self.max_multiplier = 1
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.words_completed = 0
        self.shake_start_time = 0.0
        self.combo_break_time = 0.0

    def pause(self):
        if not self.is_paused:
            self.is_paused = True
            if self.started and not self.is_finished:
                self.pause_start = time.monotonic()

    def resume(self):
        if self.is_paused:
            if self.started and not self.is_finished and self.pause_start > 0.0:
                self.start_time += (time.monotonic() - self.pause_start)
            self.is_paused = False
            self.pause_start = 0.0

    @property
    def multiplier_info(self):
        """Return (mult_int, tier_label, progress_to_next [0..1])."""
        mult, label = 1, "1x"
        next_thresh = self.TIERS[1][0]
        curr_thresh = 0
        for idx, (thresh, m, lbl) in enumerate(self.TIERS):
            if self.streak >= thresh:
                mult, label = m, lbl
                curr_thresh = thresh
                next_thresh = self.TIERS[idx + 1][0] if idx + 1 < len(self.TIERS) else thresh
        if next_thresh <= curr_thresh:
            return mult, label, 1.0
        prog = (self.streak - curr_thresh) / float(next_thresh - curr_thresh)
        return mult, label, max(0.0, min(1.0, prog))

    @property
    def time_remaining(self):
        if not self.started:
            return float(self.duration_sec)
        if self.is_finished:
            return 0.0
        now = self.pause_start if self.is_paused and self.pause_start > 0.0 else time.monotonic()
        return max(0.0, self.duration_sec - (now - self.start_time))

    @property
    def wpm(self):
        if not self.started:
            return 0.0
        now = self.end_time if self.is_finished else (self.pause_start if self.is_paused and self.pause_start > 0.0 else time.monotonic())
        elapsed = max(0.5, now - self.start_time)
        return (self.correct_keystrokes / 5.0) / (elapsed / 60.0)

    @property
    def accuracy(self):
        if self.total_keystrokes <= 0:
            return 100.0
        return (self.correct_keystrokes / self.total_keystrokes) * 100.0

    def update(self):
        if self.is_paused or self.is_finished or not self.started:
            return
        now = time.monotonic()
        if (now - self.start_time) >= self.duration_sec:
            self.is_finished = True
            self.end_time = self.start_time + self.duration_sec
            self.high_score = max(self.high_score, self.score)
            return
        if len(self.words) - self.current_word_idx < 15:
            self.words.extend(self.generator.generate_block(30))

    def process_key(self, char_str):
        if self.is_paused or self.is_finished:
            return
        now = time.monotonic()

        if char_str == "backspace":
            return

        if char_str == "space":
            word = self.words[self.current_word_idx]
            if self.current_char_idx >= len(word.target_text):
                mult, _, _ = self.multiplier_info
                self.score += len(word.target_text) * 10 * mult
                self.high_score = max(self.high_score, self.score)
                self.words_completed += 1
                self.current_word_idx += 1
                self.current_char_idx = 0
                self.update()
            return

        if len(char_str) != 1 or ord(char_str) < 32:
            return

        if not self.started:
            self.started = True
            self.start_time = now

        self.total_keystrokes += 1
        word = self.words[self.current_word_idx]
        if self.current_char_idx >= len(word.target_text):
            # Needs space to confirm word
            return

        expected = word.target_text[self.current_char_idx]
        if char_str == expected:
            self.correct_keystrokes += 1
            self.current_char_idx += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            mult, _, _ = self.multiplier_info
            self.max_multiplier = max(self.max_multiplier, mult)
            self.score += 5 * mult
            self.high_score = max(self.high_score, self.score)
        else:
            if self.streak >= 5:
                self.combo_break_time = now
            self.streak = 0
            self.shake_start_time = now

    def draw(self, screen, font_mgr, pause_open=False, pause_selected_idx=0,
             gameover_selected_idx=0, mouse_pos=(0, 0)):
        sw, sh = screen.get_size()
        now = time.monotonic()
        center_x = sw // 2
        self.nav_hitboxes = []
        self.pause_item_rects = []
        self.gameover_button_rects = []

        screen.fill(theme.BG_TYPING)

        # Shake offset on miss
        shake_x = 0
        if self.shake_start_time > 0.0:
            se = now - self.shake_start_time
            if se < 0.14:
                shake_x = int(round(math.sin(se * 95.0) * 4.5 * (1.0 - se / 0.14)))

        # Top pill bar: duration switcher (30s / 60s)
        pill_bar_w = 270
        pill_bar = pygame.Rect(center_x - pill_bar_w // 2, 26, pill_bar_w, 38)
        pygame.draw.rect(screen, theme.SURFACE_PILL, pill_bar, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, pill_bar, width=1, border_radius=theme.RADIUS_MD)

        mode_lbl = font_mgr.font_nav_bold.render("combo sprint", True, theme.ACCENT_GOLD)
        screen.blit(mode_lbl, mode_lbl.get_rect(midleft=(pill_bar.x + 14, pill_bar.centery)))

        px = pill_bar.right - 14
        for dur in (60, 30):
            is_act = (self.duration_sec == dur)
            txt = f"{dur}s"
            s = (font_mgr.font_nav_bold if is_act else font_mgr.font_nav).render(
                txt, True, theme.ACCENT_GOLD if is_act else theme.TEXT_MUTED
            )
            r = pygame.Rect(px - s.get_width() - 16, pill_bar.y + 6, s.get_width() + 16, 26)
            self.nav_hitboxes.append((r, "duration", dur))
            if is_act:
                pygame.draw.rect(screen, theme.SURFACE_PILL_ACTIVE, r, border_radius=6)
            elif r.collidepoint(mouse_pos):
                pygame.draw.rect(screen, theme.SURFACE_PILL_HOVER, r, border_radius=6)
            screen.blit(s, s.get_rect(center=r.center))
            px = r.x - 6

        # Combo Multiplier Card (center-top)
        mult, tier_lbl, tier_prog = self.multiplier_info
        combo_w = min(680, sw - 80)
        combo_rect = pygame.Rect(center_x - combo_w // 2, 96, combo_w, 108)
        pygame.draw.rect(screen, theme.SURFACE_CARD, combo_rect, border_radius=theme.RADIUS_LG)
        border_col = theme.BORDER_ACCENT if mult >= 2 else theme.BORDER_SUBTLE
        pygame.draw.rect(screen, border_col, combo_rect, width=2 if mult >= 2 else 1, border_radius=theme.RADIUS_LG)

        # Left: Multiplier badge
        badge_rect = pygame.Rect(combo_rect.x + 18, combo_rect.y + 18, 112, 72)
        pygame.draw.rect(
            screen,
            theme.SURFACE_PILL_ACTIVE if mult >= 2 else theme.SURFACE_KEYCAP,
            badge_rect, border_radius=theme.RADIUS_MD,
        )
        pygame.draw.rect(screen, border_col, badge_rect, width=2 if mult >= 3 else 1, border_radius=theme.RADIUS_MD)
        m_surf = font_mgr.font_heading.render(tier_lbl, True, theme.ACCENT_GOLD if mult >= 2 else theme.TEXT_PRIMARY)
        screen.blit(m_surf, m_surf.get_rect(center=badge_rect.center))

        # Middle: Streak & progress bar
        bar_x = badge_rect.right + 20
        bar_w = combo_rect.right - bar_x - 160
        streak_txt = f"STREAK  {self.streak}"
        if self.combo_break_time > 0 and (now - self.combo_break_time) < 0.7:
            streak_txt = "STREAK BROKEN!"
            st_col = theme.ERROR_FG
        else:
            st_col = theme.TEXT_PRIMARY
        st_surf = font_mgr.font_label_bold.render(streak_txt, True, st_col)
        screen.blit(st_surf, (bar_x, combo_rect.y + 22))

        track_rect = pygame.Rect(bar_x, combo_rect.y + 58, max(120, bar_w), 14)
        pygame.draw.rect(screen, theme.SURFACE_KEYCAP, track_rect, border_radius=7)
        fill_w = int(track_rect.width * tier_prog)
        if fill_w > 0:
            fill_col = theme.ACCENT_GOLD if mult >= 2 else theme.SUCCESS_FG
            pygame.draw.rect(screen, fill_col, pygame.Rect(track_rect.x, track_rect.y, fill_w, track_rect.height), border_radius=7)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, track_rect, width=1, border_radius=7)

        # Right: Score & Timer
        sc_lbl = font_mgr.font_small.render("SCORE", True, theme.TEXT_MUTED)
        sc_val = font_mgr.font_heading.render(str(self.score), True, theme.ACCENT_GOLD)
        screen.blit(sc_lbl, sc_lbl.get_rect(topright=(combo_rect.right - 22, combo_rect.y + 18)))
        screen.blit(sc_val, sc_val.get_rect(topright=(combo_rect.right - 22, combo_rect.y + 38)))

        # Active Word Queue Card (center)
        queue_w = min(780, sw - 80)
        queue_rect = pygame.Rect(center_x - queue_w // 2 + shake_x, 240, queue_w, 150)
        pygame.draw.rect(screen, theme.SURFACE_CARD, queue_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, queue_rect, width=1, border_radius=theme.RADIUS_LG)

        # Current word prominent in center
        curr_word = self.words[self.current_word_idx].target_text
        w_font = font_mgr.font_timer
        typed_str = curr_word[:self.current_char_idx]
        next_str = curr_word[self.current_char_idx:self.current_char_idx + 1]
        rem_str = curr_word[self.current_char_idx + 1:]

        total_w = w_font.size(curr_word)[0]
        wx = queue_rect.centerx - total_w // 2
        wy = queue_rect.y + 34

        if typed_str:
            ts = w_font.render(typed_str, True, theme.SUCCESS_FG)
            screen.blit(ts, (wx, wy))
            wx += ts.get_width()
        if next_str:
            ns = w_font.render(next_str, True, theme.ACCENT_GOLD)
            screen.blit(ns, (wx, wy))
            pygame.draw.line(
                screen, theme.ACCENT_GOLD,
                (wx, wy + ns.get_height() + 2), (wx + ns.get_width(), wy + ns.get_height() + 2), 3
            )
            wx += ns.get_width()
        else:
            # Prompt for space to confirm completed word
            sp_s = font_mgr.font_small.render("[space]", True, theme.ACCENT_GOLD)
            screen.blit(sp_s, (wx + 10, wy + 16))
        if rem_str:
            rs = w_font.render(rem_str, True, theme.TEXT_MUTED)
            screen.blit(rs, (wx, wy))

        # Upcoming words strip below current word
        upcoming = [w.target_text for w in self.words[self.current_word_idx + 1:self.current_word_idx + 7]]
        up_str = "   ".join(upcoming)
        up_surf = font_mgr.font_label.render(up_str, True, theme.TEXT_MUTED)
        screen.blit(up_surf, up_surf.get_rect(center=(queue_rect.centerx, queue_rect.bottom - 30)))

        # Bottom live metrics row (TIME · WPM · ACC · BEST STREAK)
        metrics_y = queue_rect.bottom + 38
        tiles = [
            ("TIME", f"{math.ceil(self.time_remaining)}s", theme.ACCENT_GOLD),
            ("WPM",  str(int(round(self.wpm))), theme.TEXT_PRIMARY),
            ("ACC",  f"{int(round(self.accuracy))}%", theme.TEXT_PRIMARY),
            ("BEST", str(self.best_streak), theme.TEXT_SECONDARY),
        ]
        tw_box, th_box, gap = 148, 72, 18
        total_mw = len(tiles) * tw_box + (len(tiles) - 1) * gap
        mx = center_x - total_mw // 2
        for lbl, val, col in tiles:
            r = pygame.Rect(mx, metrics_y, tw_box, th_box)
            pygame.draw.rect(screen, theme.SURFACE_CARD, r, border_radius=theme.RADIUS_MD)
            pygame.draw.rect(screen, theme.BORDER_SUBTLE, r, width=1, border_radius=theme.RADIUS_MD)
            ls = font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
            vs = font_mgr.font_heading.render(val, True, col)
            screen.blit(ls, ls.get_rect(center=(r.centerx, r.y + 20)))
            screen.blit(vs, vs.get_rect(center=(r.centerx, r.y + 48)))
            mx += tw_box + gap

        footer = "type cleanly to build multiplier   ·   space confirm word   ·   tab restart   ·   esc pause"
        f_surf = font_mgr.font_small.render(footer, True, theme.TEXT_MUTED)
        screen.blit(f_surf, f_surf.get_rect(center=(center_x, sh - 28)))

        if self.is_finished:
            self.gameover_button_rects = _draw_game_results_overlay(
                screen, font_mgr,
                title="COMBO SPRINT  —  COMPLETE",
                tiles=[
                    ("SCORE", str(self.score), theme.ACCENT_GOLD),
                    ("WPM",   str(int(round(self.wpm))), theme.TEXT_PRIMARY),
                    ("ACC",   f"{int(round(self.accuracy))}%", theme.TEXT_PRIMARY),
                    ("MAX",   f"{self.max_multiplier}x", theme.SUCCESS_FG),
                ],
                extra_line=f"Best Streak: {self.best_streak}   ·   Words: {self.words_completed}   ·   High Score: {self.high_score}",
                selected_idx=gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif pause_open:
            self.pause_item_rects = _draw_simple_game_pause(
                screen, font_mgr, "COMBO SPRINT  —  PAUSED",
                ["Resume", "Restart", "Settings", "Practice Hub", "Main Menu"],
                pause_selected_idx,
            )


# ═════════════════════════════════════════════════════════════════════════════
# SHARED GAME OVERLAYS (PAUSE & RESULTS)
# ═════════════════════════════════════════════════════════════════════════════

def _draw_simple_game_pause(screen, font_mgr, title, labels, selected_idx):
    sw, sh = screen.get_size()
    center_x = sw // 2
    overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
    overlay.fill(theme.BACKDROP_PAUSE)
    screen.blit(overlay, (0, 0))

    item_h = 44
    card_w = 440
    card_h = 72 + len(labels) * item_h + 28
    card_x = center_x - card_w // 2
    card_y = sh // 2 - card_h // 2

    card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
    pygame.draw.rect(screen, theme.SURFACE_OVERLAY, card_rect, border_radius=theme.RADIUS_LG)
    pygame.draw.rect(screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

    t_surf = font_mgr.font_label_bold.render(title, True, theme.ACCENT_GOLD)
    screen.blit(t_surf, t_surf.get_rect(center=(center_x, card_y + 28)))
    pygame.draw.line(screen, theme.BORDER_SUBTLE, (card_x + 24, card_y + 48), (card_x + card_w - 24, card_y + 48), 1)

    rects = []
    start_y = card_y + 60
    for i, label in enumerate(labels):
        row_y = start_y + i * item_h
        row_rect = pygame.Rect(card_x + 20, row_y, card_w - 40, item_h - 4)
        rects.append((row_rect, i))
        is_sel = (i == selected_idx)
        if is_sel:
            pygame.draw.rect(screen, theme.SURFACE_CARD_HOVER, row_rect, border_radius=7)
            pygame.draw.rect(screen, theme.ACCENT_GOLD, (card_x + 20, row_y + 6, 3, item_h - 16), border_radius=2)
        lbl_col = theme.TEXT_PRIMARY if is_sel else theme.TEXT_SECONDARY
        ls = (font_mgr.font_label_bold if is_sel else font_mgr.font_label).render(label, True, lbl_col)
        screen.blit(ls, (card_x + 36, row_y + (item_h - 4 - ls.get_height()) // 2))
        hint = font_mgr.font_small.render("enter", True, theme.ACCENT_GOLD if is_sel else theme.TEXT_MUTED)
        screen.blit(hint, hint.get_rect(midright=(card_x + card_w - 32, row_rect.centery)))

    h_surf = font_mgr.font_small.render("↑/↓ navigate   ·   enter select   ·   esc resume", True, theme.TEXT_MUTED)
    screen.blit(h_surf, h_surf.get_rect(center=(center_x, card_y + card_h - 18)))
    return rects


def _draw_game_results_overlay(screen, font_mgr, title, tiles, extra_line, selected_idx, mouse_pos):
    sw, sh = screen.get_size()
    center_x = sw // 2
    overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
    overlay.fill(theme.BACKDROP_RESULTS)
    screen.blit(overlay, (0, 0))

    card_w, card_h = 660, 340
    card_x = center_x - card_w // 2
    card_y = (sh - card_h) // 2

    card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
    pygame.draw.rect(screen, theme.SURFACE_CARD, card_rect, border_radius=theme.RADIUS_LG)
    pygame.draw.rect(screen, theme.BORDER_SUBTLE, card_rect, width=1, border_radius=theme.RADIUS_LG)

    t_surf = font_mgr.font_heading.render(title, True, theme.ACCENT_GOLD)
    screen.blit(t_surf, t_surf.get_rect(center=(center_x, card_y + 38)))

    # 4 metric tiles
    tile_w, tile_h, gap = 140, 74, 14
    total_tw = len(tiles) * tile_w + (len(tiles) - 1) * gap
    tx = center_x - total_tw // 2
    ty = card_y + 78
    for lbl, val, col in tiles:
        r = pygame.Rect(tx, ty, tile_w, tile_h)
        pygame.draw.rect(screen, theme.SURFACE_OVERLAY, r, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, r, width=1, border_radius=theme.RADIUS_MD)
        ls = font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
        vs = font_mgr.font_heading.render(val, True, col)
        screen.blit(ls, ls.get_rect(center=(r.centerx, r.y + 20)))
        screen.blit(vs, vs.get_rect(center=(r.centerx, r.y + 49)))
        tx += tile_w + gap

    ex_surf = font_mgr.font_nav.render(extra_line, True, theme.TEXT_SECONDARY)
    screen.blit(ex_surf, ex_surf.get_rect(center=(center_x, ty + tile_h + 32)))

    # Action buttons
    actions = [("Play Again", "restart"), ("Practice Hub", "hub"), ("Main Menu", "menu")]
    btn_w, btn_h, btn_gap = 164, 42, 16
    total_bw = len(actions) * btn_w + (len(actions) - 1) * btn_gap
    bx = center_x - total_bw // 2
    by = card_rect.bottom - 94

    rects = []
    for i, (label, act_id) in enumerate(actions):
        r = pygame.Rect(bx, by, btn_w, btn_h)
        rects.append((r, act_id))
        is_sel = (i == selected_idx)
        is_hov = r.collidepoint(mouse_pos)
        active = is_sel or is_hov
        bg = theme.SURFACE_PILL_ACTIVE if is_sel else (theme.SURFACE_CARD_HOVER if is_hov else theme.SURFACE_KEYCAP)
        bd = theme.BORDER_ACCENT if active else theme.BORDER_SUBTLE
        pygame.draw.rect(screen, bg, r, border_radius=8)
        pygame.draw.rect(screen, bd, r, width=2 if is_sel else 1, border_radius=8)
        ls = (font_mgr.font_nav_bold if is_sel else font_mgr.font_nav).render(
            label, True, theme.ACCENT_GOLD if is_sel else theme.TEXT_PRIMARY
        )
        screen.blit(ls, ls.get_rect(center=r.center))
        bx += btn_w + btn_gap

    hint = font_mgr.font_small.render("←/→ select   ·   enter confirm   ·   tab play again   ·   esc hub", True, theme.TEXT_MUTED)
    screen.blit(hint, hint.get_rect(center=(center_x, card_rect.bottom - 24)))
    return rects

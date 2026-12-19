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
import stats_manager
from layout import KEYBOARD_LAYOUT, FINGER_ZONES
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

    def __init__(self, mode="ranked"):
        self.mode = mode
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
        self.score_saved = False
        self.made_top5 = False
        self.last_update = time.monotonic()
        self.spawn_timer = 0.0
        self.damage_flash_time = 0.0
        self.shake_start_time = 0.0

        # Interactive hitboxes populated during draw()
        self.pause_item_rects = []
        self.gameover_button_rects = []

        self.reset(mode=mode)

    @property
    def pause_labels(self):
        if self.mode == "endless":
            return ["Finish & Summary", "Resume", "Restart", "Settings", "Practice Hub", "Main Menu"]
        return ["Resume", "Restart", "Settings", "Practice Hub", "Main Menu"]

    def _save_score_once(self):
        if not self.score_saved:
            self.score_saved = True
            self.high_score = max(self.high_score, self.score)
            if self.score > 0:
                self.made_top5 = stats_manager.record_practice_score("falling_words", self.mode, self.score)

    def finish_now(self):
        """End an Endless (or active) session and open the summary overlay."""
        self.is_paused = False
        self.is_game_over = True
        self._save_score_once()

    def reset(self, mode=None):
        if mode is not None:
            self.mode = mode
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
        self.score_saved = False
        self.made_top5 = False
        # Load existing top score for this mode
        saved = stats_manager.load_practice_scores().get("falling_words", {}).get(self.mode, [])
        self.high_score = saved[0] if saved else 0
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
        if self.mode == "endless":
            return max(1.35, 2.40 - (self.wave - 1) * 0.08)
        return max(0.95, 2.35 - (self.wave - 1) * 0.16)

    def _fall_speed(self):
        if self.mode == "endless":
            return min(0.115, 0.062 + (self.wave - 1) * 0.006)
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
            if self.mode == "endless":
                self.streak = 0
                continue
            self.lives = max(0, self.lives - 1)
            self.streak = 0
            self.damage_flash_time = now
            self.shake_start_time = now
            if self.lives <= 0:
                self.is_game_over = True
                self._save_score_once()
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

        # Right: Lives (Ranked) or Mode badge (Endless)
        if self.mode == "ranked":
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
        else:
            badge_s = font_mgr.font_small.render("ENDLESS  ·  NO LIVES LOST", True, theme.SUCCESS_FG)
            badge_r = pygame.Rect(0, 0, badge_s.get_width() + 20, 26)
            badge_r.midright = (hud_rect.right - 16, hud_rect.centery)
            pygame.draw.rect(screen, theme.SURFACE_PILL, badge_r, border_radius=6)
            pygame.draw.rect(screen, theme.SUCCESS_FG, badge_r, width=1, border_radius=6)
            screen.blit(badge_s, badge_s.get_rect(center=badge_r.center))

        # Arena bounds
        arena_rect = pygame.Rect(40 + shake_x, 90, sw - 80, sh - 152)
        pygame.draw.rect(screen, theme.BG_CANVAS, arena_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, arena_rect, width=1, border_radius=theme.RADIUS_LG)

        # Danger floor zone (Ranked only)
        floor_y = arena_rect.bottom - 26
        if self.mode == "ranked":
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
            is_danger = (self.mode == "ranked" and w.y_norm >= 0.72)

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
            res_title = "FALLING WORDS  —  SUMMARY" if self.mode == "endless" else "FALLING WORDS  —  GAME OVER"
            extra = f"Best Streak: {self.best_streak}   ·   Best ({self.mode.title()}): {self.high_score}"
            if self.made_top5:
                extra += "   ·   ★ NEW TOP 5!"
            self.gameover_button_rects = _draw_game_results_overlay(
                screen, font_mgr,
                title=res_title,
                tiles=[
                    ("SCORE", str(self.score), theme.ACCENT_GOLD),
                    ("WAVE",  str(self.wave), theme.TEXT_PRIMARY),
                    ("WORDS", str(self.words_cleared), theme.TEXT_PRIMARY),
                    ("ACC",   f"{int(round(self.accuracy))}%", theme.TEXT_SECONDARY),
                ],
                extra_line=extra,
                selected_idx=gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif pause_open:
            self.pause_item_rects = _draw_simple_game_pause(
                screen, font_mgr, f"FALLING WORDS ({self.mode.upper()})  —  PAUSED",
                self.pause_labels,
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

    def __init__(self, duration_sec=30, mode="ranked"):
        self.mode = mode
        self.duration_sec = duration_sec
        self.generator = WordGenerator()
        self.words = []
        self.current_word_idx = 0
        self.current_char_idx = 0

        self.started = False
        self.is_paused = False
        self.is_finished = False
        self.score_saved = False
        self.made_top5 = False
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

        self.reset(mode=mode)

    @property
    def pause_labels(self):
        if self.mode == "endless":
            return ["Finish & Summary", "Resume", "Restart", "Settings", "Practice Hub", "Main Menu"]
        return ["Resume", "Restart", "Settings", "Practice Hub", "Main Menu"]

    def _save_score_once(self):
        if not self.score_saved:
            self.score_saved = True
            self.high_score = max(self.high_score, self.score)
            if self.score > 0:
                self.made_top5 = stats_manager.record_practice_score("combo_sprint", self.mode, self.score)

    def finish_now(self):
        """End an Endless (or active) session and open the summary overlay."""
        self.is_paused = False
        if self.started and not self.is_finished:
            self.end_time = self.pause_start if self.pause_start > 0.0 else time.monotonic()
        self.is_finished = True
        self._save_score_once()

    def reset(self, mode=None):
        if mode is not None:
            self.mode = mode
        self.words = self.generator.generate_block(40)
        self.current_word_idx = 0
        self.current_char_idx = 0
        self.started = False
        self.is_paused = False
        self.is_finished = False
        self.score_saved = False
        self.made_top5 = False
        self.start_time = 0.0
        self.pause_start = 0.0
        self.end_time = 0.0
        self.score = 0
        saved = stats_manager.load_practice_scores().get("combo_sprint", {}).get(self.mode, [])
        self.high_score = saved[0] if saved else 0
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
    def time_elapsed(self):
        if not self.started:
            return 0.0
        now = self.end_time if self.is_finished else (self.pause_start if self.is_paused and self.pause_start > 0.0 else time.monotonic())
        return max(0.0, now - self.start_time)

    @property
    def time_remaining(self):
        if self.mode == "endless":
            return self.time_elapsed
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
        if self.mode == "ranked" and (now - self.start_time) >= self.duration_sec:
            self.is_finished = True
            self.end_time = self.start_time + self.duration_sec
            self._save_score_once()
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

        # Top pill bar: duration switcher (Ranked: 30s / 60s) or Endless + Finish pill
        pill_bar_w = 290 if self.mode == "endless" else 270
        pill_bar = pygame.Rect(center_x - pill_bar_w // 2, 26, pill_bar_w, 38)
        pygame.draw.rect(screen, theme.SURFACE_PILL, pill_bar, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, pill_bar, width=1, border_radius=theme.RADIUS_MD)

        hdr_lbl = "combo sprint · endless" if self.mode == "endless" else "combo sprint"
        mode_lbl = font_mgr.font_nav_bold.render(hdr_lbl, True, theme.ACCENT_GOLD)
        screen.blit(mode_lbl, mode_lbl.get_rect(midleft=(pill_bar.x + 14, pill_bar.centery)))

        if self.mode == "ranked":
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
        else:
            fin_s = font_mgr.font_nav_bold.render("finish", True, theme.SUCCESS_FG)
            fin_r = pygame.Rect(pill_bar.right - fin_s.get_width() - 24, pill_bar.y + 6, fin_s.get_width() + 16, 26)
            self.nav_hitboxes.append((fin_r, "finish", True))
            if fin_r.collidepoint(mouse_pos):
                pygame.draw.rect(screen, theme.SURFACE_PILL_HOVER, fin_r, border_radius=6)
            else:
                pygame.draw.rect(screen, theme.SURFACE_PILL_ACTIVE, fin_r, border_radius=6)
            screen.blit(fin_s, fin_s.get_rect(center=fin_r.center))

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

        # Bottom live metrics row (TIME/ELAPSED · WPM · ACC · BEST STREAK)
        metrics_y = queue_rect.bottom + 38
        time_lbl = "ELAPSED" if self.mode == "endless" else "TIME"
        time_val = f"{int(self.time_elapsed)}s" if self.mode == "endless" else f"{math.ceil(self.time_remaining)}s"
        tiles = [
            (time_lbl, time_val, theme.ACCENT_GOLD),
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
            res_title = "COMBO SPRINT  —  SUMMARY" if self.mode == "endless" else "COMBO SPRINT  —  COMPLETE"
            extra = f"Best Streak: {self.best_streak}   ·   Words: {self.words_completed}   ·   Best ({self.mode.title()}): {self.high_score}"
            if self.made_top5:
                extra += "   ·   ★ NEW TOP 5!"
            self.gameover_button_rects = _draw_game_results_overlay(
                screen, font_mgr,
                title=res_title,
                tiles=[
                    ("SCORE", str(self.score), theme.ACCENT_GOLD),
                    ("WPM",   str(int(round(self.wpm))), theme.TEXT_PRIMARY),
                    ("ACC",   f"{int(round(self.accuracy))}%", theme.TEXT_PRIMARY),
                    ("MAX",   f"{self.max_multiplier}x", theme.SUCCESS_FG),
                ],
                extra_line=extra,
                selected_idx=gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif pause_open:
            self.pause_item_rects = _draw_simple_game_pause(
                screen, font_mgr, f"COMBO SPRINT ({self.mode.upper()})  —  PAUSED",
                self.pause_labels,
                pause_selected_idx,
            )


# ═════════════════════════════════════════════════════════════════════════════
# 3. KEY BURNER — RANKED STATE (LAYERED ON PRACTICE_MODE ENGINE & UI)
# ═════════════════════════════════════════════════════════════════════════════

class KeyBurnerRankedState:
    """100% keystroke-driven Ranked scoring, stages, and HP tracker for Key Burner.

    Runs directly inside PRACTICE_MODE (same multi-line word stream, caret, and
    proportional 60% keyboard as Endless). Fires come strictly from the player's
    own mistypes — no spontaneous fires, no time-based drain.
    """

    MAX_HP = 100.0
    EXTINGUISH_HEAL = 5.0
    HOT_KEY_THRESH = 0.35

    # (min_words_completed, stage_num, max_safe_fires, chip_damage_per_keystroke)
    STAGES = [
        (0,  1, 3, 1.5),
        (15, 2, 2, 2.5),
        (30, 3, 2, 4.0),
        (50, 4, 1, 5.0),
    ]

    # (min_streak, mult_int, label)
    MULT_TIERS = [
        (0,  1, "1x"),
        (12, 2, "2x"),
        (28, 3, "3x"),
        (50, 4, "4x"),
    ]

    def __init__(self):
        self.active = False
        self.reset(active=False)

    def reset(self, active=True):
        self.active = bool(active)
        self.hp = self.MAX_HP
        self.score = 0
        saved = stats_manager.load_practice_scores().get("key_burner", {}).get("ranked", [])
        self.high_score = saved[0] if saved else 0
        self.streak = 0
        self.best_streak = 0
        self.fires_extinguished = 0
        self.words_completed = 0
        self.last_missed_key = None
        self.consecutive_same_key_misses = 0
        self.event_text = ""
        self.event_col = None
        self.event_time = 0.0
        self.damage_flash_time = 0.0
        self.heal_flash_time = 0.0
        self.score_saved = False
        self.made_top5 = False

    @property
    def stage_info(self):
        """Return (stage_num, fire_threshold, chip_damage) based on words completed."""
        stage_num, thresh, chip = 1, 3, 1.5
        for min_w, s_num, f_th, c_dmg in self.STAGES:
            if self.words_completed >= min_w:
                stage_num, thresh, chip = s_num, f_th, c_dmg
        return stage_num, thresh, chip

    @property
    def multiplier_info(self):
        mult, lbl = 1, "1x"
        for min_s, m, l in self.MULT_TIERS:
            if self.streak >= min_s:
                mult, lbl = m, l
        return mult, lbl

    @staticmethod
    def count_active_fires(session_heat):
        """Count keys currently burning at or above the hot threshold."""
        if not session_heat:
            return 0
        return sum(1 for v in session_heat.values() if v >= KeyBurnerRankedState.HOT_KEY_THRESH)

    def save_score_once(self):
        if not self.score_saved:
            self.score_saved = True
            self.high_score = max(self.high_score, self.score)
            if self.score > 0:
                self.made_top5 = stats_manager.record_practice_score("key_burner", "ranked", self.score)

    def on_word_complete(self):
        if not self.active or self.hp <= 0.0:
            return
        self.words_completed += 1
        mult, _ = self.multiplier_info
        self.score += 25 * mult
        self.high_score = max(self.high_score, self.score)

    def on_keystroke(self, expected_char, is_hit, prev_heat, new_heat, session_heat):
        """Apply keystroke-only scoring, fire damage, chip damage, and extinguish healing.

        Returns True if HP reached 0 (game over), else False.
        """
        if not self.active or self.hp <= 0.0:
            return False

        now = time.monotonic()
        exp_key = expected_char.upper() if expected_char else ""
        _, fire_thresh, chip_dmg = self.stage_info

        if is_hit:
            self.last_missed_key = None
            self.consecutive_same_key_misses = 0
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            mult, _ = self.multiplier_info

            if prev_heat > 0.05 and new_heat <= 0.01:
                # Extinguished a burning key!
                self.fires_extinguished += 1
                bonus = 100 * mult
                self.score += bonus
                old_hp = self.hp
                self.hp = min(self.MAX_HP, self.hp + self.EXTINGUISH_HEAL)
                healed = self.hp - old_hp
                self.heal_flash_time = now
                if healed >= 0.5:
                    self.event_text = f"EXTINGUISHED '{exp_key}'  +{int(round(healed))} HP  +{bonus}"
                else:
                    self.event_text = f"EXTINGUISHED '{exp_key}'  +{bonus}"
                self.event_col = theme.SUCCESS_FG
                self.event_time = now
            elif prev_heat > 0.05:
                self.score += 20 * mult
            else:
                self.score += 10 * mult
            self.high_score = max(self.high_score, self.score)
        else:
            self.streak = 0
            if exp_key and exp_key == self.last_missed_key:
                self.consecutive_same_key_misses += 1
            else:
                self.last_missed_key = exp_key
                self.consecutive_same_key_misses = 1

            if self.consecutive_same_key_misses >= 2:
                # Escalating penalty for consecutive mistypes on the same key
                dmg = 10.0 + 5.0 * (self.consecutive_same_key_misses - 1)
                self.event_text = f"REPEAT MISS '{exp_key}'  -{int(round(dmg))} HP"
            elif prev_heat >= self.HOT_KEY_THRESH:
                dmg = 10.0
                self.event_text = f"HOT KEY BURN '{exp_key}'  -10 HP"
            else:
                dmg = 4.0
                self.event_text = f"MISS '{exp_key}'  -4 HP"

            self.hp = max(0.0, self.hp - dmg)
            self.event_col = theme.ERROR_FG
            self.event_time = now
            self.damage_flash_time = now

        # Accumulated fire chip damage on every keystroke while active fires exceed stage threshold
        active_fires = self.count_active_fires(session_heat)
        if self.hp > 0.0 and active_fires > fire_thresh:
            self.hp = max(0.0, self.hp - chip_dmg)
            self.damage_flash_time = now
            if is_hit and (now - self.event_time) > 0.35:
                self.event_text = f"OVERHEAT CHIP ({active_fires}/{fire_thresh} FIRES)  -{chip_dmg:g} HP"
                self.event_col = theme.ERROR_FG
                self.event_time = now

        if self.hp <= 0.0:
            self.hp = 0.0
            self.save_score_once()
            return True
        return False


# ═════════════════════════════════════════════════════════════════════════════
# 4. FALLING LETTERS (3-COLUMN SPLIT-HAND LETTER DROP)
# ═════════════════════════════════════════════════════════════════════════════

def _build_hand_column_map():
    """Map every A-Z letter to (hand: 'left'|'right', x_norm in [0.12, 0.88]) from KEYBOARD_LAYOUT."""
    left_centers = {}
    right_centers = {}
    for key_id, (row_idx, col_x, width_u, _lbl) in KEYBOARD_LAYOUT.items():
        if len(key_id) == 1 and key_id.isalpha():
            zone = FINGER_ZONES.get(key_id, "l_index")
            cu = col_x + width_u * 0.5
            if zone.startswith("l_"):
                left_centers[key_id] = cu
            else:
                right_centers[key_id] = cu

    l_min, l_max = min(left_centers.values()), max(left_centers.values())
    r_min, r_max = min(right_centers.values()), max(right_centers.values())
    mapping = {}
    for k, cu in left_centers.items():
        frac = (cu - l_min) / max(0.01, l_max - l_min)
        mapping[k] = ("left", 0.12 + frac * 0.76)
    for k, cu in right_centers.items():
        frac = (cu - r_min) / max(0.01, r_max - r_min)
        mapping[k] = ("right", 0.12 + frac * 0.76)
    return mapping


_HAND_COLUMN_MAP = _build_hand_column_map()


class FallingLetter:
    def __init__(self, char, word_id, char_idx, hand, x_norm, speed):
        self.char = char
        self.word_id = word_id
        self.char_idx = char_idx
        self.hand = hand          # 'left' or 'right'
        self.x_norm = x_norm      # [0.12, 0.88] within its hand column
        self.y_norm = 0.0         # [0.0, 1.0] vertical progress
        self.speed = speed        # progress per second


class FallingLettersGame:
    """3-Column Split-Hand Falling Letters exercise.

    - Left column: left-hand letters dropping in their keyboard column positions.
    - Center column: full-word display (current + upcoming queue) + mini virtual keyboard.
    - Right column: right-hand letters dropping in their keyboard column positions.
    - Ranked: ramping drop speed + bottom danger line + 5 lives + Top 5 score.
    - Endless: custom speed selector (0.5x..2.0x) + no bottom danger line.
    """

    MAX_LIVES = 5
    ENDLESS_SPEEDS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]

    def __init__(self, mode="ranked"):
        self.mode = mode
        self.endless_speed_mult = 1.0
        self.words = []           # [{"id": int, "text": str, "states": [0=pending, 1=hit, 2=miss]}]
        self.next_word_id = 0
        self.display_word_idx = 0
        self.spawn_word_idx = 0
        self.spawn_char_idx = 0

        self.active_drops = []
        self.popups = []

        self.score = 0
        self.high_score = 0
        self.lives = self.MAX_LIVES
        self.level = 1
        self.letters_cleared = 0
        self.words_cleared = 0
        self.streak = 0
        self.best_streak = 0
        self.total_keystrokes = 0
        self.correct_keystrokes = 0

        self.is_paused = False
        self.is_game_over = False
        self.score_saved = False
        self.made_top5 = False
        self.last_update = time.monotonic()
        self.spawn_timer = 0.0
        self.damage_flash_time = 0.0
        self.shake_start_time = 0.0

        self.nav_hitboxes = []
        self.pause_item_rects = []
        self.gameover_button_rects = []

        self.reset(mode=mode)

    @property
    def pause_labels(self):
        if self.mode == "endless":
            return ["Finish & Summary", "Resume", "Restart", "Settings", "Practice Hub", "Main Menu"]
        return ["Resume", "Restart", "Settings", "Practice Hub", "Main Menu"]

    @property
    def accuracy(self):
        if self.total_keystrokes <= 0:
            return 100.0
        return (self.correct_keystrokes / self.total_keystrokes) * 100.0

    def _save_score_once(self):
        if not self.score_saved:
            self.score_saved = True
            self.high_score = max(self.high_score, self.score)
            if self.score > 0:
                self.made_top5 = stats_manager.record_practice_score("falling_letters", self.mode, self.score)

    def finish_now(self):
        self.is_paused = False
        self.is_game_over = True
        self._save_score_once()

    def _push_words(self, count=12):
        for _ in range(count):
            w = random.choice(TOP_200_WORDS)
            self.words.append({
                "id": self.next_word_id,
                "text": w,
                "states": [0] * len(w),
            })
            self.next_word_id += 1

    def reset(self, mode=None, keyboard_view=None):
        if mode is not None:
            self.mode = mode
        self.words = []
        self.next_word_id = 0
        self.display_word_idx = 0
        self.spawn_word_idx = 0
        self.spawn_char_idx = 0
        self.active_drops = []
        self.popups = []

        self.score = 0
        saved = stats_manager.load_practice_scores().get("falling_letters", {}).get(self.mode, [])
        self.high_score = saved[0] if saved else 0
        self.lives = self.MAX_LIVES
        self.level = 1
        self.letters_cleared = 0
        self.words_cleared = 0
        self.streak = 0
        self.best_streak = 0
        self.total_keystrokes = 0
        self.correct_keystrokes = 0

        self.is_paused = False
        self.is_game_over = False
        self.score_saved = False
        self.made_top5 = False
        self.last_update = time.monotonic()
        self.spawn_timer = 0.25
        self.damage_flash_time = 0.0
        self.shake_start_time = 0.0

        self._push_words(16)
        self._spawn_next_letter()
        if keyboard_view is not None:
            keyboard_view.clear_states()
            self.sync_keyboard(keyboard_view)

    def set_endless_speed(self, mult):
        if mult in self.ENDLESS_SPEEDS:
            self.endless_speed_mult = mult
            # Update currently falling letters immediately so speed change feels instant
            spd = self._fall_speed()
            for d in self.active_drops:
                d.speed = spd

    def step_endless_speed(self, delta):
        if self.mode != "endless":
            return
        idx = self.ENDLESS_SPEEDS.index(self.endless_speed_mult) if self.endless_speed_mult in self.ENDLESS_SPEEDS else 2
        new_idx = max(0, min(len(self.ENDLESS_SPEEDS) - 1, idx + delta))
        self.set_endless_speed(self.ENDLESS_SPEEDS[new_idx])

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False
        self.last_update = time.monotonic()

    def _fall_speed(self):
        if self.mode == "endless":
            return 0.145 * self.endless_speed_mult
        return min(0.34, 0.125 + (self.level - 1) * 0.022)

    def _spawn_interval(self):
        if self.mode == "endless":
            return max(0.28, 0.85 / self.endless_speed_mult)
        return max(0.32, 0.92 - (self.level - 1) * 0.065)

    def _spawn_next_letter(self):
        if len(self.active_drops) >= 12:
            return
        if self.spawn_word_idx >= len(self.words) - 6:
            self._push_words(10)

        w_obj = self.words[self.spawn_word_idx]
        ch = w_obj["text"][self.spawn_char_idx]
        hand, x_norm = _HAND_COLUMN_MAP.get(ch.upper(), ("left", 0.5))
        self.active_drops.append(
            FallingLetter(ch, w_obj["id"], self.spawn_char_idx, hand, x_norm, self._fall_speed())
        )

        self.spawn_char_idx += 1
        if self.spawn_char_idx >= len(w_obj["text"]):
            self.spawn_word_idx += 1
            self.spawn_char_idx = 0

    def _resolve_word_char(self, word_id, char_idx, state_val):
        """Mark a letter in the middle-column word display as hit (1) or missed (2) and advance word when done."""
        for i in range(self.display_word_idx, min(len(self.words), self.display_word_idx + 8)):
            w_obj = self.words[i]
            if w_obj["id"] == word_id:
                if 0 <= char_idx < len(w_obj["states"]):
                    w_obj["states"][char_idx] = state_val
                break
        while self.display_word_idx < len(self.words):
            st = self.words[self.display_word_idx]["states"]
            if all(s != 0 for s in st):
                if all(s == 1 for s in st):
                    self.words_cleared += 1
                self.display_word_idx += 1
            else:
                break

    def sync_keyboard(self, keyboard_view):
        if self.is_game_over or not self.active_drops:
            keyboard_view.set_target_key(None)
        else:
            keyboard_view.set_target_key(self.active_drops[0].char)

    def update(self, keyboard_view=None):
        now = time.monotonic()
        dt = min(0.08, max(0.0, now - self.last_update))
        self.last_update = now

        if self.is_paused or self.is_game_over:
            if keyboard_view is not None:
                self.sync_keyboard(keyboard_view)
            return

        self.popups = [p for p in self.popups if (now - p.created_at) < 0.65]

        reached_bottom = []
        for d in self.active_drops:
            d.y_norm += d.speed * dt
            if d.y_norm >= 1.0:
                reached_bottom.append(d)

        for d in reached_bottom:
            self.active_drops.remove(d)
            self._resolve_word_char(d.word_id, d.char_idx, 2)
            self.streak = 0
            if self.mode == "ranked":
                self.lives = max(0, self.lives - 1)
                self.damage_flash_time = now
                self.shake_start_time = now
                if self.lives <= 0:
                    self.is_game_over = True
                    self._save_score_once()
                    if keyboard_view is not None:
                        self.sync_keyboard(keyboard_view)
                    return

        self.spawn_timer -= dt
        if self.spawn_timer <= 0.0 or not self.active_drops:
            self._spawn_next_letter()
            self.spawn_timer = self._spawn_interval()

        if keyboard_view is not None:
            self.sync_keyboard(keyboard_view)

    def process_key(self, char_str, keyboard_view=None):
        if self.is_paused or self.is_game_over:
            return
        if len(char_str) != 1 or ord(char_str) < 32:
            return

        now = time.monotonic()
        self.total_keystrokes += 1
        ch = char_str.lower()

        if not self.active_drops:
            return

        target = self.active_drops[0]
        if ch == target.char.lower():
            self.correct_keystrokes += 1
            self.letters_cleared += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self.level = 1 + (self.letters_cleared // 20)

            pts = 10 * self.level + min(40, self.streak)
            self.score += pts
            self.high_score = max(self.high_score, self.score)
            self.popups.append(ScorePopup(f"+{pts}", target.x_norm, target.y_norm, now))
            self.popups[-1].hand = target.hand

            self.active_drops.pop(0)
            self._resolve_word_char(target.word_id, target.char_idx, 1)
            if not self.active_drops:
                self._spawn_next_letter()
                self.spawn_timer = self._spawn_interval()

            if keyboard_view is not None:
                keyboard_view.set_key_state(char_str, "correct")
                self.sync_keyboard(keyboard_view)
        else:
            self.streak = 0
            self.shake_start_time = now
            if keyboard_view is not None:
                keyboard_view.set_key_state(char_str, "wrong")

    def draw(self, screen, font_mgr, keyboard_view, pause_open=False,
             pause_selected_idx=0, gameover_selected_idx=0, mouse_pos=(0, 0)):
        sw, sh = screen.get_size()
        now = time.monotonic()
        self.nav_hitboxes = []
        self.pause_item_rects = []
        self.gameover_button_rects = []

        screen.fill(theme.BG_TYPING)

        shake_x = 0
        if self.shake_start_time > 0.0:
            se = now - self.shake_start_time
            if se < 0.14:
                shake_x = int(round(math.sin(se * 95.0) * 4.5 * (1.0 - se / 0.14)))

        # ── Top HUD Bar ──────────────────────────────────────────────────────
        hud_rect = pygame.Rect(32, 18, sw - 64, 52)
        pygame.draw.rect(screen, theme.SURFACE_CARD, hud_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, hud_rect, width=1, border_radius=theme.RADIUS_MD)

        title_s = font_mgr.font_label_bold.render("FALLING LETTERS", True, theme.ACCENT_GOLD)
        screen.blit(title_s, title_s.get_rect(midleft=(hud_rect.x + 16, hud_rect.centery)))

        # Center stats
        if self.mode == "ranked":
            stats_items = [
                ("SCORE", str(self.score), theme.ACCENT_GOLD),
                ("LEVEL", str(self.level), theme.TEXT_PRIMARY),
                ("STREAK", str(self.streak), theme.TEXT_PRIMARY),
                ("ACC", f"{int(round(self.accuracy))}%", theme.TEXT_SECONDARY),
            ]
            sx = hud_rect.centerx - 185
            for lbl, val, col in stats_items:
                l_s = font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
                v_s = font_mgr.font_nav_bold.render(val, True, col)
                screen.blit(l_s, (sx, hud_rect.y + 8))
                screen.blit(v_s, (sx, hud_rect.y + 24))
                sx += 94

            # Right: Lives
            lives_lbl = font_mgr.font_small.render(f"LIVES {self.lives}/{self.MAX_LIVES}", True, theme.TEXT_SECONDARY)
            screen.blit(lives_lbl, lives_lbl.get_rect(midright=(hud_rect.right - 16, hud_rect.y + 15)))
            pip_right = hud_rect.right - 16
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
        else:
            # Endless: Score + Acc + Custom Speed pills + Finish pill
            stats_items = [
                ("SCORE", str(self.score), theme.ACCENT_GOLD),
                ("ACC", f"{int(round(self.accuracy))}%", theme.TEXT_SECONDARY),
            ]
            sx = hud_rect.x + 195
            for lbl, val, col in stats_items:
                l_s = font_mgr.font_small.render(lbl, True, theme.TEXT_MUTED)
                v_s = font_mgr.font_nav_bold.render(val, True, col)
                screen.blit(l_s, (sx, hud_rect.y + 8))
                screen.blit(v_s, (sx, hud_rect.y + 24))
                sx += 82

            # Finish pill on far right
            fin_s = font_mgr.font_nav_bold.render("finish", True, theme.SUCCESS_FG)
            fin_r = pygame.Rect(hud_rect.right - fin_s.get_width() - 30, hud_rect.centery - 13, fin_s.get_width() + 18, 26)
            self.nav_hitboxes.append((fin_r, "finish", True))
            pygame.draw.rect(
                screen,
                theme.SURFACE_PILL_HOVER if fin_r.collidepoint(mouse_pos) else theme.SURFACE_PILL_ACTIVE,
                fin_r, border_radius=6,
            )
            screen.blit(fin_s, fin_s.get_rect(center=fin_r.center))

            # Custom speed pills right next to finish
            px = fin_r.x - 12
            for spd in reversed(self.ENDLESS_SPEEDS):
                is_act = (self.endless_speed_mult == spd)
                txt = f"{spd:g}x"
                s = (font_mgr.font_small if not is_act else font_mgr.font_nav_bold).render(
                    txt, True, theme.ACCENT_GOLD if is_act else theme.TEXT_MUTED
                )
                r = pygame.Rect(px - s.get_width() - 12, hud_rect.centery - 13, s.get_width() + 12, 26)
                self.nav_hitboxes.append((r, "speed", spd))
                if is_act:
                    pygame.draw.rect(screen, theme.SURFACE_PILL_ACTIVE, r, border_radius=6)
                    pygame.draw.rect(screen, theme.BORDER_ACCENT, r, width=1, border_radius=6)
                elif r.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, theme.SURFACE_PILL_HOVER, r, border_radius=6)
                screen.blit(s, s.get_rect(center=r.center))
                px = r.x - 4
            sp_lbl = font_mgr.font_small.render("SPEED", True, theme.TEXT_MUTED)
            screen.blit(sp_lbl, sp_lbl.get_rect(midright=(px - 6, hud_rect.centery)))

        # ── 3-Column Arena: Left Hand | Center Word + Mini KB | Right Hand ──
        arena_top = 84
        arena_h = max(360, sh - arena_top - 42)
        total_w = sw - 64
        col_gap = 14
        mid_w = min(460, max(320, int(total_w * 0.36)))
        side_w = (total_w - mid_w - col_gap * 2) // 2

        left_rect = pygame.Rect(32 + shake_x, arena_top, side_w, arena_h)
        mid_rect = pygame.Rect(left_rect.right + col_gap, arena_top, mid_w, arena_h)
        right_rect = pygame.Rect(mid_rect.right + col_gap, arena_top, total_w - side_w - mid_w - col_gap * 2, arena_h)

        # Draw Left & Right Falling Columns
        flash_u = max(0.0, 1.0 - (now - self.damage_flash_time) / 0.35) if self.damage_flash_time > 0 else 0.0
        floor_y = left_rect.bottom - 26
        usable_top = left_rect.y + 34
        usable_h = max(120, (floor_y - 24) - usable_top)

        for hand_name, col_rect, hdr_txt, guides in (
            ("left", left_rect, "LEFT HAND", ["Q A Z", "W S X", "E D C", "R F V", "T G B"]),
            ("right", right_rect, "RIGHT HAND", ["Y H N", "U J M", "I K", "O L", "P"]),
        ):
            pygame.draw.rect(screen, theme.BG_CANVAS, col_rect, border_radius=theme.RADIUS_LG)
            pygame.draw.rect(screen, theme.BORDER_SUBTLE, col_rect, width=1, border_radius=theme.RADIUS_LG)

            # Column header + subtle vertical lane guides
            h_s = font_mgr.font_small.render(hdr_txt, True, theme.TEXT_MUTED)
            screen.blit(h_s, h_s.get_rect(center=(col_rect.centerx, col_rect.y + 15)))
            n_g = len(guides)
            for gi, glbl in enumerate(guides):
                gx = col_rect.x + int(col_rect.w * (0.12 + (gi / max(1, n_g - 1)) * 0.76))
                pygame.draw.line(screen, theme.SURFACE_CARD, (gx, col_rect.y + 28), (gx, floor_y - 4), 1)

            if self.mode == "ranked":
                f_col = theme.ERROR_FG if flash_u > 0.1 else theme.BORDER_ERROR
                pygame.draw.line(screen, f_col, (col_rect.x + 12, floor_y), (col_rect.right - 12, floor_y), 3 if flash_u > 0.1 else 2)
                fl_s = font_mgr.font_small.render("DANGER LINE", True, theme.ERROR_FG if flash_u > 0.1 else theme.TEXT_DIM)
                screen.blit(fl_s, fl_s.get_rect(center=(col_rect.centerx, floor_y + 13)))

        # Draw Falling Letters (FIFO order; index 0 is active target!)
        tile_sz = 44
        for idx, d in enumerate(self.active_drops):
            col_rect = left_rect if d.hand == "left" else right_rect
            is_next = (idx == 0)
            is_danger = (self.mode == "ranked" and d.y_norm >= 0.72)

            cx = col_rect.x + int(d.x_norm * col_rect.w)
            cy = usable_top + int(d.y_norm * usable_h)
            cx = max(col_rect.x + tile_sz // 2 + 8, min(col_rect.right - tile_sz // 2 - 8, cx))
            tile = pygame.Rect(cx - tile_sz // 2, cy - tile_sz // 2, tile_sz, tile_sz)

            bg_c = theme.SURFACE_PILL_ACTIVE if is_next else theme.SURFACE_CARD
            bdr_c = theme.ACCENT_GOLD if is_next else (theme.ERROR_FG if is_danger else theme.BORDER_SUBTLE)
            bdr_w = 2 if (is_next or is_danger) else 1

            pygame.draw.rect(screen, bg_c, tile, border_radius=8)
            pygame.draw.rect(screen, bdr_c, tile, width=bdr_w, border_radius=8)

            # Active target caret indicator on top of next letter (non-color cue)
            if is_next:
                pygame.draw.polygon(
                    screen, theme.ACCENT_GOLD,
                    [(tile.centerx - 5, tile.y - 7), (tile.centerx + 5, tile.y - 7), (tile.centerx, tile.y - 1)],
                )

            ch_s = font_mgr.font_heading.render(
                d.char.upper(), True, theme.ACCENT_GOLD_SOFT if is_next else theme.TEXT_PRIMARY
            )
            screen.blit(ch_s, ch_s.get_rect(center=tile.center))

        # Floating popups in their hand column
        for p in self.popups:
            age = (now - p.created_at) / 0.65
            col_rect = left_rect if getattr(p, "hand", "left") == "left" else right_rect
            px = col_rect.x + int(p.x_norm * col_rect.w)
            py = usable_top + int(p.y_norm * usable_h) - int(age * 24)
            ps = font_mgr.font_nav_bold.render(p.text, True, theme.SUCCESS_FG)
            ps.set_alpha(max(0, int(255 * (1.0 - age))))
            screen.blit(ps, ps.get_rect(center=(px, py)))

        # ── Center Column: Full Words Display + Mini Visual Keyboard ─────────
        pygame.draw.rect(screen, theme.SURFACE_CARD, mid_rect, border_radius=theme.RADIUS_LG)
        pygame.draw.rect(screen, theme.BORDER_SUBTLE, mid_rect, width=1, border_radius=theme.RADIUS_LG)

        # Compute divider above Mini Keyboard first so we can vertically center the words block
        kb_top = mid_rect.bottom - 205
        words_area_bottom = kb_top - 8
        upcoming_count = sum(1 for i in range(1, 5) if self.display_word_idx + i < len(self.words))
        # Block layout: word_hdr(18) + gap(10) + curr_word(46) + gap(20) + up_hdr(18) + gap(10) + upcoming_rows
        words_block_h = 18 + 10 + 46 + 20 + 18 + 10 + upcoming_count * 26
        words_top_y = max(mid_rect.y + 12, mid_rect.y + (words_area_bottom - mid_rect.y - words_block_h) // 2)

        # Top section: Active Word + Upcoming Queue (vertically centered)
        word_hdr = font_mgr.font_small.render("CURRENT WORD", True, theme.TEXT_MUTED)
        screen.blit(word_hdr, word_hdr.get_rect(center=(mid_rect.centerx, words_top_y + 9)))

        next_drop = self.active_drops[0] if self.active_drops else None
        wy = words_top_y + 28
        if self.display_word_idx < len(self.words):
            curr_w = self.words[self.display_word_idx]
            w_font = font_mgr.font_timer
            total_tw = w_font.size(curr_w["text"])[0]
            wx = mid_rect.centerx - total_tw // 2
            for ci, ch in enumerate(curr_w["text"]):
                st = curr_w["states"][ci]
                is_active_ch = (
                    next_drop is not None
                    and next_drop.word_id == curr_w["id"]
                    and next_drop.char_idx == ci
                )
                if st == 1:
                    col = theme.SUCCESS_FG
                elif st == 2:
                    col = theme.ERROR_FG
                elif is_active_ch:
                    col = theme.ACCENT_GOLD
                else:
                    col = theme.TEXT_PRIMARY
                cs = w_font.render(ch, True, col)
                screen.blit(cs, (wx, wy))
                if is_active_ch:
                    pygame.draw.line(
                        screen, theme.ACCENT_GOLD,
                        (wx, wy + cs.get_height() + 2), (wx + cs.get_width(), wy + cs.get_height() + 2), 3,
                    )
                wx += cs.get_width()

        # Upcoming words list
        up_hdr_y = wy + 46 + 20 + 9
        up_hdr = font_mgr.font_small.render("UPCOMING", True, theme.TEXT_MUTED)
        screen.blit(up_hdr, up_hdr.get_rect(center=(mid_rect.centerx, up_hdr_y)))
        uy = up_hdr_y + 9 + 10 + 13
        for i in range(1, 5):
            if self.display_word_idx + i < len(self.words):
                uw = self.words[self.display_word_idx + i]["text"]
                col = theme.TEXT_SECONDARY if i == 1 else theme.TEXT_MUTED
                us = (font_mgr.font_label_bold if i == 1 else font_mgr.font_label).render(uw, True, col)
                screen.blit(us, us.get_rect(center=(mid_rect.centerx, uy)))
                uy += 26

        # Divider above Mini Keyboard
        pygame.draw.line(screen, theme.BORDER_SUBTLE, (mid_rect.x + 16, kb_top - 8), (mid_rect.right - 16, kb_top - 8), 1)

        # Mini Visual Keyboard inside bottom of middle column
        if keyboard_view is not None:
            prev_heat = keyboard_view.show_live_heatmap
            prev_bars = keyboard_view.show_heat_bars
            keyboard_view.show_live_heatmap = False
            keyboard_view.show_heat_bars = False
            keyboard_view.screen = screen
            kb_h = max(120, mid_rect.bottom - kb_top - 10)
            keyboard_view.draw(
                area_x=mid_rect.x + 10,
                area_y=kb_top,
                area_w=mid_rect.w - 20,
                area_h=kb_h,
                align="center",
            )
            keyboard_view.show_live_heatmap = prev_heat
            keyboard_view.show_heat_bars = prev_bars

        footer = (
            "type falling letters in order   ·   [ / ] speed   ·   tab restart   ·   esc pause"
            if self.mode == "endless"
            else "type falling letters in order before the danger line   ·   tab restart   ·   esc pause"
        )
        f_surf = font_mgr.font_small.render(footer, True, theme.TEXT_MUTED)
        screen.blit(f_surf, f_surf.get_rect(center=(sw // 2, sh - 20)))

        # ── Overlays ─────────────────────────────────────────────────────────
        if self.is_game_over:
            res_title = "FALLING LETTERS  —  SUMMARY" if self.mode == "endless" else "FALLING LETTERS  —  GAME OVER"
            extra = f"Best Streak: {self.best_streak}   ·   Best ({self.mode.title()}): {self.high_score}"
            if self.made_top5:
                extra += "   ·   ★ NEW TOP 5!"
            self.gameover_button_rects = _draw_game_results_overlay(
                screen, font_mgr,
                title=res_title,
                tiles=[
                    ("SCORE", str(self.score), theme.ACCENT_GOLD),
                    ("LEVEL", str(self.level), theme.TEXT_PRIMARY),
                    ("LETTERS", str(self.letters_cleared), theme.TEXT_PRIMARY),
                    ("ACC", f"{int(round(self.accuracy))}%", theme.TEXT_SECONDARY),
                ],
                extra_line=extra,
                selected_idx=gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif pause_open:
            self.pause_item_rects = _draw_simple_game_pause(
                screen, font_mgr, f"FALLING LETTERS ({self.mode.upper()})  —  PAUSED",
                self.pause_labels,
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

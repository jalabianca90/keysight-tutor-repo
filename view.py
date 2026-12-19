import os
import pygame
from layout import (
    KEYBOARD_LAYOUT,
    TOTAL_ROW_UNITS,
    FINGER_ZONES,
    FINGER_ZONE_COLORS,
    FINGER_ZONE_LEGEND,
    FINGER_ZONE_COLORS_LIGHT,
    FINGER_ZONE_LEGEND_LIGHT,
    resolve_target_keys,
)
import theme

BOLD_FONT_PATH = "JetBrainsMono-Bold.ttf"
REGULAR_FONT_PATH = "JetBrainsMono-Regular.ttf"


class KeyboardView:
    def __init__(self, screen):
        self.screen = screen
        self.key_states = {k: 'default' for k in KEYBOARD_LAYOUT}
        self.held_keys = set()
        self.release_timers = {k: 0 for k in KEYBOARD_LAYOUT}
        self.flash_release_ms = 280        # fade-out duration after KEYUP for correct (green)
        self.other_flash_release_ms = 0    # fade-out duration after KEYUP for wrong/pressed (red/blue)
        self.target_keys = set()
        self.show_finger_zones = True
        self.show_live_heatmap = False
        self.show_heat_bars = False
        self.session_heat = {}  # {key_id: float in [0.0, 1.0]} for real-time Practice heatmap
        self._font_cache = {}
        self.legend_font = self._load_font(REGULAR_FONT_PATH, 12)

    def _load_font(self, path, size):
        if os.path.exists(path):
            return pygame.font.Font(path, size)
        return pygame.font.SysFont("monospace", size, bold=(path == BOLD_FONT_PATH))

    def _get_key_font(self, size):
        if size not in self._font_cache:
            self._font_cache[size] = self._load_font(BOLD_FONT_PATH, size)
        return self._font_cache[size]

    def _resolve_key_id(self, key):
        if key in self.key_states:
            return key
        resolved = resolve_target_keys(key)
        if resolved and resolved[0] in self.key_states:
            return resolved[0]
        return None

    def set_target_key(self, char):
        """Highlight the expected keycap (and opposite Shift key if uppercase/shifted)."""
        if char is None:
            self.target_keys = set()
        else:
            self.target_keys = set(resolve_target_keys(char))

    def set_key_state(self, key, state):
        """Mark a key as pressed/held with the given feedback state."""
        key_id = self._resolve_key_id(key)
        if key_id is not None:
            self.key_states[key_id] = state
            self.held_keys.add(key_id)
            self.release_timers[key_id] = 0

    def release_key(self, key):
        """Mark a key as physically released (KEYUP) so its fade-out envelope begins."""
        key_id = self._resolve_key_id(key)
        if key_id is not None and key_id in self.held_keys:
            self.held_keys.discard(key_id)
            self.release_timers[key_id] = pygame.time.get_ticks()

    def record_key_heat(self, char, is_correct):
        """Update real-time session heat for the expected keycap (heats up on miss, cools down on hit)."""
        resolved = resolve_target_keys(char)
        if not resolved:
            return
        base = resolved[0]
        if base not in self.key_states:
            return
        curr = self.session_heat.get(base, 0.0)
        if is_correct:
            self.session_heat[base] = max(0.0, curr - 0.25)
        else:
            self.session_heat[base] = min(1.0, curr + 0.40)

    def get_key_heat(self, char):
        """Return current session heat [0.0, 1.0] for the given character."""
        resolved = resolve_target_keys(char)
        if not resolved:
            return 0.0
        return self.session_heat.get(resolved[0], 0.0)

    def clear_states(self):
        self.key_states = {k: 'default' for k in KEYBOARD_LAYOUT}
        self.held_keys.clear()
        self.release_timers = {k: 0 for k in KEYBOARD_LAYOUT}
        self.session_heat = {}

    def update_states(self):
        """Decay released keys once their release fade-out finishes."""
        now = pygame.time.get_ticks()
        for key_id, state in self.key_states.items():
            if state == 'default' or key_id in self.held_keys:
                continue
            rel_start = self.release_timers.get(key_id, 0)
            if rel_start == 0:
                continue
            fade_ms = self.flash_release_ms if state == 'correct' else self.other_flash_release_ms
            if (now - rel_start) >= fade_ms:
                self.key_states[key_id] = 'default'
                self.release_timers[key_id] = 0

    def _flash_blend(self, key_id, state, now):
        """Return [0.0, 1.0] intensity: 1.0 while held, eased release fade after KEYUP."""
        if key_id in self.held_keys:
            return 1.0
        rel_start = self.release_timers.get(key_id, 0)
        if rel_start == 0:
            return 0.0
        fade_ms = self.flash_release_ms if state == 'correct' else self.other_flash_release_ms
        if fade_ms <= 0:
            return 0.0
        u = (now - rel_start) / float(fade_ms)
        if u >= 1.0:
            return 0.0
        return (1.0 - u) ** 2

    def _heat_border_style(self, heat):
        """Return (border_width, border_color) scaling thickness and brightness with heat."""
        heat = max(0.0, min(1.0, heat))
        border_w = 1 + int(round(heat * 4))  # 1px -> 5px
        if theme.IS_LIGHT:
            if heat < 0.5:
                border_col = self._lerp_color((176, 138, 60), (212, 118, 22), heat / 0.5)
            else:
                border_col = self._lerp_color((212, 118, 22), (204, 42, 54), (heat - 0.5) / 0.5)
        else:
            if heat < 0.5:
                border_col = self._lerp_color((140, 128, 102), (242, 200, 110), heat / 0.5)
            else:
                border_col = self._lerp_color((242, 200, 110), (255, 178, 168), (heat - 0.5) / 0.5)
        return border_w, border_col

    def _lerp_color(self, c1, c2, t):
        t = max(0.0, min(1.0, t))
        return (
            int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t),
        )

    def _heatmap_color(self, count, max_count):
        if theme.IS_LIGHT:
            if count <= 0 or max_count <= 0:
                return (226, 238, 230)
            ratio = count / float(max_count)
            if ratio < 0.5:
                return self._lerp_color((188, 222, 194), (246, 206, 112), ratio / 0.5)
            return self._lerp_color((246, 206, 112), (226, 108, 116), (ratio - 0.5) / 0.5)
        if count <= 0 or max_count <= 0:
            return (40, 52, 46)
        ratio = count / float(max_count)
        if ratio < 0.5:
            return self._lerp_color((64, 92, 56), (176, 134, 34), ratio / 0.5)
        return self._lerp_color((176, 134, 34), (206, 66, 76), (ratio - 0.5) / 0.5)

    def compute_deck_rect(self, area_x=None, area_y=None, area_w=None, area_h=None, is_heatmap=False, align="center"):
        """Compute exact keyboard deck geometry without drawing."""
        sw, sh = self.screen.get_size()
        base_x = area_x if area_x is not None else int(sw * 0.08)
        base_y = area_y if area_y is not None else int(sh * 0.52)
        base_w = area_w if area_w is not None else int(sw * 0.84)
        base_h = area_h if area_h is not None else int(sh * 0.40)

        show_legend = is_heatmap or self.show_finger_zones or self.show_live_heatmap
        legend_reserve = 28 if show_legend else 0
        usable_h = max(120, base_h - legend_reserve)
        num_rows = 5
        gap = 6

        unit_w = (base_w - gap) / TOTAL_ROW_UNITS
        unit_h = (usable_h - gap) / num_rows
        key_unit_h = min(unit_h, unit_w * 0.92)
        key_unit_w = min(unit_w, key_unit_h * 1.18)

        board_w = key_unit_w * TOTAL_ROW_UNITS
        board_h = key_unit_h * num_rows
        origin_x = base_x + (base_w - board_w) / 2.0
        if align == "bottom":
            origin_y = base_y + max(0.0, usable_h - board_h - 10)
        elif align == "top":
            origin_y = base_y + 10
        else:
            origin_y = base_y + (usable_h - board_h) / 2.0

        deck_rect = pygame.Rect(
            int(origin_x - 10),
            int(origin_y - 10),
            int(board_w + 20),
            int(board_h + 20),
        )
        return origin_x, origin_y, board_w, board_h, deck_rect, key_unit_w, key_unit_h, gap

    def draw(self, area_x=None, area_y=None, area_w=None, area_h=None, heatmap_counts=None, miss_pulse=None, align="center"):
        is_heatmap = heatmap_counts is not None
        if not is_heatmap:
            self.update_states()

        max_err = max(
            (v for k, v in (heatmap_counts or {}).items() if len(k) == 1),
            default=0,
        )

        origin_x, origin_y, board_w, board_h, deck_rect, key_unit_w, key_unit_h, gap = self.compute_deck_rect(
            area_x=area_x,
            area_y=area_y,
            area_w=area_w,
            area_h=area_h,
            is_heatmap=is_heatmap,
            align=align,
        )
        pygame.draw.rect(self.screen, theme.SURFACE_PILL, deck_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, deck_rect, width=1, border_radius=theme.RADIUS_MD)

        font_size = max(12, min(19, int(key_unit_h * 0.30)))
        key_font = self._get_key_font(font_size)
        mod_font = self._get_key_font(max(11, font_size - 3))
        now_ticks = pygame.time.get_ticks()

        for key_id, (row_idx, col_x, width_u, label) in KEYBOARD_LAYOUT.items():
            x = int(origin_x + col_x * key_unit_w + gap / 2)
            y = int(origin_y + row_idx * key_unit_h + gap / 2)
            w = max(22, int(width_u * key_unit_w - gap))
            h = max(22, int(key_unit_h - gap))

            state = self.key_states.get(key_id, 'default')
            is_held = (not is_heatmap) and (key_id in self.held_keys)
            is_target = (not is_heatmap) and (key_id in self.target_keys)
            err_cnt = 0
            border_w = 1
            heat_val = self.session_heat.get(key_id, 0.0) if (self.show_live_heatmap and not is_heatmap and len(key_id) == 1) else 0.0

            zone_palette = FINGER_ZONE_COLORS_LIGHT if theme.IS_LIGHT else FINGER_ZONE_COLORS
            if self.show_finger_zones:
                zone = FINGER_ZONES.get(key_id, 'thumb')
                rest_color = zone_palette.get(zone, theme.SURFACE_KEYCAP)
            else:
                rest_color = theme.SURFACE_KEYCAP
            rest_text = theme.TEXT_PRIMARY if len(label) == 1 else theme.TEXT_SECONDARY

            flash_colors = {
                'correct': theme.SUCCESS_FG,
                'wrong': theme.ERROR_FG,
                'pressed': theme.KEY_PRESSED,
            }

            if is_heatmap:
                if len(key_id) == 1:
                    err_cnt = heatmap_counts.get(key_id.upper(), 0)
                    color = self._heatmap_color(err_cnt, max_err)
                    border_color = theme.BORDER_HOVER if err_cnt > 0 else theme.BORDER_SUBTLE
                    if max_err > 0 and err_cnt > 0:
                        border_w = 1 + int(round((err_cnt / float(max_err)) * 3))
                    text_color = theme.TEXT_PRIMARY
                else:
                    color = theme.SURFACE_KEYCAP
                    border_color = theme.BORDER_SUBTLE
                    text_color = theme.TEXT_MUTED
            elif state in ('correct', 'wrong', 'pressed'):
                blend = self._flash_blend(key_id, state, now_ticks)
                base_bg = theme.ACCENT_GOLD if is_target else rest_color
                base_txt = theme.TEXT_ON_ACCENT if is_target else rest_text
                flash_fg = theme.TEXT_ON_ACCENT if (state == 'correct' or theme.IS_LIGHT) else theme.TEXT_PRIMARY
                state_col = flash_colors[state]
                color = self._lerp_color(base_bg, state_col, blend)
                text_color = self._lerp_color(base_txt, flash_fg, blend)
                border_color = self._lerp_color(theme.BORDER_SUBTLE, state_col, blend)
            elif is_target:
                color = theme.ACCENT_GOLD
                text_color = theme.TEXT_ON_ACCENT
                border_color = theme.ACCENT_GOLD_SOFT
                border_w = 2
            else:
                color = rest_color
                text_color = rest_text
                border_color = theme.BORDER_SUBTLE

            # Growing, brightening problem-key border on top (non-color-only indicator)
            if heat_val > 0.05:
                hb_w, hb_col = self._heat_border_style(heat_val)
                border_w = max(border_w, hb_w)
                border_color = hb_col

            # Built-in 2px tactile press depth sustained while key is physically held
            dip_y = 2 if is_held else 0
            rect = pygame.Rect(x, y + dip_y, w, h)
            pygame.draw.rect(self.screen, color, rect, border_radius=7)
            pygame.draw.rect(self.screen, border_color, rect, width=border_w, border_radius=7)

            # Expanding red pulse ring around the target keycap synced with the missed letter above
            if (not is_heatmap) and miss_pulse is not None and is_target:
                expand = int(round(miss_pulse * 5))
                pulse_rect = rect.inflate(expand * 2, expand * 2)
                pulse_w = 1 + int(round(miss_pulse * 3))  # 1px -> 4px breathing
                pygame.draw.rect(self.screen, theme.ERROR_FG, pulse_rect, width=pulse_w, border_radius=9)

            # Optional proportional heat gauge bar inside the top edge of hot keys
            if self.show_heat_bars and heat_val > 0.05:
                bar_max_w = max(8, w - 16)
                bar_fill_w = max(4, int(round(bar_max_w * heat_val)))
                bar_rect = pygame.Rect(rect.left + 8, rect.top + border_w + 3, bar_fill_w, 3)
                pygame.draw.rect(self.screen, border_color, bar_rect, border_radius=1)

            # Subtle homing bars on F and J keys
            if (not is_heatmap) and key_id in ('F', 'J'):
                bar_w = max(10, int(w * 0.28))
                bar_rect = pygame.Rect(rect.centerx - bar_w // 2, rect.bottom - 7, bar_w, 2)
                bar_col = theme.TEXT_ON_ACCENT if is_target else theme.TEXT_MUTED
                pygame.draw.rect(self.screen, bar_col, bar_rect, border_radius=1)

            use_font = key_font if len(label) == 1 else mod_font
            text_surf = use_font.render(label, True, text_color)
            if is_heatmap and err_cnt > 0:
                self.screen.blit(text_surf, text_surf.get_rect(center=(rect.centerx, rect.centery - 6)))
                cnt_col = theme.TEXT_PRIMARY if theme.IS_LIGHT else (245, 240, 232)
                cnt_surf = self.legend_font.render(str(err_cnt), True, cnt_col)
                self.screen.blit(cnt_surf, cnt_surf.get_rect(center=(rect.centerx, rect.bottom - 10)))
            else:
                self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))

        if is_heatmap:
            self._draw_heatmap_legend(int(origin_x + board_w / 2), int(deck_rect.bottom + 14), max_err)
        elif self.show_live_heatmap:
            self._draw_live_heatmap_legend(int(origin_x + board_w / 2), int(deck_rect.bottom + 14))
        elif self.show_finger_zones:
            self._draw_finger_legend(int(origin_x + board_w / 2), int(deck_rect.bottom + 14))

    def _draw_live_heatmap_legend(self, center_x, center_y):
        warm_col = (212, 118, 22) if theme.IS_LIGHT else (242, 200, 110)
        hot_col = (204, 42, 54) if theme.IS_LIGHT else (255, 178, 168)
        samples = [
            ("Normal", 1, theme.BORDER_SUBTLE),
            ("Warm",   3, warm_col),
            ("Hot",    5, hot_col),
        ]
        gap = 20
        items = []
        total_w = 0
        for name, bw, bcol in samples:
            t_surf = self.legend_font.render(name, True, theme.TEXT_MUTED)
            item_w = 18 + 6 + t_surf.get_width()
            items.append((name, bw, bcol, t_surf, item_w))
            total_w += item_w
        total_w += gap * (len(items) - 1)

        x = center_x - total_w // 2
        for _, bw, bcol, t_surf, item_w in items:
            swatch = pygame.Rect(x, center_y - 7, 18, 14)
            pygame.draw.rect(self.screen, theme.SURFACE_KEYCAP, swatch, border_radius=3)
            pygame.draw.rect(self.screen, bcol, swatch, width=bw, border_radius=3)
            self.screen.blit(t_surf, t_surf.get_rect(midleft=(swatch.right + 6, center_y)))
            x += item_w + gap

    def _draw_heatmap_legend(self, center_x, center_y, max_err):
        if theme.IS_LIGHT:
            swatches = [
                ("0 errors", (226, 238, 230)),
                ("Low", (188, 222, 194)),
                ("Medium", (246, 206, 112)),
                (f"High ({max_err}x)" if max_err > 0 else "High", (226, 108, 116)),
            ]
        else:
            swatches = [
                ("0 errors", (40, 52, 46)),
                ("Low", (64, 92, 56)),
                ("Medium", (176, 134, 34)),
                (f"High ({max_err}x)" if max_err > 0 else "High", (206, 66, 76)),
            ]
        gap = 18
        items = []
        total_w = 0
        for name, color in swatches:
            t_surf = self.legend_font.render(name, True, theme.TEXT_MUTED)
            item_w = 12 + 6 + t_surf.get_width()
            items.append((name, color, t_surf, item_w))
            total_w += item_w
        total_w += gap * (len(items) - 1)

        x = center_x - total_w // 2
        for _, color, t_surf, item_w in items:
            swatch = pygame.Rect(x, center_y - 5, 12, 10)
            pygame.draw.rect(self.screen, color, swatch, border_radius=3)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, swatch, width=1, border_radius=3)
            self.screen.blit(t_surf, t_surf.get_rect(midleft=(swatch.right + 6, center_y)))
            x += item_w + gap

    def _draw_finger_legend(self, center_x, center_y):
        gap = 16
        items = []
        total_w = 0
        legend = FINGER_ZONE_LEGEND_LIGHT if theme.IS_LIGHT else FINGER_ZONE_LEGEND
        for name, color in legend:
            t_surf = self.legend_font.render(name, True, theme.TEXT_MUTED)
            item_w = 10 + 6 + t_surf.get_width()
            items.append((name, color, t_surf, item_w))
            total_w += item_w
        total_w += gap * (len(items) - 1)

        x = center_x - total_w // 2
        for _, color, t_surf, item_w in items:
            swatch = pygame.Rect(x, center_y - 5, 10, 10)
            pygame.draw.rect(self.screen, color, swatch, border_radius=3)
            pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, swatch, width=1, border_radius=3)
            self.screen.blit(t_surf, t_surf.get_rect(midleft=(swatch.right + 6, center_y)))
            x += item_w + gap

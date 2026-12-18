import os
import pygame
from layout import (
    KEYBOARD_LAYOUT,
    TOTAL_ROW_UNITS,
    FINGER_ZONES,
    FINGER_ZONE_COLORS,
    FINGER_ZONE_LEGEND,
    resolve_target_keys,
)
import theme

COLORS = {
    'bg': theme.BG_TYPING,
    'key_default': theme.SURFACE_KEYCAP,
    'key_target': theme.ACCENT_GOLD,
    'key_pressed': (100, 160, 240),
    'key_correct': theme.SUCCESS_FG,
    'key_wrong': theme.ERROR_FG,
    'text_white': theme.TEXT_PRIMARY,
    'text_dark': theme.TEXT_ON_ACCENT,
}

BOLD_FONT_PATH = "JetBrainsMono-Bold.ttf"
REGULAR_FONT_PATH = "JetBrainsMono-Regular.ttf"


class KeyboardView:
    def __init__(self, screen):
        self.screen = screen
        self.key_states = {k: 'default' for k in KEYBOARD_LAYOUT}
        self.key_timers = {k: 0 for k in KEYBOARD_LAYOUT}
        self.flash_duration = 180  # ms
        self.target_keys = set()
        self.show_finger_zones = False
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

    def set_target_key(self, char):
        """Highlight the expected keycap (and opposite Shift key if uppercase/shifted)."""
        if char is None:
            self.target_keys = set()
        else:
            self.target_keys = set(resolve_target_keys(char))

    def set_key_state(self, key, state):
        if key in self.key_states:
            self.key_states[key] = state
            self.key_timers[key] = pygame.time.get_ticks()
        else:
            # Handle shifted symbols / lowercase characters by resolving to base keycap
            resolved = resolve_target_keys(key)
            if resolved:
                base = resolved[0]
                if base in self.key_states:
                    self.key_states[base] = state
                    self.key_timers[base] = pygame.time.get_ticks()

    def clear_states(self):
        self.key_states = {k: 'default' for k in KEYBOARD_LAYOUT}

    def update_states(self):
        """Handle decay of temporary feedback flashes."""
        now = pygame.time.get_ticks()
        for key in self.key_states:
            state = self.key_states[key]
            if state in ('correct', 'wrong', 'pressed'):
                if now - self.key_timers[key] > self.flash_duration:
                    self.key_states[key] = 'default'

    def _lerp_color(self, c1, c2, t):
        t = max(0.0, min(1.0, t))
        return (
            int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t),
        )

    def _heatmap_color(self, count, max_count):
        if count <= 0 or max_count <= 0:
            return (40, 52, 46)  # calm muted slate-green (clean key)
        ratio = count / float(max_count)
        if ratio < 0.5:
            return self._lerp_color((64, 92, 56), (176, 134, 34), ratio / 0.5)
        return self._lerp_color((176, 134, 34), (206, 66, 76), (ratio - 0.5) / 0.5)

    def draw(self, area_x=None, area_y=None, area_w=None, area_h=None, heatmap_counts=None):
        sw, sh = self.screen.get_size()
        base_x = area_x if area_x is not None else int(sw * 0.08)
        base_y = area_y if area_y is not None else int(sh * 0.52)
        base_w = area_w if area_w is not None else int(sw * 0.84)
        base_h = area_h if area_h is not None else int(sh * 0.40)

        is_heatmap = heatmap_counts is not None
        if not is_heatmap:
            self.update_states()

        max_err = max(
            (v for k, v in (heatmap_counts or {}).items() if len(k) == 1),
            default=0,
        )

        show_legend = is_heatmap or self.show_finger_zones
        legend_reserve = 28 if show_legend else 0
        usable_h = max(120, base_h - legend_reserve)
        num_rows = 5
        gap = 6

        # Compute generous proportional key unit size to fill available space
        unit_w = (base_w - gap) / TOTAL_ROW_UNITS
        unit_h = (usable_h - gap) / num_rows
        # Allow slightly taller keys without looking stretched
        key_unit_h = min(unit_h, unit_w * 0.92)
        key_unit_w = min(unit_w, key_unit_h * 1.18)

        board_w = key_unit_w * TOTAL_ROW_UNITS
        board_h = key_unit_h * num_rows
        origin_x = base_x + (base_w - board_w) / 2.0
        origin_y = base_y + (usable_h - board_h) / 2.0

        # Subtle keyboard deck chassis
        deck_rect = pygame.Rect(
            int(origin_x - 10),
            int(origin_y - 10),
            int(board_w + 20),
            int(board_h + 20),
        )
        pygame.draw.rect(self.screen, theme.SURFACE_PILL, deck_rect, border_radius=theme.RADIUS_MD)
        pygame.draw.rect(self.screen, theme.BORDER_SUBTLE, deck_rect, width=1, border_radius=theme.RADIUS_MD)

        font_size = max(12, min(19, int(key_unit_h * 0.30)))
        key_font = self._get_key_font(font_size)
        mod_font = self._get_key_font(max(11, font_size - 3))

        for key_id, (row_idx, col_x, width_u, label) in KEYBOARD_LAYOUT.items():
            x = int(origin_x + col_x * key_unit_w + gap / 2)
            y = int(origin_y + row_idx * key_unit_h + gap / 2)
            w = max(22, int(width_u * key_unit_w - gap))
            h = max(22, int(key_unit_h - gap))

            state = self.key_states.get(key_id, 'default')
            is_target = (not is_heatmap) and (key_id in self.target_keys)
            err_cnt = 0

            if is_heatmap:
                if len(key_id) == 1:
                    err_cnt = heatmap_counts.get(key_id.upper(), 0)
                    color = self._heatmap_color(err_cnt, max_err)
                    border_color = theme.BORDER_HOVER if err_cnt > 0 else theme.BORDER_SUBTLE
                    text_color = theme.TEXT_PRIMARY
                else:
                    color = theme.SURFACE_KEYCAP
                    border_color = theme.BORDER_SUBTLE
                    text_color = theme.TEXT_MUTED
            elif state in ('correct', 'wrong', 'pressed'):
                color = COLORS[f'key_{state}']
                text_color = theme.TEXT_ON_ACCENT if state == 'correct' else theme.TEXT_PRIMARY
                border_color = color
            elif is_target:
                color = COLORS['key_target']
                text_color = COLORS['text_dark']
                border_color = theme.ACCENT_GOLD_SOFT
            else:
                if self.show_finger_zones:
                    zone = FINGER_ZONES.get(key_id, 'thumb')
                    color = FINGER_ZONE_COLORS.get(zone, COLORS['key_default'])
                else:
                    color = COLORS['key_default']
                text_color = theme.TEXT_PRIMARY if len(label) == 1 else theme.TEXT_SECONDARY
                border_color = theme.BORDER_SUBTLE

            rect = pygame.Rect(x, y, w, h)
            pygame.draw.rect(self.screen, color, rect, border_radius=7)
            pygame.draw.rect(self.screen, border_color, rect, width=1, border_radius=7)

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
                cnt_surf = self.legend_font.render(str(err_cnt), True, (245, 240, 232))
                self.screen.blit(cnt_surf, cnt_surf.get_rect(center=(rect.centerx, rect.bottom - 10)))
            else:
                self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))

        # Optional compact legend strip
        if is_heatmap:
            self._draw_heatmap_legend(int(origin_x + board_w / 2), int(deck_rect.bottom + 14), max_err)
        elif self.show_finger_zones:
            self._draw_finger_legend(int(origin_x + board_w / 2), int(deck_rect.bottom + 14))

    def _draw_heatmap_legend(self, center_x, center_y, max_err):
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
        for name, color in FINGER_ZONE_LEGEND:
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

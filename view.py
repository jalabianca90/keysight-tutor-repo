
import pygame
from layout import KEYBOARD_LAYOUT

COLORS = {
    'bg': (30, 30, 35),
    'key_default': (45, 48, 56),
    'key_target': (226, 183, 20),   # Gold / Monkey Yellow
    'key_pressed': (100, 160, 240), # Light Blue
    'key_correct': (70, 180, 90),   # Green
    'key_wrong': (200, 60, 70),     # Red
    'text_white': (240, 240, 240),
    'text_dark': (30, 30, 35)
}

class KeyboardView:
    def __init__(self, screen):
        self.screen = screen
        self.key_states = {k: 'default' for k in KEYBOARD_LAYOUT}
        self.key_timers = {k: 0 for k in KEYBOARD_LAYOUT}
        self.flash_duration = 180 # ms
        self.target_key = None
        self.font = pygame.font.SysFont('Arial', 16, bold=True)

    def set_target_key(self, key):
        """Set expected target key to highlight in gold."""
        self.target_key = key

    def set_key_state(self, key, state):
        if key in self.key_states:
            self.key_states[key] = state
            self.key_timers[key] = pygame.time.get_ticks()

    def update_states(self):
        """Handle decay of temporary feedback flashes."""
        now = pygame.time.get_ticks()
        for key in self.key_states:
            state = self.key_states[key]
            if state in ['correct', 'wrong', 'pressed']:
                if now - self.key_timers[key] > self.flash_duration:
                    self.key_states[key] = 'default'

    def draw(self, area_x=None, area_y=None, area_w=None, area_h=None):
        sw, sh = self.screen.get_size()
        base_x = area_x if area_x is not None else int(sw * 0.1)
        base_y = area_y if area_y is not None else int(sh * 0.60)
        base_w = area_w if area_w is not None else int(sw * 0.8)
        base_h = area_h if area_h is not None else int(sh * 0.32)

        self.update_states()

        for key, (rel_x, rel_y, rel_w, rel_h) in KEYBOARD_LAYOUT.items():
            # Adjust rel_y from 0.3-0.7 scale to 0.0-1.0 local keyboard box scale
            norm_y = (rel_y - 0.3) / 0.4
            
            x = int(base_x + rel_x * base_w)
            y = int(base_y + norm_y * (base_h - 40))
            w = max(18, int(rel_w * base_w) - 4)
            h = max(18, int(rel_h * base_h) - 4)

            state = self.key_states.get(key, 'default')
            
            if key == self.target_key and state == 'default':
                color = COLORS['key_target']
                text_color = COLORS['text_dark']
            else:
                color = COLORS.get(f'key_{state}', COLORS['key_default'])
                text_color = COLORS['text_dark'] if state == 'target' else COLORS['text_white']

            rect = pygame.Rect(x, y, w, h)
            pygame.draw.rect(self.screen, color, rect, border_radius=6)
            
            if state == 'default' and key != self.target_key:
                pygame.draw.rect(self.screen, (65, 68, 78), rect, width=1, border_radius=6)

            text_surf = self.font.render(key, True, text_color)
            text_rect = text_surf.get_rect(center=(x + w // 2, y + h // 2))
            self.screen.blit(text_surf, text_rect)

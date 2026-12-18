import os
import urllib.request
import pygame

REGULAR_FONT_PATH = "JetBrainsMono-Regular.ttf"
BOLD_FONT_PATH = "JetBrainsMono-Bold.ttf"

def ensure_fonts_exist():
    """Ensure JetBrains Mono font files exist locally."""
    urls = {
        REGULAR_FONT_PATH: 'https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf/JetBrainsMono-Regular.ttf',
        BOLD_FONT_PATH: 'https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf/JetBrainsMono-Bold.ttf'
    }
    for path, url in urls.items():
        if not os.path.exists(path):
            print(f"Downloading {path}...")
            try:
                urllib.request.urlretrieve(url, path)
            except Exception as e:
                print(f"Failed to download font {path}: {e}")

class FontManager:
    """Manages typography, glyph tracking, and surface caching for JetBrains Mono."""
    def __init__(self):
        ensure_fonts_exist()
        pygame.font.init()
        
        self.size_test = 48
        self.size_title = 42
        self.size_timer = 34
        self.size_heading = 22
        self.size_label = 16
        self.size_nav = 14
        self.size_small = 12
        
        # Load JetBrains Mono fonts
        self.font_test = self._load_font(REGULAR_FONT_PATH, self.size_test)
        self.font_title = self._load_font(BOLD_FONT_PATH, self.size_title)
        self.font_timer = self._load_font(BOLD_FONT_PATH, self.size_timer)
        self.font_heading = self._load_font(BOLD_FONT_PATH, self.size_heading)
        self.font_label = self._load_font(REGULAR_FONT_PATH, self.size_label)
        self.font_label_bold = self._load_font(BOLD_FONT_PATH, self.size_label)
        self.font_nav = self._load_font(REGULAR_FONT_PATH, self.size_nav)
        self.font_nav_bold = self._load_font(BOLD_FONT_PATH, self.size_nav)
        self.font_small = self._load_font(REGULAR_FONT_PATH, self.size_small)

        # Monospaced digit advance for tabular figures
        self.digit_advance = self.font_timer.size("0")[0]
        
        # Cap height for caret sizing (48px font cap height ~ font metrics or line height fraction)
        self.cap_height = self.font_test.get_ascent() - 4  # Cap height visual offset

    def _load_font(self, path, size):
        if os.path.exists(path):
            return pygame.font.Font(path, size)
        else:
            # Fallback to system monospace
            return pygame.font.SysFont("monospace", size)

    def get_glyph_advance(self, char, font_size=48, tracking_em=0.06):
        """Calculate advance width for a character including tracking offset."""
        natural_w = self.font_test.size(char)[0]
        tracking_offset = round(font_size * tracking_em)
        return natural_w + tracking_offset

    def render_tracked_char(self, char, color, font_size=48, bg_color=None):
        """Render a single character surface with padding for tracking."""
        glyph_surf = self.font_test.render(char, True, color)
        natural_w, h = glyph_surf.get_size()
        tracking_offset = round(font_size * 0.06)
        total_w = natural_w + tracking_offset

        surf = pygame.Surface((total_w, h), pygame.SRCALPHA)
        if bg_color:
            surf.fill(bg_color)
        surf.blit(glyph_surf, (0, 0))
        return surf

    def render_tracked_string(self, text, color, font_size=48, tracking_em=0.06, bg_color=None):
        """Render a full string with manual tracking per glyph."""
        if not text:
            return pygame.Surface((1, 1), pygame.SRCALPHA)
            
        advances = [self.get_glyph_advance(ch, font_size, tracking_em) for ch in text]
        total_w = sum(advances)
        sample_surf = self.font_test.render("M", True, color)
        h = sample_surf.get_height()

        surf = pygame.Surface((total_w, h), pygame.SRCALPHA)
        if bg_color:
            surf.fill(bg_color)

        x = 0
        for ch, adv in zip(text, advances):
            glyph = self.font_test.render(ch, True, color)
            surf.blit(glyph, (x, 0))
            x += adv

        return surf

    def render_tabular_number(self, num_str, color):
        """Render fixed-width digits for the timer/WPM display."""
        char_h = self.font_timer.get_height()
        total_w = len(num_str) * self.digit_advance
        surf = pygame.Surface((total_w, char_h), pygame.SRCALPHA)

        x = 0
        for ch in num_str:
            glyph = self.font_timer.render(ch, True, color)
            # Center digit within tabular advance
            gw = glyph.get_width()
            offset_x = (self.digit_advance - gw) // 2
            surf.blit(glyph, (x + offset_x, 0))
            x += self.digit_advance

        return surf

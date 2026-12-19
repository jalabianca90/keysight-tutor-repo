"""
KeySight Design System — Centralized color & spacing tokens + curated themes.

Curated palettes:
  - monkey_dark : Deep charcoal/slate with warm gold accents (default)
  - nord        : Polar Night slate-blue with Frost cyan accents
  - gruvbox     : Warm retro charcoal with amber-yellow accents
  - light       : Clean warm paper with deep ink & rich amber accents

Call `apply_theme(name)` to switch themes at runtime; all module-level tokens
are updated in place so every screen & widget picks up the new palette.
"""

THEME_ORDER = ["monkey_dark", "nord", "gruvbox", "light"]

THEME_LABELS = {
    "monkey_dark": "dark",
    "nord": "nord",
    "gruvbox": "gruvbox",
    "light": "light",
}

THEMES = {
    "monkey_dark": {
        "IS_LIGHT": False,
        # Surfaces
        "BG_CANVAS": (24, 26, 30),           # #181a1e
        "BG_TYPING": (32, 34, 38),           # #202226
        "SURFACE_CARD": (34, 37, 43),        # #22252b
        "SURFACE_CARD_HOVER": (44, 48, 56),  # #2c3038
        "SURFACE_OVERLAY": (28, 30, 35),     # #1c1e23
        "SURFACE_PILL": (27, 29, 34),        # #1b1d22
        "SURFACE_PILL_HOVER": (42, 46, 54),  # #2a2e36
        "SURFACE_PILL_ACTIVE": (52, 46, 26), # #342e1a
        "SURFACE_KEYCAP": (38, 41, 48),      # #262930
        # Borders & Dividers
        "BORDER_SUBTLE": (50, 54, 63),       # #32363f
        "BORDER_HOVER": (74, 80, 92),        # #4a505c
        "BORDER_ACCENT": (226, 183, 20),     # #e2b714
        "BORDER_ERROR": (96, 44, 50),        # #602c32
        # Typography
        "TEXT_PRIMARY": (224, 223, 215),     # #e0dfd7
        "TEXT_SECONDARY": (156, 160, 170),   # #9ca0aa
        "TEXT_MUTED": (98, 102, 112),        # #626670
        "TEXT_DIM": (70, 74, 84),            # #464a54
        "TEXT_ON_ACCENT": (24, 26, 30),      # #181a1e
        # Accents & Semantic States
        "ACCENT_GOLD": (226, 183, 20),       # #e2b714
        "ACCENT_GOLD_SOFT": (242, 204, 68),  # #f2cc44
        "ACCENT_GOLD_DIM": (156, 128, 28),   # #9c801c
        "SUCCESS_FG": (82, 186, 116),        # #52ba74
        "ERROR_FG": (218, 82, 92),           # #da525c
        "ERROR_BG": (86, 34, 40),            # #562228
        "CARET_COLOR": (226, 183, 20),       # #e2b714
        "KEY_PRESSED": (100, 160, 240),
        # Backdrops (RGBA)
        "BACKDROP_PAUSE": (14, 15, 18, 205),
        "BACKDROP_RESULTS": (24, 26, 30, 235),
    },
    "nord": {
        "IS_LIGHT": False,
        # Surfaces (Polar Night)
        "BG_CANVAS": (36, 41, 51),           # #242933
        "BG_TYPING": (46, 52, 64),           # #2e3440
        "SURFACE_CARD": (52, 59, 73),        # #343b49
        "SURFACE_CARD_HOVER": (63, 72, 89),  # #3f4859
        "SURFACE_OVERLAY": (41, 46, 57),     # #292e39
        "SURFACE_PILL": (40, 45, 56),        # #282d38
        "SURFACE_PILL_HOVER": (59, 66, 82),  # #3b4252
        "SURFACE_PILL_ACTIVE": (46, 68, 82), # #2e4452
        "SURFACE_KEYCAP": (59, 66, 82),      # #3b4252
        # Borders & Dividers
        "BORDER_SUBTLE": (67, 76, 94),       # #434c5e
        "BORDER_HOVER": (94, 108, 132),      # #5e6c84
        "BORDER_ACCENT": (136, 192, 208),    # #88c0d0 Frost
        "BORDER_ERROR": (122, 62, 68),
        # Typography (Snow Storm)
        "TEXT_PRIMARY": (236, 239, 244),     # #eceff4
        "TEXT_SECONDARY": (182, 192, 208),   # #b6c0d0
        "TEXT_MUTED": (126, 138, 158),       # #7e8a9e
        "TEXT_DIM": (86, 97, 116),           # #566174
        "TEXT_ON_ACCENT": (36, 41, 51),      # #242933
        # Accents & Semantic States (Frost & Aurora)
        "ACCENT_GOLD": (136, 192, 208),      # #88c0d0
        "ACCENT_GOLD_SOFT": (162, 212, 224), # #a2d4e0
        "ACCENT_GOLD_DIM": (92, 134, 148),
        "SUCCESS_FG": (163, 190, 140),       # #a3be8c
        "ERROR_FG": (214, 106, 116),         # #d66a74
        "ERROR_BG": (92, 46, 54),
        "CARET_COLOR": (136, 192, 208),      # #88c0d0
        "KEY_PRESSED": (129, 161, 193),      # #81a1c1
        # Backdrops (RGBA)
        "BACKDROP_PAUSE": (24, 28, 36, 210),
        "BACKDROP_RESULTS": (36, 41, 51, 238),
    },
    "gruvbox": {
        "IS_LIGHT": False,
        # Surfaces (Gruvbox Dark)
        "BG_CANVAS": (29, 32, 33),           # #1d2021
        "BG_TYPING": (40, 40, 40),           # #282828
        "SURFACE_CARD": (48, 45, 43),        # #302d2b
        "SURFACE_CARD_HOVER": (62, 57, 53),  # #3e3935
        "SURFACE_OVERLAY": (36, 34, 33),     # #242221
        "SURFACE_PILL": (34, 33, 32),        # #222120
        "SURFACE_PILL_HOVER": (60, 56, 54),  # #3c3836
        "SURFACE_PILL_ACTIVE": (76, 61, 28), # #4c3d1c
        "SURFACE_KEYCAP": (56, 52, 49),      # #383431
        # Borders & Dividers
        "BORDER_SUBTLE": (80, 73, 69),       # #504945
        "BORDER_HOVER": (112, 102, 95),      # #70665f
        "BORDER_ACCENT": (250, 189, 47),     # #fabd2f
        "BORDER_ERROR": (128, 46, 40),
        # Typography
        "TEXT_PRIMARY": (235, 219, 178),     # #ebdbb2
        "TEXT_SECONDARY": (189, 174, 147),   # #bdae93
        "TEXT_MUTED": (146, 131, 116),       # #928374
        "TEXT_DIM": (102, 92, 84),           # #665c54
        "TEXT_ON_ACCENT": (29, 32, 33),      # #1d2021
        # Accents & Semantic States
        "ACCENT_GOLD": (250, 189, 47),       # #fabd2f
        "ACCENT_GOLD_SOFT": (254, 212, 98),  # #fed462
        "ACCENT_GOLD_DIM": (168, 126, 32),
        "SUCCESS_FG": (184, 187, 38),        # #b8bb26
        "ERROR_FG": (251, 73, 52),           # #fb4934
        "ERROR_BG": (96, 34, 28),
        "CARET_COLOR": (250, 189, 47),       # #fabd2f
        "KEY_PRESSED": (131, 165, 152),      # #83a598
        # Backdrops (RGBA)
        "BACKDROP_PAUSE": (20, 20, 20, 210),
        "BACKDROP_RESULTS": (29, 32, 33, 238),
    },
    "light": {
        "IS_LIGHT": True,
        # Surfaces (Warm Paper)
        "BG_CANVAS": (244, 243, 239),        # #f4f3ef
        "BG_TYPING": (250, 249, 246),        # #faf9f6
        "SURFACE_CARD": (255, 255, 255),     # #ffffff
        "SURFACE_CARD_HOVER": (240, 238, 232),
        "SURFACE_OVERLAY": (255, 255, 255),  # #ffffff
        "SURFACE_PILL": (237, 235, 229),     # #edebe5
        "SURFACE_PILL_HOVER": (226, 223, 215),
        "SURFACE_PILL_ACTIVE": (252, 238, 198),
        "SURFACE_KEYCAP": (242, 240, 235),   # #f2f0eb
        # Borders & Dividers
        "BORDER_SUBTLE": (214, 211, 203),    # #d6d3cb
        "BORDER_HOVER": (176, 172, 162),     # #b0aca2
        "BORDER_ACCENT": (186, 124, 8),      # #ba7c08
        "BORDER_ERROR": (222, 134, 140),
        # Typography
        "TEXT_PRIMARY": (30, 33, 38),        # #1e2126
        "TEXT_SECONDARY": (82, 88, 98),      # #525862
        "TEXT_MUTED": (128, 134, 144),       # #808690
        "TEXT_DIM": (174, 178, 186),         # #aeb2ba
        "TEXT_ON_ACCENT": (255, 255, 255),   # #ffffff
        # Accents & Semantic States
        "ACCENT_GOLD": (186, 124, 8),        # #ba7c08
        "ACCENT_GOLD_SOFT": (154, 100, 4),   # #9a6404 (darker for legibility on light bg)
        "ACCENT_GOLD_DIM": (196, 158, 76),
        "SUCCESS_FG": (34, 138, 74),         # #228a4a
        "ERROR_FG": (204, 46, 58),           # #cc2e3a
        "ERROR_BG": (252, 226, 228),         # #fce2e4
        "CARET_COLOR": (186, 124, 8),        # #ba7c08
        "KEY_PRESSED": (56, 118, 212),
        # Backdrops (RGBA)
        "BACKDROP_PAUSE": (232, 230, 224, 215),
        "BACKDROP_RESULTS": (244, 243, 239, 238),
    },
}

CURRENT_THEME = "monkey_dark"
IS_LIGHT = False

# ── Spacing & Radii ───────────────────────────────────────────────────────────
RADIUS_SM = 6
RADIUS_MD = 10
RADIUS_LG = 14
RADIUS_PILL = 999


def apply_theme(theme_name):
    """Apply a curated theme by name, updating all module-level color tokens."""
    global CURRENT_THEME
    if theme_name not in THEMES:
        theme_name = "monkey_dark"
    CURRENT_THEME = theme_name
    palette = THEMES[theme_name]
    g = globals()
    for token, value in palette.items():
        g[token] = value
    return CURRENT_THEME


# Initialize module-level color tokens with default theme
apply_theme("monkey_dark")

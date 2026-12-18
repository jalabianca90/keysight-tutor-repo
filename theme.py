"""
KeySight Design System — Centralized color & spacing tokens.

Sleek modern minimal palette (Linear / Monkeytype inspired):
deep charcoal/slate surfaces with warm gold accents and crisp hairline borders.
Swap values here to re-theme the entire application cleanly.
"""

# ── Surfaces ──────────────────────────────────────────────────────────────────
BG_CANVAS = (24, 26, 30)           # #181a1e  Home Hub & Stats deep charcoal
BG_TYPING = (32, 34, 38)           # #202226  Zen typing canvas
SURFACE_CARD = (34, 37, 43)        # #22252b  Elevated card background
SURFACE_CARD_HOVER = (44, 48, 56)  # #2c3038  Selected / hovered card
SURFACE_OVERLAY = (28, 30, 35)     # #1c1e23  Modal / pause card
SURFACE_PILL = (27, 29, 34)        # #1b1d22  Top nav pill container
SURFACE_PILL_HOVER = (42, 46, 54)  # #2a2e36  Hovered nav pill
SURFACE_PILL_ACTIVE = (52, 46, 26) # #342e1a  Active gold-tinted pill
SURFACE_KEYCAP = (38, 41, 48)      # #262930  Keycap / shortcut badge

# ── Borders & Dividers ────────────────────────────────────────────────────────
BORDER_SUBTLE = (50, 54, 63)       # #32363f  1px hairline border
BORDER_HOVER = (74, 80, 92)        # #4a505c  Hovered subtle border
BORDER_ACCENT = (226, 183, 20)     # #e2b714  Warm gold active border
BORDER_ERROR = (96, 44, 50)        # #602c32  Subtle error box border

# ── Typography ────────────────────────────────────────────────────────────────
TEXT_PRIMARY = (224, 223, 215)     # #e0dfd7  Typed correct / primary headings
TEXT_SECONDARY = (156, 160, 170)   # #9ca0aa  Subtitles / secondary labels
TEXT_MUTED = (98, 102, 112)        # #626670  Untyped future text / dim labels
TEXT_DIM = (70, 74, 84)            # #464a54  Very subtle hints / dividers
TEXT_ON_ACCENT = (24, 26, 30)      # #181a1e  Dark text on gold fills

# ── Accents & Semantic States ─────────────────────────────────────────────────
ACCENT_GOLD = (226, 183, 20)       # #e2b714  Primary warm gold accent
ACCENT_GOLD_SOFT = (242, 204, 68)  # #f2cc44  Soft bright gold highlight
ACCENT_GOLD_DIM = (156, 128, 28)   # #9c801c  Dimmed gold (Zen fade)
SUCCESS_FG = (82, 186, 116)        # #52ba74  Positive / correct flash
ERROR_FG = (218, 82, 92)           # #da525c  Refined coral-red error text
ERROR_BG = (86, 34, 40)            # #562228  Subtle error character wash
CARET_COLOR = (226, 183, 20)       # #e2b714  Warm gold caret

# ── Backdrops (RGBA) ──────────────────────────────────────────────────────────
BACKDROP_PAUSE = (14, 15, 18, 205)
BACKDROP_RESULTS = (24, 26, 30, 235)

# ── Spacing & Radii ───────────────────────────────────────────────────────────
RADIUS_SM = 6
RADIUS_MD = 10
RADIUS_LG = 14
RADIUS_PILL = 999

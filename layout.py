# layout.py — Proportional 60% ANSI keyboard layout (15.0 key units wide)

# Each row is a list of (key_id, width_in_units, display_label)
KEYBOARD_ROWS = [
    [
        ('`', 1.0, '`'), ('1', 1.0, '1'), ('2', 1.0, '2'), ('3', 1.0, '3'),
        ('4', 1.0, '4'), ('5', 1.0, '5'), ('6', 1.0, '6'), ('7', 1.0, '7'),
        ('8', 1.0, '8'), ('9', 1.0, '9'), ('0', 1.0, '0'), ('-', 1.0, '-'),
        ('=', 1.0, '='), ('Backspace', 2.0, 'Bksp'),
    ],
    [
        ('Tab', 1.5, 'Tab'), ('Q', 1.0, 'Q'), ('W', 1.0, 'W'), ('E', 1.0, 'E'),
        ('R', 1.0, 'R'), ('T', 1.0, 'T'), ('Y', 1.0, 'Y'), ('U', 1.0, 'U'),
        ('I', 1.0, 'I'), ('O', 1.0, 'O'), ('P', 1.0, 'P'), ('[', 1.0, '['),
        (']', 1.0, ']'), ('\\', 1.5, '\\'),
    ],
    [
        ('Caps', 1.75, 'Caps'), ('A', 1.0, 'A'), ('S', 1.0, 'S'), ('D', 1.0, 'D'),
        ('F', 1.0, 'F'), ('G', 1.0, 'G'), ('H', 1.0, 'H'), ('J', 1.0, 'J'),
        ('K', 1.0, 'K'), ('L', 1.0, 'L'), (';', 1.0, ';'), ("'", 1.0, "'"),
        ('Enter', 2.25, 'Enter'),
    ],
    [
        ('LShift', 2.25, 'Shift'), ('Z', 1.0, 'Z'), ('X', 1.0, 'X'), ('C', 1.0, 'C'),
        ('V', 1.0, 'V'), ('B', 1.0, 'B'), ('N', 1.0, 'N'), ('M', 1.0, 'M'),
        (',', 1.0, ','), ('.', 1.0, '.'), ('/', 1.0, '/'), ('RShift', 2.75, 'Shift'),
    ],
    [
        ('Space', 7.0, 'Space'),
    ],
]

TOTAL_ROW_UNITS = 15.0

# Flat dict of all key_ids for state/timer tracking
KEYBOARD_LAYOUT = {}
for _row_idx, _row in enumerate(KEYBOARD_ROWS):
    _x = 0.0
    if len(_row) == 1 and _row[0][0] == 'Space':
        _x = (TOTAL_ROW_UNITS - _row[0][1]) / 2.0
    for _key_id, _w, _label in _row:
        KEYBOARD_LAYOUT[_key_id] = (_row_idx, _x, _w, _label)
        _x += _w

# Shifted symbols -> base keycap ID
SHIFT_CHAR_MAP = {
    '~': '`', '!': '1', '@': '2', '#': '3', '$': '4', '%': '5',
    '^': '6', '&': '7', '*': '8', '(': '9', ')': '0', '_': '-',
    '+': '=', '{': '[', '}': ']', '|': '\\', ':': ';', '"': "'",
    '<': ',', '>': '.', '?': '/',
}

# Finger zone mapping for touch-typing guides
FINGER_ZONES = {
    # Left Pinky
    '`': 'l_pinky', '1': 'l_pinky', 'Tab': 'l_pinky', 'Q': 'l_pinky',
    'Caps': 'l_pinky', 'A': 'l_pinky', 'LShift': 'l_pinky', 'Z': 'l_pinky',
    # Left Ring
    '2': 'l_ring', 'W': 'l_ring', 'S': 'l_ring', 'X': 'l_ring',
    # Left Middle
    '3': 'l_mid', 'E': 'l_mid', 'D': 'l_mid', 'C': 'l_mid',
    # Left Index
    '4': 'l_index', '5': 'l_index', 'R': 'l_index', 'T': 'l_index',
    'F': 'l_index', 'G': 'l_index', 'V': 'l_index', 'B': 'l_index',
    # Right Index
    '6': 'r_index', '7': 'r_index', 'Y': 'r_index', 'U': 'r_index',
    'H': 'r_index', 'J': 'r_index', 'N': 'r_index', 'M': 'r_index',
    # Right Middle
    '8': 'r_mid', 'I': 'r_mid', 'K': 'r_mid', ',': 'r_mid',
    # Right Ring
    '9': 'r_ring', 'O': 'r_ring', 'L': 'r_ring', '.': 'r_ring',
    # Right Pinky
    '0': 'r_pinky', '-': 'r_pinky', '=': 'r_pinky', 'Backspace': 'r_pinky',
    'P': 'r_pinky', '[': 'r_pinky', ']': 'r_pinky', '\\': 'r_pinky',
    ';': 'r_pinky', "'": 'r_pinky', 'Enter': 'r_pinky', '/': 'r_pinky',
    'RShift': 'r_pinky',
    # Thumb
    'Space': 'thumb',
}

# Muted, minimal slate-pastel tints for finger-zone guides (dark theme friendly)
FINGER_ZONE_COLORS = {
    'l_pinky': (74, 52, 62),    # muted rose-slate
    'l_ring':  (74, 62, 48),    # muted amber-slate
    'l_mid':   (52, 70, 62),    # muted sage-slate
    'l_index': (48, 64, 78),    # muted sky-slate
    'r_index': (54, 58, 82),    # muted indigo-slate
    'r_mid':   (52, 70, 62),    # muted sage-slate
    'r_ring':  (74, 62, 48),    # muted amber-slate
    'r_pinky': (74, 52, 62),    # muted rose-slate
    'thumb':   (48, 52, 60),    # neutral slate
}

FINGER_ZONE_LEGEND = [
    ('Pinky',  FINGER_ZONE_COLORS['l_pinky']),
    ('Ring',   FINGER_ZONE_COLORS['l_ring']),
    ('Middle', FINGER_ZONE_COLORS['l_mid']),
    ('L-Idx',  FINGER_ZONE_COLORS['l_index']),
    ('R-Idx',  FINGER_ZONE_COLORS['r_index']),
    ('Thumb',  FINGER_ZONE_COLORS['thumb']),
]

# Soft pastel tints for finger-zone guides in Light theme (high contrast with dark text)
FINGER_ZONE_COLORS_LIGHT = {
    'l_pinky': (244, 222, 230), # soft rose
    'l_ring':  (245, 232, 212), # soft amber
    'l_mid':   (218, 238, 226), # soft sage
    'l_index': (214, 232, 246), # soft sky
    'r_index': (224, 224, 246), # soft indigo
    'r_mid':   (218, 238, 226), # soft sage
    'r_ring':  (245, 232, 212), # soft amber
    'r_pinky': (244, 222, 230), # soft rose
    'thumb':   (232, 230, 224), # neutral warm gray
}

FINGER_ZONE_LEGEND_LIGHT = [
    ('Pinky',  FINGER_ZONE_COLORS_LIGHT['l_pinky']),
    ('Ring',   FINGER_ZONE_COLORS_LIGHT['l_ring']),
    ('Middle', FINGER_ZONE_COLORS_LIGHT['l_mid']),
    ('L-Idx',  FINGER_ZONE_COLORS_LIGHT['l_index']),
    ('R-Idx',  FINGER_ZONE_COLORS_LIGHT['r_index']),
    ('Thumb',  FINGER_ZONE_COLORS_LIGHT['thumb']),
]

LEFT_HAND_ZONES = {'l_pinky', 'l_ring', 'l_mid', 'l_index'}


def resolve_target_keys(char):
    """Return a tuple of keycap IDs to highlight for the given expected character.

    For uppercase letters or shifted symbols, returns (base_key, opposite_shift_key).
    """
    if char is None:
        return ()
    if char == ' ' or char == 'Space':
        return ('Space',)
    if char in SHIFT_CHAR_MAP:
        base = SHIFT_CHAR_MAP[char]
        zone = FINGER_ZONES.get(base, 'r_index')
        shift_key = 'RShift' if zone in LEFT_HAND_ZONES else 'LShift'
        return (base, shift_key)
    if len(char) == 1 and char.isalpha() and char.isupper():
        base = char.upper()
        zone = FINGER_ZONES.get(base, 'r_index')
        shift_key = 'RShift' if zone in LEFT_HAND_ZONES else 'LShift'
        return (base, shift_key)
    upper = char.upper()
    if upper in KEYBOARD_LAYOUT:
        return (upper,)
    return ()

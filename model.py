import random

class CharState:
    PENDING = 0    # Untyped - rendered dim (#646669)
    CORRECT = 1    # Typed correctly - bright (#d1d0c5)
    INCORRECT = 2  # Typed wrong - red (#ca4751)
    EXTRA = 3      # Typed beyond word length - red (#ca4751)

class InputMode:
    MODE_A = "stop_on_error"      # Default: cursor won't advance on wrong char
    MODE_B = "on_error_off"       # Advance index on error, record errors
    MODE_C = "required_backspace" # Swallow inputs until error origin is backspaced

class TestCategory:
    TIME = "time"
    WORDS = "words"
    ENDLESS = "endless"

class AppScreenState:
    HOME_MENU = "home_menu"
    TYPING_TEST = "typing_test"
    PRACTICE_HUB = "practice_hub"
    PRACTICE_MODE = "practice_mode"
    PRACTICE_FALLING_WORDS = "practice_falling_words"
    PRACTICE_FALLING_LETTERS = "practice_falling_letters"
    PRACTICE_COMBO_SPRINT = "practice_combo_sprint"
    LESSONS_MODE = "lessons_mode"
    STATS_VIEW = "stats_view"
    SETTINGS_VIEW = "settings_view"
    FEEDBACK_SETTINGS_VIEW = "feedback_settings_view"

TOP_200_WORDS = [
    "the", "be", "of", "and", "a", "to", "in", "he", "have", "it",
    "that", "for", "they", "with", "as", "not", "on", "she", "at", "by",
    "this", "we", "you", "do", "but", "from", "or", "which", "one", "would",
    "all", "will", "there", "say", "who", "make", "when", "can", "more", "if",
    "no", "man", "out", "other", "so", "what", "time", "up", "go", "about",
    "than", "into", "could", "state", "only", "new", "year", "some", "take", "come",
    "these", "know", "see", "use", "get", "like", "then", "first", "any", "work",
    "now", "may", "such", "give", "over", "think", "most", "even", "find", "day",
    "also", "after", "way", "many", "must", "look", "before", "great", "back", "through",
    "long", "where", "much", "should", "well", "people", "down", "own", "just", "because",
    "good", "each", "those", "feel", "seem", "how", "high", "too", "place", "little",
    "world", "very", "still", "nation", "hand", "old", "life", "tell", "write", "become",
    "here", "show", "house", "both", "between", "need", "mean", "call", "develop", "under",
    "last", "right", "move", "thing", "general", "school", "never", "same", "another", "begin",
    "while", "number", "part", "turn", "real", "leave", "might", "want", "point", "form",
    "off", "child", "few", "small", "since", "against", "ask", "late", "home", "interest",
    "large", "person", "end", "open", "public", "follow", "during", "present", "without", "again",
    "hold", "govern", "around", "possible", "head", "consider", "word", "program", "problem", "however",
    "lead", "system", "set", "order", "eye", "plan", "run", "keep", "face", "fact",
    "group", "play", "stand", "increase", "early", "course", "change", "help", "line", "city"
]

PUNCTUATION_SET = [".", ",", ";", ":", "!", "?"]

class SingleChar:
    def __init__(self, char_val, state=CharState.PENDING, typed_char=None):
        self.char_val = char_val
        self.state = state
        self.typed_char = typed_char

class WordData:
    def __init__(self, target_text):
        self.target_text = target_text
        self.chars = [SingleChar(c) for c in target_text]
        self.typed_len = 0  # Number of characters typed in this word
        self.had_error = False  # Pass/fail flag for Word Accuracy (never cleared on correction)

    @property
    def has_errors(self):
        for ch in self.chars:
            if ch.state in (CharState.INCORRECT, CharState.EXTRA):
                return True
        return False

    @property
    def is_complete(self):
        if self.typed_len < len(self.target_text):
            return False
        return True

class WordGenerator:
    def __init__(self, use_punctuation=False, use_numbers=False):
        self.use_punctuation = use_punctuation
        self.use_numbers = use_numbers
        self.last_word = ""

    def generate_block(self, count=50, target_error_keys=None, heat_weights=None):
        words = []
        active_heat = {
            str(k).lower(): float(v)
            for k, v in (heat_weights or {}).items()
            if len(str(k)) == 1 and float(v) > 0.05
        }

        if active_heat:
            # Score every word by the severity of the heated keys it contains
            scored = []
            for w in TOP_200_WORDS:
                score = 0.0
                for ch in set(w.lower()):
                    if ch in active_heat:
                        # Severity exponent prioritizes hotter keys strongly
                        score += (active_heat[ch] ** 1.5) * 10.0
                if score > 0.0:
                    scored.append((w, score))
            hot_words = [w for w, _ in scored]
            hot_weights = [s for _, s in scored]
            base_pool = list(TOP_200_WORDS)
        elif target_error_keys:
            target_keys_lower = [str(k).lower() for k in target_error_keys]
            focused_pool = [w for w in TOP_200_WORDS if any(c.lower() in target_keys_lower for c in w)]
            base_pool = focused_pool if focused_pool else list(TOP_200_WORDS)
            hot_words, hot_weights = [], []
        else:
            base_pool = list(TOP_200_WORDS)
            hot_words, hot_weights = [], []

        pool = list(base_pool)
        random.shuffle(pool)

        while len(words) < count:
            if hot_words and random.random() < 0.78:
                w = random.choices(hot_words, weights=hot_weights, k=1)[0]
                if w == self.last_word and len(hot_words) > 1:
                    continue
            else:
                if not pool:
                    pool = list(base_pool)
                    random.shuffle(pool)
                w = pool.pop()
                if w == self.last_word and len(base_pool) > 1:
                    continue

            # Apply number toggle (~10% chance)
            if self.use_numbers and random.random() < 0.10:
                w = str(random.randint(1, 9999))
            elif self.use_punctuation:
                # Apply capitalization (~5% chance)
                if random.random() < 0.05:
                    w = w.capitalize()
                # Apply punctuation (~10% chance)
                if random.random() < 0.10:
                    punct = random.choice(PUNCTUATION_SET)
                    w += punct

            self.last_word = w
            words.append(WordData(w))

        return words

import time
from model import CharState, InputMode, WordData, WordGenerator, SingleChar, TestCategory
from stats_manager import save_test_result

class GameState:
    IDLE = 0
    RUNNING = 1
    FINISHED = 2

class TypingEngine:
    def __init__(self, test_category=TestCategory.TIME, duration_sec=15, word_count_target=25, input_mode=InputMode.MODE_A, use_punctuation=False, use_numbers=False):
        self.test_category = test_category
        self.duration_sec = duration_sec
        self.word_count_target = word_count_target
        self.input_mode = input_mode
        self.use_punctuation = use_punctuation
        self.use_numbers = use_numbers
        self.has_logged_result = False
        
        self.state = GameState.IDLE
        self.generator = WordGenerator(use_punctuation=self.use_punctuation, use_numbers=self.use_numbers)
        self.words = []
        
        self.current_word_idx = 0
        self.current_char_idx = 0
        
        self.start_time = 0.0
        self.end_time = 0.0
        self.last_keypress_time = time.time()
        
        # Metrics tracking
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.error_map = {}  # {expected: {typed: count}}
        
        self.live_wpm = 0.0
        self.live_raw = 0.0
        self.live_acc = 100.0
        self.live_word_acc = 100.0
        self.last_metrics_calc_time = 0.0
        self.wpm_history = []
        self.last_wpm_sample_time = 0.0
        self.target_error_keys = None
        self.heat_weights = {}
        self.consecutive_misses = 0
        
        self.is_paused = False
        self.pause_start_time = 0.0

        self.reset()

    def pause(self):
        """Pause test execution and record pause timestamp."""
        if not self.is_paused:
            self.is_paused = True
            if self.state == GameState.RUNNING:
                self.pause_start_time = time.monotonic()

    def resume(self):
        """Resume test execution and adjust start_time so elapsed duration is preserved."""
        if self.is_paused:
            if self.state == GameState.RUNNING and self.pause_start_time > 0.0:
                paused_duration = time.monotonic() - self.pause_start_time
                self.start_time += paused_duration
                self.last_metrics_calc_time += paused_duration
                self.last_wpm_sample_time += paused_duration
            self.is_paused = False
            self.pause_start_time = 0.0

    def toggle_pause(self):
        """Toggle pause state."""
        if self.is_paused:
            self.resume()
        else:
            self.pause()

    def reset(self, target_error_keys=None):
        """Reset test state back to IDLE with fresh words.

        If target_error_keys is provided (list of chars), generated words prioritize those keys.
        Passing target_error_keys=[] clears any previous targeted filter.
        """
        if target_error_keys is not None:
            self.target_error_keys = list(target_error_keys) if target_error_keys else None

        self.state = GameState.IDLE
        self.is_paused = False
        self.pause_start_time = 0.0
        self.has_logged_result = False
        self.generator = WordGenerator(use_punctuation=self.use_punctuation, use_numbers=self.use_numbers)
        
        if self.test_category == TestCategory.WORDS:
            self.words = self.generator.generate_block(self.word_count_target, target_error_keys=self.target_error_keys)
        else:
            self.words = self.generator.generate_block(50, target_error_keys=self.target_error_keys)

        self.current_word_idx = 0
        self.current_char_idx = 0
        self.start_time = 0.0
        self.end_time = 0.0
        self.last_keypress_time = time.time()
        
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.error_map = {}
        
        self.live_wpm = 0.0
        self.live_raw = 0.0
        self.live_acc = 100.0
        self.live_word_acc = 100.0
        self.last_metrics_calc_time = 0.0
        self.wpm_history = []
        self.last_wpm_sample_time = 0.0
        self.consecutive_misses = 0
        self.heat_weights = {}

    def update(self):
        """Update timer and calculate live metrics."""
        if self.is_paused:
            return

        now = time.monotonic()
        if self.state == GameState.RUNNING:
            elapsed = now - self.start_time

            if self.test_category == TestCategory.TIME:
                if elapsed >= self.duration_sec:
                    self.state = GameState.FINISHED
                    self.end_time = self.start_time + self.duration_sec
                    self._recalculate_metrics(final=True)
                    self.wpm_history.append(round(self.live_wpm, 1))
                    if not self.has_logged_result:
                        save_test_result(self.live_wpm, self.live_acc, self.duration_sec, self.error_map, test_category=self.test_category, target_val=self.duration_sec)
                        self.has_logged_result = True
                    return

            elif self.test_category == TestCategory.WORDS:
                # Check if all target words completed
                is_last_word = (self.current_word_idx == self.word_count_target - 1)
                last_word_complete = (is_last_word and self.current_char_idx >= len(self.words[self.current_word_idx].target_text))
                
                if self.current_word_idx >= self.word_count_target or last_word_complete:
                    self.state = GameState.FINISHED
                    self.end_time = now
                    self._recalculate_metrics(final=True)
                    self.wpm_history.append(round(self.live_wpm, 1))
                    if not self.has_logged_result:
                        time_taken = max(0.01, self.end_time - self.start_time)
                        save_test_result(self.live_wpm, self.live_acc, time_taken, self.error_map, test_category=self.test_category, target_val=self.word_count_target)
                        self.has_logged_result = True
                    return

            # Recompute live WPM max 4x per second (every 250ms)
            if now - self.last_metrics_calc_time >= 0.25:
                self._recalculate_metrics()
                self.last_metrics_calc_time = now

            # Sample WPM sparkline once per second
            if elapsed >= 0.5 and (now - self.last_wpm_sample_time >= 1.0):
                self._recalculate_metrics()
                self.wpm_history.append(round(self.live_wpm, 1))
                self.last_wpm_sample_time = now

        # Auto-extend word list as user approaches the end (time & endless modes)
        if self.test_category in (TestCategory.TIME, TestCategory.ENDLESS) and len(self.words) - self.current_word_idx < 15:
            hw = self.heat_weights if self.test_category == TestCategory.ENDLESS else None
            new_block = self.generator.generate_block(30, target_error_keys=self.target_error_keys, heat_weights=hw)
            self.words.extend(new_block)

    def sync_heat_weights(self, session_heat):
        """Update active key heat weights and smoothly adapt upcoming words in Endless mode.

        Preserves the current word plus a 4-word read-ahead buffer so visible text
        never jumps while typing, while injecting fire-targeted words right behind it.
        """
        if self.test_category != TestCategory.ENDLESS:
            return
        new_heat = {
            k.lower(): round(float(v), 2)
            for k, v in (session_heat or {}).items()
            if len(k) == 1 and float(v) > 0.05
        }
        if new_heat == self.heat_weights:
            return
        self.heat_weights = new_heat
        # Keep current word + 4 read-ahead words untouched; regenerate tail with updated severity weights
        keep_until = min(len(self.words), self.current_word_idx + 5)
        self.words = self.words[:keep_until]
        self.words.extend(self.generator.generate_block(25, heat_weights=self.heat_weights))

    def finish_now(self, log_result=True):
        """Manually finish an active endless/practice session and compute final metrics."""
        if self.state == GameState.FINISHED:
            return
        now = time.monotonic()
        if self.is_paused and self.pause_start_time > 0.0:
            paused_duration = now - self.pause_start_time
            self.start_time += paused_duration
            self.is_paused = False
            self.pause_start_time = 0.0
        if self.state == GameState.IDLE:
            self.start_time = now
        self.state = GameState.FINISHED
        self.end_time = now
        self._recalculate_metrics(final=True)
        self.wpm_history.append(round(self.live_wpm, 1))
        if log_result and not self.has_logged_result and self.total_keystrokes > 0:
            time_taken = max(0.01, self.end_time - self.start_time)
            save_test_result(
                self.live_wpm,
                self.live_acc,
                time_taken,
                self.error_map,
                test_category=self.test_category,
                target_val=self.current_word_idx,
            )
            self.has_logged_result = True

    def process_key(self, char_str):
        """Handle character keypress (regular character, space, backspace)."""
        if self.is_paused:
            return

        now = time.monotonic()
        self.last_keypress_time = now
        
        # In FINISHED state, ignore typing input
        if self.state == GameState.FINISHED:
            return

        # Start timer on first valid keypress
        if self.state == GameState.IDLE:
            self.state = GameState.RUNNING
            self.start_time = now
            self.last_metrics_calc_time = now
            self.last_wpm_sample_time = now

        current_word = self.words[self.current_word_idx]

        # Mode C (required backspace): check if errors present
        if self.input_mode == InputMode.MODE_C and self._has_unfixed_errors():
            if char_str != "backspace":
                return  # Swallow input until error is fixed

        if char_str == "space":
            self._handle_space()
        elif char_str == "backspace":
            self._handle_backspace()
        elif len(char_str) == 1:
            self._handle_char(char_str)

        self.update()

    def _handle_char(self, key_char):
        word = self.words[self.current_word_idx]
        self.total_keystrokes += 1

        if self.current_char_idx < len(word.target_text):
            expected = word.target_text[self.current_char_idx]
            if key_char == expected:
                word.chars[self.current_char_idx].state = CharState.CORRECT
                word.chars[self.current_char_idx].typed_char = key_char
                self.correct_keystrokes += 1
                self.consecutive_misses = 0
                self.current_char_idx += 1
                word.typed_len = self.current_char_idx
            else:
                word.chars[self.current_char_idx].state = CharState.INCORRECT
                word.chars[self.current_char_idx].typed_char = key_char
                word.had_error = True
                self._record_error(expected, key_char)
                self.consecutive_misses += 1

                if self.input_mode == InputMode.MODE_A:
                    # Mode A: stop_on_error - index does NOT advance
                    pass
                else:
                    self.current_char_idx += 1
                    word.typed_len = self.current_char_idx
        else:
            # At end of word (space boundary)
            if self.input_mode == InputMode.MODE_B:
                # Standard mode: plow through space directly into next word, marking space error
                word.had_error = True
                self._record_error(" ", key_char)
                self.consecutive_misses += 1
                if self.test_category == TestCategory.WORDS and self.current_word_idx >= self.word_count_target - 1:
                    self.current_word_idx = self.word_count_target
                    self.update()
                    return
                if self.current_word_idx + 1 < len(self.words):
                    self.current_word_idx += 1
                    self.current_char_idx = 0
            elif self.input_mode == InputMode.MODE_C:
                # Required Backspace: don't append extra overflow char after a completed word;
                # wait for Space instead of forcing an extra backspace.
                word.had_error = True
                self._record_error(" ", key_char)
                self.consecutive_misses += 1

    def _handle_space(self):
        word = self.words[self.current_word_idx]
        # If we're in stop-on-error mode, don't allow using space to skip a word
        if self.input_mode == InputMode.MODE_A:
            # Only accept space as a delimiter when the current word has been fully typed
            if self.current_char_idx < len(word.target_text):
                return

        # If we're mid-word (haven't reached the end of the target text), treat
        # the space as a regular character (advance one character) in non-stop modes.
        if self.current_char_idx < len(word.target_text):
            # Delegate to normal char handler so errors/typing state are recorded
            self._handle_char(' ')
            return

        # Space is only accepted as a delimiter when current word has >= 1 char typed
        if word.typed_len == 0:
            return

        if self.test_category == TestCategory.WORDS and self.current_word_idx >= self.word_count_target - 1:
            self.current_word_idx = self.word_count_target
            self.update()
            return

        # Advance to next word
        self.current_word_idx += 1
        self.current_char_idx = 0
        self.consecutive_misses = 0

    def _handle_backspace(self):
        if self.input_mode == InputMode.MODE_A:
            return  # Backspace is disabled in stop_on_error mode

        self.consecutive_misses = 0

        word = self.words[self.current_word_idx]

        if self.current_char_idx > 0:
            # Backspace within current word
            if len(word.chars) > len(word.target_text):
                # Remove extra overflow character
                word.chars.pop()
                self.current_char_idx -= 1
                word.typed_len = len(word.chars)
            else:
                self.current_char_idx -= 1
                word.chars[self.current_char_idx].state = CharState.PENDING
                word.chars[self.current_char_idx].typed_char = None
                word.typed_len = self.current_char_idx
        elif self.current_word_idx > 0:
            # Move back to previous word if at start of word
            prev_word = self.words[self.current_word_idx - 1]
            self.current_word_idx -= 1
            self.current_char_idx = len(prev_word.chars)
            prev_word.typed_len = self.current_char_idx

    def _has_unfixed_errors(self):
        """Check if any typed character up to current position is incorrect or extra."""
        for w in self.words[:self.current_word_idx + 1]:
            if w.has_errors:
                return True
        return False

    def _record_error(self, expected, typed):
        if expected not in self.error_map:
            self.error_map[expected] = {}
        self.error_map[expected][typed] = self.error_map[expected].get(typed, 0) + 1

    def _recalculate_metrics(self, final=False):
        if self.state == GameState.IDLE:
            self.live_wpm = 0.0
            self.live_raw = 0.0
            self.live_acc = 100.0
            self.live_word_acc = 100.0
            return

        now = self.end_time if final else time.monotonic()
        elapsed = max(0.001, now - self.start_time)
        minutes = elapsed / 60.0

        # Count total correct characters typed across words
        total_correct_chars = 0
        total_typed_chars = 0
        for w in self.words:
            for ch in w.chars:
                if ch.state == CharState.CORRECT:
                    total_correct_chars += 1
                if ch.state in (CharState.CORRECT, CharState.INCORRECT, CharState.EXTRA):
                    total_typed_chars += 1

        # Standard Monkeytype formulas:
        # WPM = (correct_chars / 5) / minutes
        # RAW = (total_typed_chars / 5) / minutes
        # ACC = correct_keystrokes / total_keystrokes (tracks mistakes even in stop-on-error mode)
        self.live_wpm = (total_correct_chars / 5.0) / minutes
        self.live_raw = (total_typed_chars / 5.0) / minutes
        if self.total_keystrokes > 0:
            self.live_acc = (self.correct_keystrokes / self.total_keystrokes) * 100.0
        else:
            self.live_acc = 100.0

        # Word Accuracy: pass/fail per completed word (any mishap fails the word permanently)
        completed_words = self.words[:min(self.current_word_idx, len(self.words))]
        if final and self.current_word_idx < len(self.words):
            curr_w = self.words[self.current_word_idx]
            if curr_w.typed_len >= len(curr_w.target_text):
                completed_words = list(completed_words) + [curr_w]
        if completed_words:
            clean_words = sum(1 for w in completed_words if not w.had_error)
            self.live_word_acc = (clean_words / len(completed_words)) * 100.0
        else:
            self.live_word_acc = 100.0

    @property
    def elapsed_seconds(self):
        if self.state == GameState.IDLE:
            return 0.0
        elif self.state == GameState.RUNNING:
            now = self.pause_start_time if (self.is_paused and self.pause_start_time > 0.0) else time.monotonic()
            return max(0.0, now - self.start_time)
        else:
            return max(0.0, self.end_time - self.start_time)

    @property
    def time_remaining(self):
        if self.state == GameState.IDLE:
            return self.duration_sec
        elif self.state == GameState.RUNNING:
            if self.is_paused and self.pause_start_time > 0.0:
                elapsed = self.pause_start_time - self.start_time
            else:
                elapsed = time.monotonic() - self.start_time
            return max(0, int(round(self.duration_sec - elapsed)))
        else:
            return 0

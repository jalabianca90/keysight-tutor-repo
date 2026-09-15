import sys
import pygame
from model import InputMode, TestCategory, AppScreenState
from engine import TypingEngine, GameState
from renderer import Renderer
from view import KeyboardView


def reset_renderer_anims(renderer):
    renderer.results_start_time = 0.0
    renderer.caret_move_start_time = 0.0
    renderer.scroll_start_time = 0.0
    renderer.scroll_curr_y = 0.0
    renderer.scroll_target_y = 0.0


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("KeySight - Visual Typing Tutor")
    clock = pygame.time.Clock()

    # ── Engines ──────────────────────────────────────────────────────────────
    test_engine = TypingEngine(
        test_category=TestCategory.TIME,
        duration_sec=15,
        word_count_target=25,
        input_mode=InputMode.MODE_B,
        use_punctuation=False,
        use_numbers=False
    )
    practice_engine = TypingEngine(
        test_category=TestCategory.WORDS,
        duration_sec=15,
        word_count_target=25,
        input_mode=InputMode.MODE_B,
        use_punctuation=False,
        use_numbers=False
    )

    renderer = Renderer(screen)
    keyboard_view = KeyboardView(screen)

    # ── Application State ─────────────────────────────────────────────────────
    app_screen = AppScreenState.HOME_MENU

    # Home menu selection (0=Typing Test, 1=Practice, 2=Lessons, 3=Stats, 4=Exit)
    home_selected_idx = 0
    HOME_ITEMS = 5

    # Pause menu state (shared across modules, content is contextual)
    pause_open = False
    pause_selected_idx = 0

    # Test pause menu: 7 settings items + actions
    # Practice pause menu: items + actions
    # Lessons pause menu: 2 items

    running = True
    while running:

        # ── Event Loop ────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                renderer.screen = screen
                keyboard_view.screen = screen

            elif event.type == pygame.KEYDOWN:

                # ── HOME MENU ─────────────────────────────────────────────────
                if app_screen == AppScreenState.HOME_MENU:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        home_selected_idx = (home_selected_idx - 1) % HOME_ITEMS
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        home_selected_idx = (home_selected_idx + 1) % HOME_ITEMS
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        _launch_home_selection(
                            home_selected_idx,
                            app_screen_ref=[],   # unused, handled below via return
                        )
                        if home_selected_idx == 0:
                            app_screen = AppScreenState.TYPING_TEST
                            test_engine.reset()
                            reset_renderer_anims(renderer)
                        elif home_selected_idx == 1:
                            app_screen = AppScreenState.PRACTICE_MODE
                            practice_engine.reset()
                            reset_renderer_anims(renderer)
                            keyboard_view.key_states = {k: 'default' for k in keyboard_view.key_states}
                        elif home_selected_idx == 2:
                            app_screen = AppScreenState.LESSONS_MODE
                        elif home_selected_idx == 3:
                            app_screen = AppScreenState.STATS_VIEW
                        elif home_selected_idx == 4:
                            running = False

                # ── STATS VIEW ────────────────────────────────────────────────
                elif app_screen == AppScreenState.STATS_VIEW:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        app_screen = AppScreenState.HOME_MENU

                # ── LESSONS MODE ──────────────────────────────────────────────
                elif app_screen == AppScreenState.LESSONS_MODE:
                    if event.key == pygame.K_ESCAPE:
                        if not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                        else:
                            pause_open = False
                    elif pause_open:
                        num_items = 2  # Resume, Main Menu
                        if event.key in (pygame.K_UP, pygame.K_w):
                            pause_selected_idx = (pause_selected_idx - 1) % num_items
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            pause_selected_idx = (pause_selected_idx + 1) % num_items
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if pause_selected_idx == 0:  # Resume
                                pause_open = False
                            elif pause_selected_idx == 1:  # Main Menu
                                pause_open = False
                                app_screen = AppScreenState.HOME_MENU

                # ── TYPING TEST ───────────────────────────────────────────────
                elif app_screen == AppScreenState.TYPING_TEST:
                    if event.key == pygame.K_ESCAPE:
                        if not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                            test_engine.pause()
                        else:
                            pause_open = False
                            test_engine.resume()

                    elif pause_open:
                        _psi_ref = [pause_selected_idx]
                        _po_ref = [pause_open]
                        _as_ref = [app_screen]
                        _handle_test_pause_keys(event, test_engine, renderer, _psi_ref, _po_ref, _as_ref)
                        pause_selected_idx = _psi_ref[0]
                        pause_open = _po_ref[0]
                        app_screen = _as_ref[0]
                        if not pause_open and app_screen == AppScreenState.TYPING_TEST:
                            test_engine.resume()

                    else:
                        # Game screen key handling
                        if event.key == pygame.K_TAB or (
                            event.key == pygame.K_RETURN and test_engine.state == GameState.FINISHED
                        ):
                            test_engine.reset()
                            reset_renderer_anims(renderer)
                        elif event.key == pygame.K_BACKSPACE:
                            test_engine.process_key("backspace")
                        elif event.key == pygame.K_SPACE:
                            test_engine.process_key("space")
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            test_engine.process_key(event.unicode)

                # ── PRACTICE MODE ─────────────────────────────────────────────
                elif app_screen == AppScreenState.PRACTICE_MODE:
                    if event.key == pygame.K_ESCAPE:
                        if not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                            practice_engine.pause()
                        else:
                            pause_open = False
                            practice_engine.resume()

                    elif pause_open:
                        _psi_ref = [pause_selected_idx]
                        _po_ref = [pause_open]
                        _as_ref = [app_screen]
                        _handle_practice_pause_keys(event, practice_engine, renderer, keyboard_view, _psi_ref, _po_ref, _as_ref)
                        pause_selected_idx = _psi_ref[0]
                        pause_open = _po_ref[0]
                        app_screen = _as_ref[0]
                        if not pause_open and app_screen == AppScreenState.PRACTICE_MODE:
                            practice_engine.resume()

                    else:
                        # Practice typing input (same as test but also updates keyboard view)
                        if event.key == pygame.K_TAB or (
                            event.key == pygame.K_RETURN and practice_engine.state == GameState.FINISHED
                        ):
                            practice_engine.reset()
                            reset_renderer_anims(renderer)
                            keyboard_view.key_states = {k: 'default' for k in keyboard_view.key_states}
                        elif event.key == pygame.K_BACKSPACE:
                            practice_engine.process_key("backspace")
                            keyboard_view.set_key_state('Backspace', 'pressed')
                        elif event.key == pygame.K_SPACE:
                            practice_engine.process_key("space")
                            keyboard_view.set_key_state('Space', 'pressed')
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            char = event.unicode
                            practice_engine.process_key(char)
                            # Determine correct/wrong for keyboard view
                            if practice_engine.current_word_idx < len(practice_engine.words):
                                word = practice_engine.words[practice_engine.current_word_idx]
                                # Last typed char index
                                ci = practice_engine.current_char_idx - 1
                                if 0 <= ci < len(word.chars):
                                    from model import CharState
                                    if word.chars[ci].state == CharState.CORRECT:
                                        keyboard_view.set_key_state(char.upper(), 'correct')
                                    else:
                                        keyboard_view.set_key_state(char.upper(), 'wrong')
                                else:
                                    keyboard_view.set_key_state(char.upper(), 'pressed')
                            else:
                                keyboard_view.set_key_state(char.upper(), 'pressed')

            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                if app_screen == AppScreenState.HOME_MENU:
                    _handle_home_mouse(mx, my, sw, sh, home_selected_idx, [])
                    # Check card item clicks
                    card_w, card_h = 420, 340
                    card_x = (sw - card_w) // 2
                    card_y = (sh - card_h) // 2
                    item_start_y = card_y + 60
                    item_h = 52
                    for i in range(HOME_ITEMS):
                        row_y = item_start_y + i * item_h
                        if card_x + 20 <= mx <= card_x + card_w - 20 and row_y <= my < row_y + item_h:
                            home_selected_idx = i
                            if i == 0:
                                app_screen = AppScreenState.TYPING_TEST
                                test_engine.reset()
                                reset_renderer_anims(renderer)
                            elif i == 1:
                                app_screen = AppScreenState.PRACTICE_MODE
                                practice_engine.reset()
                                reset_renderer_anims(renderer)
                                keyboard_view.key_states = {k: 'default' for k in keyboard_view.key_states}
                            elif i == 2:
                                app_screen = AppScreenState.LESSONS_MODE
                            elif i == 3:
                                app_screen = AppScreenState.STATS_VIEW
                            elif i == 4:
                                running = False
                            break

                elif app_screen == AppScreenState.STATS_VIEW:
                    # Click anywhere to go back
                    app_screen = AppScreenState.HOME_MENU

        # ── Resolve active engine after events (reflects state changes this frame)
        sw, sh = screen.get_size()
        if app_screen == AppScreenState.TYPING_TEST:
            active_engine = test_engine
        elif app_screen == AppScreenState.PRACTICE_MODE:
            active_engine = practice_engine
        else:
            active_engine = None

        nav_options = None
        if active_engine:
            nav_options = {
                'category': active_engine.test_category,
                'duration': active_engine.duration_sec,
                'word_count': active_engine.word_count_target,
                'mode': active_engine.input_mode,
                'punct': active_engine.use_punctuation,
                'nums': active_engine.use_numbers,
            }

        # ── Engine Updates ────────────────────────────────────────────────────
        if active_engine:
            active_engine.update()

        # Update keyboard target key highlight for practice mode
        if app_screen == AppScreenState.PRACTICE_MODE and not pause_open:
            _update_practice_keyboard_target(practice_engine, keyboard_view)

        # ── Render ────────────────────────────────────────────────────────────
        renderer.render(
            engine=active_engine,
            nav_options=nav_options,
            app_screen=app_screen,
            pause_open=pause_open,
            pause_selected_idx=pause_selected_idx,
            home_selected_idx=home_selected_idx,
            keyboard_view=keyboard_view,
        )

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


def _launch_home_selection(idx, app_screen_ref):
    """Stub — actual transition is done inline in main loop."""
    pass


def _handle_home_mouse(mx, my, sw, sh, selected, ref):
    pass


def _update_practice_keyboard_target(engine, keyboard_view):
    """Set the gold target key on the keyboard view based on current expected character."""
    if engine.state == GameState.FINISHED:
        keyboard_view.set_target_key(None)
        return
    if engine.current_word_idx < len(engine.words):
        word = engine.words[engine.current_word_idx]
        if engine.current_char_idx < len(word.target_text):
            target_char = word.target_text[engine.current_char_idx]
            keyboard_view.set_target_key(target_char.upper())
        else:
            keyboard_view.set_target_key('Space')
    else:
        keyboard_view.set_target_key(None)


def _handle_test_pause_keys(event, engine, renderer, pause_selected_idx_ref, pause_open_ref, app_screen_ref):
    """Handle keyboard events while the Typing Test pause menu is open."""
    # Test pause menu items: Mode Category(0), Target(1), Input Mode(2), Punctuation(3), Numbers(4),
    #                        Resume Test(5), Restart Test(6), Main Menu(7)
    num_items = 8

    if event.key in (pygame.K_UP, pygame.K_w):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] - 1) % num_items
    elif event.key in (pygame.K_DOWN, pygame.K_s):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] + 1) % num_items
    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE, pygame.K_RETURN):
        # Allow left/right (and space/enter) to change the currently-selected setting.
        # For setting items (0-4) treat space as left, return as right; arrow keys behave naturally.
        idx = pause_selected_idx_ref[0]
        if event.key == pygame.K_RIGHT or event.key == pygame.K_RETURN:
            dir = 1
        else:
            dir = -1

        if idx == 0:
            # Toggle category regardless of direction
            engine.test_category = TestCategory.WORDS if engine.test_category == TestCategory.TIME else TestCategory.TIME
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 1:
            if engine.test_category == TestCategory.TIME:
                durations = [15, 30, 60]
                ci = durations.index(engine.duration_sec) if engine.duration_sec in durations else 0
                engine.duration_sec = durations[(ci + dir) % len(durations)]
            else:
                counts = [10, 25, 50, 100]
                ci = counts.index(engine.word_count_target) if engine.word_count_target in counts else 0
                engine.word_count_target = counts[(ci + dir) % len(counts)]
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 2:
            modes = [InputMode.MODE_B, InputMode.MODE_A, InputMode.MODE_C]
            ci = modes.index(engine.input_mode)
            engine.input_mode = modes[(ci + dir) % len(modes)]
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 3:
            # Punctuation is a toggle; direction flips it
            engine.use_punctuation = not engine.use_punctuation
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 4:
            # Numbers is a toggle; direction flips it
            engine.use_numbers = not engine.use_numbers
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 5:  # Resume
            # For action items, space/enter/return should still act as selection (resume)
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
        elif idx == 6:  # Restart
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                engine.reset()
                reset_renderer_anims(renderer)
                pause_open_ref[0] = False
        elif idx == 7:  # Main Menu
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                app_screen_ref[0] = AppScreenState.HOME_MENU


def _handle_practice_pause_keys(event, engine, renderer, keyboard_view,
                                  pause_selected_idx_ref, pause_open_ref, app_screen_ref):
    """Handle keyboard events while the Practice Mode pause menu is open."""
    # Practice pause items: Word Count(0), Input Mode(1), Resume(2), Restart(3), Main Menu(4)
    num_items = 5

    if event.key in (pygame.K_UP, pygame.K_w):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] - 1) % num_items
    elif event.key in (pygame.K_DOWN, pygame.K_s):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] + 1) % num_items
    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE, pygame.K_RETURN):
        # Allow left/right (and space/enter) to change the currently-selected setting in practice pause
        idx = pause_selected_idx_ref[0]
        if event.key == pygame.K_RIGHT or event.key == pygame.K_RETURN:
            dir = 1
        else:
            dir = -1
        if idx == 0:  # Word Count
            counts = [10, 25, 50, 100]
            ci = counts.index(engine.word_count_target) if engine.word_count_target in counts else 0
            engine.word_count_target = counts[(ci + dir) % len(counts)]
            engine.reset()
            reset_renderer_anims(renderer)
            keyboard_view.key_states = {k: 'default' for k in keyboard_view.key_states}
        elif idx == 1:  # Input Mode
            modes = [InputMode.MODE_B, InputMode.MODE_A, InputMode.MODE_C]
            ci = modes.index(engine.input_mode)
            engine.input_mode = modes[(ci + dir) % len(modes)]
            engine.reset()
            reset_renderer_anims(renderer)
            keyboard_view.key_states = {k: 'default' for k in keyboard_view.key_states}
        elif idx == 2:  # Resume
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
        elif idx == 3:  # Restart
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                engine.reset()
                reset_renderer_anims(renderer)
                keyboard_view.key_states = {k: 'default' for k in keyboard_view.key_states}
                pause_open_ref[0] = False
        elif idx == 4:  # Main Menu
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                app_screen_ref[0] = AppScreenState.HOME_MENU


if __name__ == "__main__":
    main()

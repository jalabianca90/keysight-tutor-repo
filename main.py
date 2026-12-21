import sys
import pygame
from model import CharState, InputMode, TestCategory, AppScreenState
from engine import TypingEngine, GameState
from renderer import Renderer
from view import KeyboardView
import settings_manager
import stats_manager
import theme
import hub_ui
from practice_games import FallingWordsGame, FallingLettersGame, ComboSprintGame, KeyBurnerRankedState


def reset_renderer_anims(renderer):
    renderer.results_start_time = 0.0
    renderer.caret_move_start_time = 0.0
    renderer.scroll_start_time = 0.0
    renderer.scroll_curr_y = 0.0
    renderer.scroll_target_y = 0.0
    renderer.zen_alpha = 255.0


def _activate_home_item(idx, test_engine, practice_engine, renderer, keyboard_view):
    """Transition to the selected Home Hub destination. Returns (new_screen, keep_running)."""
    if idx == 0:  # Lessons
        return AppScreenState.LESSONS_MODE, True
    elif idx == 1:  # Practice Hub
        return AppScreenState.PRACTICE_HUB, True
    elif idx == 2:  # Evaluations
        test_engine.reset(target_error_keys=[])
        reset_renderer_anims(renderer)
        return AppScreenState.TYPING_TEST, True
    elif idx == 3:  # Stats
        return AppScreenState.STATS_VIEW, True
    elif idx == 4:  # Settings
        return AppScreenState.SETTINGS_VIEW, True
    elif idx == 5:  # Story Mode (placeholder — coming soon)
        return AppScreenState.HOME_MENU, True
    return AppScreenState.HOME_MENU, True


def _apply_nav_click(action, value, engine, renderer, keyboard_view=None, settings=None):
    """Apply a clickable top-nav pill selection and reset the active engine."""
    changed = False
    if action == "category" and engine.test_category != value:
        engine.test_category = value
        changed = True
    elif action == "duration" and engine.duration_sec != value:
        engine.duration_sec = value
        changed = True
    elif action == "word_count" and engine.word_count_target != value:
        engine.word_count_target = value
        changed = True
    elif action == "mode" and engine.input_mode != value:
        engine.input_mode = value
        if settings is not None:
            settings["default_input_mode"] = value
            settings_manager.save_settings(settings)
        changed = True
    elif action == "punct":
        engine.use_punctuation = not engine.use_punctuation
        if settings is not None:
            settings["use_punctuation"] = engine.use_punctuation
            settings_manager.save_settings(settings)
        changed = True
    elif action == "nums":
        engine.use_numbers = not engine.use_numbers
        if settings is not None:
            settings["use_numbers"] = engine.use_numbers
            settings_manager.save_settings(settings)
        changed = True
    elif action == "zones" and keyboard_view is not None:
        keyboard_view.show_finger_zones = not keyboard_view.show_finger_zones
        if settings is not None:
            settings["finger_zones"] = keyboard_view.show_finger_zones
            settings_manager.save_settings(settings)
    elif action == "finish_endless":
        engine.finish_now(log_result=True)
        return
    elif action == "heat" and keyboard_view is not None:
        keyboard_view.show_live_heatmap = not keyboard_view.show_live_heatmap
        if settings is not None:
            settings["live_heatmap"] = keyboard_view.show_live_heatmap
            settings_manager.save_settings(settings)

    if changed:
        engine.reset()
        reset_renderer_anims(renderer)
        if keyboard_view is not None:
            keyboard_view.clear_states()


def _apply_settings_action(idx, direction, settings, test_engine, practice_engine, renderer, keyboard_view):
    """Adjust a main Settings row. Returns 'feedback' to open submenu, True to go back, else False."""
    if idx == 0:  # Theme
        themes = theme.THEME_ORDER
        curr = settings.get("theme", "monkey_dark")
        ci = themes.index(curr) if curr in themes else 0
        new_theme = themes[(ci + direction) % len(themes)]
        settings["theme"] = new_theme
        theme.apply_theme(new_theme)
        renderer.refresh_theme()
        settings_manager.save_settings(settings)
    elif idx == 1:  # Visual Feedback submenu
        return "feedback"
    elif idx == 2:  # Zen Typing
        settings["zen_typing"] = not settings.get("zen_typing", False)
        if not settings["zen_typing"]:
            renderer.zen_alpha = 255.0
        settings_manager.save_settings(settings)
    elif idx == 3:  # Finger Zones
        new_val = not settings.get("finger_zones", False)
        settings["finger_zones"] = new_val
        keyboard_view.show_finger_zones = new_val
        settings_manager.save_settings(settings)
    elif idx == 4:  # Input Mode (Stop on Error first)
        modes = [InputMode.MODE_A, InputMode.MODE_B, InputMode.MODE_C]
        curr = settings.get("default_input_mode", InputMode.MODE_A)
        ci = modes.index(curr) if curr in modes else 0
        new_mode = modes[(ci + direction) % len(modes)]
        settings["default_input_mode"] = new_mode
        settings_manager.save_settings(settings)
        test_engine.input_mode = new_mode
        practice_engine.input_mode = new_mode
    elif idx == 5:  # Punctuation
        new_val = not settings.get("use_punctuation", False)
        settings["use_punctuation"] = new_val
        settings_manager.save_settings(settings)
        test_engine.use_punctuation = new_val
        practice_engine.use_punctuation = new_val
        test_engine.reset()
        practice_engine.reset()
        reset_renderer_anims(renderer)
        keyboard_view.clear_states()
    elif idx == 6:  # Numbers
        new_val = not settings.get("use_numbers", False)
        settings["use_numbers"] = new_val
        settings_manager.save_settings(settings)
        test_engine.use_numbers = new_val
        practice_engine.use_numbers = new_val
        test_engine.reset()
        practice_engine.reset()
        reset_renderer_anims(renderer)
        keyboard_view.clear_states()
    elif idx == 7:  # Back / Return
        return True
    return False


def _apply_feedback_settings_action(idx, direction, settings, keyboard_view):
    """Adjust a Visual Feedback submenu row. Returns True to return to Settings."""
    if idx == 0:  # Live Heat Borders
        new_val = not settings.get("live_heatmap", False)
        settings["live_heatmap"] = new_val
        keyboard_view.show_live_heatmap = new_val
    elif idx == 1:  # Heat Bars
        new_val = not settings.get("heat_bars", False)
        settings["heat_bars"] = new_val
        keyboard_view.show_heat_bars = new_val
    elif idx == 2:  # Correct Fade (ms after KEYUP)
        steps = [80, 180, 280, 420, 600]
        curr = int(settings.get("flash_release_ms", 280))
        ci = steps.index(curr) if curr in steps else 2
        new_val = steps[(ci + direction) % len(steps)]
        settings["flash_release_ms"] = new_val
        keyboard_view.flash_release_ms = new_val
    elif idx == 3:  # Wrong/Other Fade (ms after KEYUP)
        steps = [0, 60, 120, 200, 320]
        curr = int(settings.get("other_flash_release_ms", 0))
        ci = steps.index(curr) if curr in steps else 0
        new_val = steps[(ci + direction) % len(steps)]
        settings["other_flash_release_ms"] = new_val
        keyboard_view.other_flash_release_ms = new_val
    elif idx == 4:  # Pulse on Miss
        settings["pulse_target"] = not settings.get("pulse_target", False)
    elif idx == 5:  # Wrong-Key Shake
        settings["error_shake"] = not settings.get("error_shake", True)
    elif idx == 6:  # Caret Style
        styles = ["line", "block", "underline"]
        curr = settings.get("caret_style", "line")
        ci = styles.index(curr) if curr in styles else 0
        settings["caret_style"] = styles[(ci + direction) % len(styles)]
    elif idx == 7:  # Back to Settings
        return True
    settings_manager.save_settings(settings)
    return False


def _pygame_key_to_keycap(key):
    """Map a pygame key constant (used on KEYUP) to the matching KEYBOARD_LAYOUT key ID."""
    special = {
        pygame.K_SPACE: 'Space',
        pygame.K_BACKSPACE: 'Backspace',
        pygame.K_RETURN: 'Enter',
        pygame.K_TAB: 'Tab',
        pygame.K_CAPSLOCK: 'Caps',
        pygame.K_LSHIFT: 'LShift',
        pygame.K_RSHIFT: 'RShift',
    }
    if key in special:
        return special[key]
    name = pygame.key.name(key)
    if len(name) == 1:
        return name.upper()
    return name


def _get_results_actions(engine, include_practice_hub=False):
    """Return ordered action ids currently shown on the Results modal."""
    has_weak = any(k != "[overflow]" for k in engine.error_map.keys()) if engine.error_map else False
    actions = []
    if has_weak:
        actions.append("weak_keys")
    actions.append("restart")
    if include_practice_hub:
        actions.append("practice_hub")
    actions.append("menu")
    return actions


def _extract_weak_keys(engine):
    return [
        k for k, _ in sorted(
            [(k, d) for k, d in engine.error_map.items() if k != "[overflow]"],
            key=lambda item: sum(item[1].values()),
            reverse=True,
        )[:5]
    ]


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("KeySight - Visual Typing Tutor")
    clock = pygame.time.Clock()

    # ── Settings ─────────────────────────────────────────────────────────────
    settings = settings_manager.load_settings()
    theme.apply_theme(settings.get("theme", "monkey_dark"))

    # ── Engines ──────────────────────────────────────────────────────────────
    test_engine = TypingEngine(
        test_category=TestCategory.TIME,
        duration_sec=15,
        word_count_target=25,
        input_mode=settings["default_input_mode"],
        use_punctuation=settings["use_punctuation"],
        use_numbers=settings["use_numbers"],
    )
    practice_engine = TypingEngine(
        test_category=TestCategory.WORDS,
        duration_sec=15,
        word_count_target=25,
        input_mode=settings["default_input_mode"],
        use_punctuation=settings["use_punctuation"],
        use_numbers=settings["use_numbers"],
    )

    renderer = Renderer(screen)
    keyboard_view = KeyboardView(screen)
    keyboard_view.show_finger_zones = settings.get("finger_zones", False)
    keyboard_view.show_live_heatmap = settings.get("live_heatmap", False)
    keyboard_view.show_heat_bars = settings.get("heat_bars", False)
    keyboard_view.flash_release_ms = settings.get("flash_release_ms", 280)
    keyboard_view.other_flash_release_ms = settings.get("other_flash_release_ms", 0)

    # ── Practice Games ───────────────────────────────────────────────────────
    key_burner_ranked = KeyBurnerRankedState()
    falling_game = FallingWordsGame()
    falling_letters_game = FallingLettersGame()
    combo_game = ComboSprintGame(duration_sec=30)

    # ── Application State ─────────────────────────────────────────────────────
    app_screen = AppScreenState.HOME_MENU
    home_selected_idx = 0  # -1 focuses top-left Exit button; 0..5 are 2x3 module cards
    home_last_card_idx = 0
    HOME_ITEMS = 6
    HOME_COLS = 3

    practice_hub_spec = hub_ui.build_practice_hub_spec(scores=stats_manager.load_practice_scores())
    practice_hub_selected_idx = 0
    practice_hub_mode_focus = False
    practice_hub_modes = {
        "key_burner": "endless",
        "falling_words": "endless",
        "falling_letters": "endless",
        "combo_sprint": "endless",
    }
    practice_hub_hitboxes = {
        "back_rect": None,
        "hero_start_rect": None,
        "hero_endless_rect": None,
        "hero_ranked_rect": None,
        "cards": [],
        "cols": 3,
    }
    game_gameover_selected_idx = 0

    pause_open = False
    pause_selected_idx = 0

    settings_selected_idx = 0
    SETTINGS_ITEMS = 8
    settings_return_screen = AppScreenState.HOME_MENU
    settings_from_pause = False

    feedback_selected_idx = 0
    FEEDBACK_ITEMS = 8

    results_selected_idx = 0
    last_seen_finished = False

    stats_cache = None
    stats_tab_idx = 0
    STATS_TABS = 3

    def _get_history_weak_keys(limit=6):
        summary = stats_manager.compute_stats_summary()
        keys = [k.lower() for k, _ in summary.get("top_errors", []) if len(k) == 1 and k.isalpha()]
        return keys[:limit]

    def open_practice_hub():
        nonlocal app_screen, practice_hub_spec, practice_hub_selected_idx, practice_hub_mode_focus, pause_open
        pause_open = False
        practice_hub_mode_focus = False
        key_burner_ranked.active = False
        practice_hub_spec = hub_ui.build_practice_hub_spec(scores=stats_manager.load_practice_scores())
        n_items = len(hub_ui.flatten_hub_items(practice_hub_spec))
        practice_hub_selected_idx = max(0, min(practice_hub_selected_idx, max(0, n_items - 1)))
        app_screen = AppScreenState.PRACTICE_HUB

    def launch_practice_item(item_id, mode="endless"):
        nonlocal app_screen, pause_open, practice_hub_mode_focus, game_gameover_selected_idx
        pause_open = False
        practice_hub_mode_focus = False
        game_gameover_selected_idx = 0
        if item_id == "key_burner":
            practice_engine.test_category = TestCategory.ENDLESS
            practice_engine.reset(target_error_keys=[])
            reset_renderer_anims(renderer)
            keyboard_view.clear_states()
            key_burner_ranked.reset(active=(mode == "ranked"))
            app_screen = AppScreenState.PRACTICE_MODE
        elif item_id == "falling_words":
            falling_game.reset(mode=mode)
            app_screen = AppScreenState.PRACTICE_FALLING_WORDS
        elif item_id == "falling_letters":
            falling_letters_game.reset(mode=mode, keyboard_view=keyboard_view)
            app_screen = AppScreenState.PRACTICE_FALLING_LETTERS
        elif item_id == "combo_sprint":
            combo_game.reset(mode=mode)
            app_screen = AppScreenState.PRACTICE_COMBO_SPRINT

    def open_stats():
        nonlocal app_screen, stats_cache, stats_tab_idx
        stats_cache = stats_manager.compute_stats_summary()
        stats_tab_idx = 0
        app_screen = AppScreenState.STATS_VIEW

    def open_settings(from_pause=False):
        nonlocal app_screen, settings_return_screen, settings_from_pause, settings_selected_idx
        settings_return_screen = app_screen
        settings_from_pause = from_pause
        settings_selected_idx = 0
        app_screen = AppScreenState.SETTINGS_VIEW

    def close_settings():
        nonlocal app_screen, pause_open
        app_screen = settings_return_screen
        pause_open = settings_from_pause

    running = True
    while running:
        mouse_pos = pygame.mouse.get_pos()

        # ── Event Loop ────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                renderer.screen = screen
                keyboard_view.screen = screen

            elif event.type == pygame.MOUSEMOTION:
                mx, my = event.pos
                if app_screen == AppScreenState.HOME_MENU:
                    if renderer.home_exit_rect and renderer.home_exit_rect.collidepoint(mx, my):
                        home_selected_idx = -1
                    else:
                        for rect, idx in renderer.home_item_rects:
                            if rect.collidepoint(mx, my):
                                home_selected_idx = idx
                                home_last_card_idx = idx
                                break
                elif app_screen == AppScreenState.PRACTICE_HUB:
                    back_r = practice_hub_hitboxes.get("back_rect")
                    if back_r and back_r.collidepoint(mx, my) and not practice_hub_mode_focus:
                        practice_hub_selected_idx = -1
                elif app_screen == AppScreenState.PRACTICE_FALLING_WORDS:
                    if pause_open:
                        for rect, idx in falling_game.pause_item_rects:
                            if rect.collidepoint(mx, my):
                                pause_selected_idx = idx
                                break
                    elif falling_game.is_game_over:
                        for i, (rect, _) in enumerate(falling_game.gameover_button_rects):
                            if rect.collidepoint(mx, my):
                                game_gameover_selected_idx = i
                                break
                elif app_screen == AppScreenState.PRACTICE_FALLING_LETTERS:
                    if pause_open:
                        for rect, idx in falling_letters_game.pause_item_rects:
                            if rect.collidepoint(mx, my):
                                pause_selected_idx = idx
                                break
                    elif falling_letters_game.is_game_over:
                        for i, (rect, _) in enumerate(falling_letters_game.gameover_button_rects):
                            if rect.collidepoint(mx, my):
                                game_gameover_selected_idx = i
                                break

                elif app_screen == AppScreenState.PRACTICE_COMBO_SPRINT:
                    if pause_open:
                        for rect, idx in combo_game.pause_item_rects:
                            if rect.collidepoint(mx, my):
                                pause_selected_idx = idx
                                break
                    elif combo_game.is_finished:
                        for i, (rect, _) in enumerate(combo_game.gameover_button_rects):
                            if rect.collidepoint(mx, my):
                                game_gameover_selected_idx = i
                                break
                elif app_screen == AppScreenState.SETTINGS_VIEW:
                    for rect, idx in renderer.settings_item_rects:
                        if rect.collidepoint(mx, my):
                            settings_selected_idx = idx
                            break
                elif app_screen == AppScreenState.FEEDBACK_SETTINGS_VIEW:
                    for rect, idx in renderer.feedback_item_rects:
                        if rect.collidepoint(mx, my):
                            feedback_selected_idx = idx
                            break
                elif app_screen in (AppScreenState.TYPING_TEST, AppScreenState.PRACTICE_MODE) and not pause_open:
                    curr_eng = test_engine if app_screen == AppScreenState.TYPING_TEST else practice_engine
                    if curr_eng.state == GameState.FINISHED:
                        for i, (rect, _) in enumerate(renderer.results_button_rects):
                            if rect.collidepoint(mx, my):
                                results_selected_idx = i
                                break
                elif pause_open:
                    for rect, idx in renderer.pause_item_rects:
                        if rect.collidepoint(mx, my):
                            pause_selected_idx = idx
                            break

            elif event.type == pygame.KEYUP:
                if app_screen in (AppScreenState.PRACTICE_MODE, AppScreenState.PRACTICE_FALLING_LETTERS):
                    keycap = _pygame_key_to_keycap(event.key)
                    if keycap:
                        keyboard_view.release_key(keycap)

            elif event.type == pygame.KEYDOWN:

                # ── HOME MENU ─────────────────────────────────────────────────
                if app_screen == AppScreenState.HOME_MENU:
                    if home_selected_idx == -1:
                        # Top-left Exit button focused
                        if event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                            home_selected_idx = home_last_card_idx % HOME_COLS
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                            running = False
                    else:
                        if event.key == pygame.K_ESCAPE:
                            home_selected_idx = -1
                        elif event.key == pygame.K_TAB:
                            home_last_card_idx = home_selected_idx
                            home_selected_idx = -1
                        elif event.key in (pygame.K_LEFT, pygame.K_a):
                            home_selected_idx = (home_selected_idx - 1) % HOME_ITEMS
                            home_last_card_idx = home_selected_idx
                        elif event.key in (pygame.K_RIGHT, pygame.K_d):
                            home_selected_idx = (home_selected_idx + 1) % HOME_ITEMS
                            home_last_card_idx = home_selected_idx
                        elif event.key in (pygame.K_UP, pygame.K_w):
                            if home_selected_idx < HOME_COLS:
                                home_last_card_idx = home_selected_idx
                                home_selected_idx = -1
                            else:
                                home_selected_idx -= HOME_COLS
                                home_last_card_idx = home_selected_idx
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            if home_selected_idx + HOME_COLS < HOME_ITEMS:
                                home_selected_idx += HOME_COLS
                            else:
                                home_selected_idx -= HOME_COLS
                            home_last_card_idx = home_selected_idx
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if home_selected_idx == 1:
                                open_practice_hub()
                            elif home_selected_idx == 3:
                                open_stats()
                            elif home_selected_idx == 4:
                                open_settings(from_pause=False)
                            else:
                                app_screen, running = _activate_home_item(
                                    home_selected_idx, test_engine, practice_engine, renderer, keyboard_view
                                )

                # ── PRACTICE HUB ──────────────────────────────────────────────
                elif app_screen == AppScreenState.PRACTICE_HUB:
                    hub_items = hub_ui.flatten_hub_items(practice_hub_spec)
                    n_hub = len(hub_items)
                    cols = practice_hub_hitboxes.get("cols", 3)
                    sel_item = hub_items[practice_hub_selected_idx] if 0 <= practice_hub_selected_idx < n_hub else None

                    if practice_hub_selected_idx == -1:
                        # Top-left '← Menu' button focused
                        if event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                            practice_hub_selected_idx = 0
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_BACKSPACE):
                            app_screen = AppScreenState.HOME_MENU
                    elif practice_hub_mode_focus and sel_item is not None:
                        sid = sel_item["id"]
                        if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                            practice_hub_mode_focus = False
                        elif event.key in (pygame.K_LEFT, pygame.K_a):
                            practice_hub_modes[sid] = "endless"
                        elif event.key in (pygame.K_RIGHT, pygame.K_d):
                            practice_hub_modes[sid] = "ranked"
                        elif event.key in (pygame.K_SPACE, pygame.K_TAB):
                            curr_m = practice_hub_modes.get(sid, "endless")
                            practice_hub_modes[sid] = "ranked" if curr_m == "endless" else "endless"
                        elif event.key in (pygame.K_UP, pygame.K_w) and n_hub:
                            practice_hub_mode_focus = False
                            if practice_hub_selected_idx < cols:
                                practice_hub_selected_idx = -1
                            else:
                                practice_hub_selected_idx -= cols
                        elif event.key in (pygame.K_DOWN, pygame.K_s) and n_hub:
                            practice_hub_mode_focus = False
                            practice_hub_selected_idx = (practice_hub_selected_idx + cols) % n_hub
                        elif event.key == pygame.K_RETURN:
                            if sel_item.get("playable", False):
                                launch_practice_item(sid, mode=practice_hub_modes.get(sid, "endless"))
                            else:
                                practice_hub_mode_focus = False
                    else:
                        if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                            app_screen = AppScreenState.HOME_MENU
                        elif event.key in (pygame.K_LEFT, pygame.K_a) and n_hub:
                            practice_hub_selected_idx = (practice_hub_selected_idx - 1) % n_hub
                        elif event.key in (pygame.K_RIGHT, pygame.K_d) and n_hub:
                            practice_hub_selected_idx = (practice_hub_selected_idx + 1) % n_hub
                        elif event.key in (pygame.K_UP, pygame.K_w) and n_hub:
                            if practice_hub_selected_idx < cols:
                                practice_hub_selected_idx = -1
                            else:
                                practice_hub_selected_idx -= cols
                        elif event.key in (pygame.K_DOWN, pygame.K_s) and n_hub:
                            practice_hub_selected_idx = (practice_hub_selected_idx + cols) % n_hub
                        elif event.key in (pygame.K_SPACE, pygame.K_TAB) and sel_item is not None:
                            if sel_item.get("has_modes", sel_item.get("playable", False)):
                                sid = sel_item["id"]
                                curr_m = practice_hub_modes.get(sid, "endless")
                                practice_hub_modes[sid] = "ranked" if curr_m == "endless" else "endless"
                        elif event.key == pygame.K_RETURN and sel_item is not None:
                            if sel_item.get("has_modes", sel_item.get("playable", False)):
                                practice_hub_mode_focus = True

                # ── STATS VIEW ────────────────────────────────────────────────
                elif app_screen == AppScreenState.STATS_VIEW:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        app_screen = AppScreenState.HOME_MENU
                    elif event.key == pygame.K_LEFT:
                        stats_tab_idx = (stats_tab_idx - 1) % STATS_TABS
                    elif event.key in (pygame.K_RIGHT, pygame.K_TAB):
                        stats_tab_idx = (stats_tab_idx + 1) % STATS_TABS

                # ── SETTINGS VIEW ─────────────────────────────────────────────
                elif app_screen == AppScreenState.SETTINGS_VIEW:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        settings_manager.save_settings(settings)
                        close_settings()
                    elif event.key == pygame.K_RETURN:
                        if settings_selected_idx == 1:
                            feedback_selected_idx = 0
                            app_screen = AppScreenState.FEEDBACK_SETTINGS_VIEW
                        else:
                            settings_manager.save_settings(settings)
                            close_settings()
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        settings_selected_idx = (settings_selected_idx - 1) % SETTINGS_ITEMS
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        settings_selected_idx = (settings_selected_idx + 1) % SETTINGS_ITEMS
                    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE):
                        direction = 1 if event.key in (pygame.K_RIGHT, pygame.K_SPACE) else -1
                        res = _apply_settings_action(
                            settings_selected_idx, direction, settings,
                            test_engine, practice_engine, renderer, keyboard_view
                        )
                        if res == "feedback":
                            feedback_selected_idx = 0
                            app_screen = AppScreenState.FEEDBACK_SETTINGS_VIEW
                        elif res is True:
                            close_settings()

                # ── VISUAL FEEDBACK SUBMENU ───────────────────────────────────
                elif app_screen == AppScreenState.FEEDBACK_SETTINGS_VIEW:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN):
                        settings_manager.save_settings(settings)
                        app_screen = AppScreenState.SETTINGS_VIEW
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        feedback_selected_idx = (feedback_selected_idx - 1) % FEEDBACK_ITEMS
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        feedback_selected_idx = (feedback_selected_idx + 1) % FEEDBACK_ITEMS
                    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE):
                        direction = 1 if event.key in (pygame.K_RIGHT, pygame.K_SPACE) else -1
                        if _apply_feedback_settings_action(feedback_selected_idx, direction, settings, keyboard_view):
                            app_screen = AppScreenState.SETTINGS_VIEW

                # ── LESSONS MODE ──────────────────────────────────────────────
                elif app_screen == AppScreenState.LESSONS_MODE:
                    if event.key == pygame.K_ESCAPE:
                        if not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                        else:
                            pause_open = False
                    elif pause_open:
                        num_items = 3  # Resume, Settings, Main Menu
                        if event.key in (pygame.K_UP, pygame.K_w):
                            pause_selected_idx = (pause_selected_idx - 1) % num_items
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            pause_selected_idx = (pause_selected_idx + 1) % num_items
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if pause_selected_idx == 0:
                                pause_open = False
                            elif pause_selected_idx == 1:
                                open_settings(from_pause=True)
                            elif pause_selected_idx == 2:
                                pause_open = False
                                app_screen = AppScreenState.HOME_MENU

                # ── EVALUATIONS (TYPING TEST) ─────────────────────────────────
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
                        opened_settings = _handle_test_pause_keys(
                            event.key, test_engine, renderer, _psi_ref, _po_ref, _as_ref
                        )
                        pause_selected_idx = _psi_ref[0]
                        pause_open = _po_ref[0]
                        app_screen = _as_ref[0]
                        if opened_settings:
                            open_settings(from_pause=True)
                        elif not pause_open and app_screen == AppScreenState.TYPING_TEST:
                            test_engine.resume()

                    elif test_engine.state == GameState.FINISHED:
                        actions = _get_results_actions(test_engine)
                        results_selected_idx = max(0, min(results_selected_idx, len(actions) - 1))
                        if event.key == pygame.K_LEFT:
                            results_selected_idx = (results_selected_idx - 1) % len(actions)
                        elif event.key == pygame.K_RIGHT:
                            results_selected_idx = (results_selected_idx + 1) % len(actions)
                        elif event.key == pygame.K_TAB:
                            test_engine.reset()
                            reset_renderer_anims(renderer)
                        elif event.key == pygame.K_w and "weak_keys" in actions:
                            practice_engine.reset(target_error_keys=_extract_weak_keys(test_engine))
                            reset_renderer_anims(renderer)
                            keyboard_view.clear_states()
                            app_screen = AppScreenState.PRACTICE_MODE
                        elif event.key == pygame.K_m:
                            app_screen = AppScreenState.HOME_MENU
                        elif event.key == pygame.K_RETURN:
                            act = actions[results_selected_idx]
                            if act == "restart":
                                test_engine.reset()
                                reset_renderer_anims(renderer)
                            elif act == "weak_keys":
                                practice_engine.reset(target_error_keys=_extract_weak_keys(test_engine))
                                reset_renderer_anims(renderer)
                                keyboard_view.clear_states()
                                app_screen = AppScreenState.PRACTICE_MODE
                            elif act == "menu":
                                app_screen = AppScreenState.HOME_MENU

                    else:
                        if event.key == pygame.K_TAB:
                            test_engine.reset()
                            reset_renderer_anims(renderer)
                        elif event.key == pygame.K_BACKSPACE:
                            test_engine.process_key("backspace")
                        elif event.key == pygame.K_SPACE:
                            test_engine.process_key("space")
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            exp_c = None
                            if test_engine.current_word_idx < len(test_engine.words):
                                w_b = test_engine.words[test_engine.current_word_idx]
                                if test_engine.current_char_idx < len(w_b.target_text):
                                    exp_c = w_b.target_text[test_engine.current_char_idx]
                            test_engine.process_key(event.unicode)
                            if exp_c is not None and event.unicode != exp_c:
                                renderer.trigger_error_shake()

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
                        opened_settings = _handle_practice_pause_keys(
                            event.key, practice_engine, renderer, keyboard_view, _psi_ref, _po_ref, _as_ref,
                            key_burner_ranked=key_burner_ranked,
                        )
                        pause_selected_idx = _psi_ref[0]
                        pause_open = _po_ref[0]
                        app_screen = _as_ref[0]
                        if app_screen == AppScreenState.PRACTICE_HUB:
                            open_practice_hub()
                        elif opened_settings:
                            open_settings(from_pause=True)
                        elif not pause_open and app_screen == AppScreenState.PRACTICE_MODE:
                            practice_engine.resume()

                    elif practice_engine.state == GameState.FINISHED:
                        actions = _get_results_actions(practice_engine, include_practice_hub=True)
                        results_selected_idx = max(0, min(results_selected_idx, len(actions) - 1))
                        if event.key == pygame.K_LEFT:
                            results_selected_idx = (results_selected_idx - 1) % len(actions)
                        elif event.key == pygame.K_RIGHT:
                            results_selected_idx = (results_selected_idx + 1) % len(actions)
                        elif event.key == pygame.K_TAB:
                            practice_engine.reset()
                            reset_renderer_anims(renderer)
                            keyboard_view.clear_states()
                            if key_burner_ranked.active:
                                key_burner_ranked.reset(active=True)
                        elif event.key == pygame.K_w and "weak_keys" in actions:
                            key_burner_ranked.active = False
                            practice_engine.reset(target_error_keys=_extract_weak_keys(practice_engine))
                            reset_renderer_anims(renderer)
                            keyboard_view.clear_states()
                        elif event.key == pygame.K_p:
                            open_practice_hub()
                        elif event.key == pygame.K_m:
                            key_burner_ranked.active = False
                            app_screen = AppScreenState.HOME_MENU
                        elif event.key == pygame.K_RETURN:
                            act = actions[results_selected_idx]
                            if act == "restart":
                                practice_engine.reset()
                                reset_renderer_anims(renderer)
                                keyboard_view.clear_states()
                                if key_burner_ranked.active:
                                    key_burner_ranked.reset(active=True)
                            elif act == "weak_keys":
                                key_burner_ranked.active = False
                                practice_engine.reset(target_error_keys=_extract_weak_keys(practice_engine))
                                reset_renderer_anims(renderer)
                                keyboard_view.clear_states()
                            elif act == "practice_hub":
                                open_practice_hub()
                            elif act == "menu":
                                key_burner_ranked.active = False
                                app_screen = AppScreenState.HOME_MENU

                    else:
                        if event.key == pygame.K_TAB:
                            practice_engine.reset()
                            reset_renderer_anims(renderer)
                            keyboard_view.clear_states()
                            if key_burner_ranked.active:
                                key_burner_ranked.reset(active=True)
                        elif event.key == pygame.K_BACKSPACE:
                            practice_engine.process_key("backspace")
                            keyboard_view.set_key_state('Backspace', 'pressed')
                        elif event.key == pygame.K_SPACE:
                            prev_w_idx = practice_engine.current_word_idx
                            practice_engine.process_key("space")
                            keyboard_view.set_key_state('Space', 'pressed')
                            if key_burner_ranked.active and practice_engine.current_word_idx > prev_w_idx:
                                key_burner_ranked.on_word_complete()
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            char = event.unicode
                            expected_char = None
                            if practice_engine.current_word_idx < len(practice_engine.words):
                                w_before = practice_engine.words[practice_engine.current_word_idx]
                                if practice_engine.current_char_idx < len(w_before.target_text):
                                    expected_char = w_before.target_text[practice_engine.current_char_idx]

                            practice_engine.process_key(char)

                            if expected_char is not None:
                                is_hit = (char == expected_char)
                                prev_heat = keyboard_view.get_key_heat(expected_char)
                                keyboard_view.record_key_heat(expected_char, is_hit)
                                new_heat = keyboard_view.get_key_heat(expected_char)
                                practice_engine.sync_heat_weights(keyboard_view.session_heat)
                                keyboard_view.set_key_state(char, 'correct' if is_hit else 'wrong')
                                if not is_hit:
                                    renderer.trigger_error_shake()
                                if key_burner_ranked.active:
                                    depleted = key_burner_ranked.on_keystroke(
                                        expected_char, is_hit, prev_heat, new_heat, keyboard_view.session_heat
                                    )
                                    if depleted:
                                        practice_engine.finish_now(log_result=True)
                            else:
                                keyboard_view.set_key_state(char, 'pressed')

                # ── PRACTICE: FALLING WORDS GAME ──────────────────────────────
                elif app_screen == AppScreenState.PRACTICE_FALLING_WORDS:
                    if event.key == pygame.K_ESCAPE:
                        if falling_game.is_game_over:
                            open_practice_hub()
                        elif not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                            falling_game.pause()
                        else:
                            pause_open = False
                            falling_game.resume()
                    elif pause_open:
                        labels = falling_game.pause_labels
                        num_items = len(labels)
                        if event.key in (pygame.K_UP, pygame.K_w):
                            pause_selected_idx = (pause_selected_idx - 1) % num_items
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            pause_selected_idx = (pause_selected_idx + 1) % num_items
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            choice = labels[pause_selected_idx] if 0 <= pause_selected_idx < num_items else ""
                            if choice == "Finish & Summary":
                                pause_open = False
                                falling_game.finish_now()
                            elif choice == "Resume":
                                pause_open = False
                                falling_game.resume()
                            elif choice == "Restart":
                                pause_open = False
                                falling_game.reset()
                            elif choice == "Settings":
                                open_settings(from_pause=True)
                            elif choice == "Practice Hub":
                                open_practice_hub()
                            elif choice == "Main Menu":
                                pause_open = False
                                app_screen = AppScreenState.HOME_MENU
                    elif falling_game.is_game_over:
                        if event.key == pygame.K_LEFT:
                            game_gameover_selected_idx = (game_gameover_selected_idx - 1) % 3
                        elif event.key == pygame.K_RIGHT:
                            game_gameover_selected_idx = (game_gameover_selected_idx + 1) % 3
                        elif event.key == pygame.K_TAB:
                            falling_game.reset()
                            game_gameover_selected_idx = 0
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if game_gameover_selected_idx == 0:
                                falling_game.reset()
                                game_gameover_selected_idx = 0
                            elif game_gameover_selected_idx == 1:
                                open_practice_hub()
                            elif game_gameover_selected_idx == 2:
                                app_screen = AppScreenState.HOME_MENU
                    else:
                        if event.key == pygame.K_TAB:
                            falling_game.reset()
                        elif event.key == pygame.K_BACKSPACE:
                            falling_game.process_key("backspace")
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            falling_game.process_key(event.unicode)

                # ── PRACTICE: FALLING LETTERS (3-COLUMN) ──────────────────────
                elif app_screen == AppScreenState.PRACTICE_FALLING_LETTERS:
                    if event.key == pygame.K_ESCAPE:
                        if falling_letters_game.is_game_over:
                            open_practice_hub()
                        elif not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                            falling_letters_game.pause()
                        else:
                            pause_open = False
                            falling_letters_game.resume()
                    elif pause_open:
                        labels = falling_letters_game.pause_labels
                        num_items = len(labels)
                        if event.key in (pygame.K_UP, pygame.K_w):
                            pause_selected_idx = (pause_selected_idx - 1) % num_items
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            pause_selected_idx = (pause_selected_idx + 1) % num_items
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            choice = labels[pause_selected_idx] if 0 <= pause_selected_idx < num_items else ""
                            if choice == "Finish & Summary":
                                pause_open = False
                                falling_letters_game.finish_now()
                            elif choice == "Resume":
                                pause_open = False
                                falling_letters_game.resume()
                            elif choice == "Restart":
                                pause_open = False
                                falling_letters_game.reset(keyboard_view=keyboard_view)
                            elif choice == "Settings":
                                open_settings(from_pause=True)
                            elif choice == "Practice Hub":
                                open_practice_hub()
                            elif choice == "Main Menu":
                                pause_open = False
                                app_screen = AppScreenState.HOME_MENU
                    elif falling_letters_game.is_game_over:
                        if event.key == pygame.K_LEFT:
                            game_gameover_selected_idx = (game_gameover_selected_idx - 1) % 3
                        elif event.key == pygame.K_RIGHT:
                            game_gameover_selected_idx = (game_gameover_selected_idx + 1) % 3
                        elif event.key == pygame.K_TAB:
                            falling_letters_game.reset(keyboard_view=keyboard_view)
                            game_gameover_selected_idx = 0
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if game_gameover_selected_idx == 0:
                                falling_letters_game.reset(keyboard_view=keyboard_view)
                                game_gameover_selected_idx = 0
                            elif game_gameover_selected_idx == 1:
                                open_practice_hub()
                            elif game_gameover_selected_idx == 2:
                                app_screen = AppScreenState.HOME_MENU
                    else:
                        if event.key == pygame.K_TAB:
                            falling_letters_game.reset(keyboard_view=keyboard_view)
                        elif event.key == pygame.K_LEFTBRACKET and falling_letters_game.mode == "endless":
                            falling_letters_game.step_endless_speed(-1)
                        elif event.key == pygame.K_RIGHTBRACKET and falling_letters_game.mode == "endless":
                            falling_letters_game.step_endless_speed(1)
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            falling_letters_game.process_key(event.unicode, keyboard_view=keyboard_view)

                # ── PRACTICE: COMBO STREAK SPRINT ─────────────────────────────
                elif app_screen == AppScreenState.PRACTICE_COMBO_SPRINT:
                    if event.key == pygame.K_ESCAPE:
                        if combo_game.is_finished:
                            open_practice_hub()
                        elif not pause_open:
                            pause_open = True
                            pause_selected_idx = 0
                            combo_game.pause()
                        else:
                            pause_open = False
                            combo_game.resume()
                    elif pause_open:
                        labels = combo_game.pause_labels
                        num_items = len(labels)
                        if event.key in (pygame.K_UP, pygame.K_w):
                            pause_selected_idx = (pause_selected_idx - 1) % num_items
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            pause_selected_idx = (pause_selected_idx + 1) % num_items
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            choice = labels[pause_selected_idx] if 0 <= pause_selected_idx < num_items else ""
                            if choice == "Finish & Summary":
                                pause_open = False
                                combo_game.finish_now()
                            elif choice == "Resume":
                                pause_open = False
                                combo_game.resume()
                            elif choice == "Restart":
                                pause_open = False
                                combo_game.reset()
                            elif choice == "Settings":
                                open_settings(from_pause=True)
                            elif choice == "Practice Hub":
                                open_practice_hub()
                            elif choice == "Main Menu":
                                pause_open = False
                                app_screen = AppScreenState.HOME_MENU
                    elif combo_game.is_finished:
                        if event.key == pygame.K_LEFT:
                            game_gameover_selected_idx = (game_gameover_selected_idx - 1) % 3
                        elif event.key == pygame.K_RIGHT:
                            game_gameover_selected_idx = (game_gameover_selected_idx + 1) % 3
                        elif event.key == pygame.K_TAB:
                            combo_game.reset()
                            game_gameover_selected_idx = 0
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if game_gameover_selected_idx == 0:
                                combo_game.reset()
                                game_gameover_selected_idx = 0
                            elif game_gameover_selected_idx == 1:
                                open_practice_hub()
                            elif game_gameover_selected_idx == 2:
                                app_screen = AppScreenState.HOME_MENU
                    else:
                        if event.key == pygame.K_TAB:
                            combo_game.reset()
                        elif event.key == pygame.K_SPACE:
                            combo_game.process_key("space")
                        elif event.key == pygame.K_BACKSPACE:
                            combo_game.process_key("backspace")
                        elif event.unicode and len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            combo_game.process_key(event.unicode)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos

                if app_screen == AppScreenState.HOME_MENU:
                    if renderer.home_exit_rect and renderer.home_exit_rect.collidepoint(mx, my):
                        running = False
                    else:
                        for rect, idx in renderer.home_item_rects:
                            if rect.collidepoint(mx, my):
                                home_selected_idx = idx
                                home_last_card_idx = idx
                                if idx == 1:
                                    open_practice_hub()
                                elif idx == 3:
                                    open_stats()
                                elif idx == 4:
                                    open_settings(from_pause=False)
                                else:
                                    app_screen, running = _activate_home_item(
                                        idx, test_engine, practice_engine, renderer, keyboard_view
                                    )
                                break

                elif app_screen == AppScreenState.PRACTICE_HUB:
                    hub_items = hub_ui.flatten_hub_items(practice_hub_spec)
                    sel_item = hub_items[practice_hub_selected_idx] if 0 <= practice_hub_selected_idx < len(hub_items) else None
                    back_r = practice_hub_hitboxes.get("back_rect")
                    hero_start_r = practice_hub_hitboxes.get("hero_start_rect")
                    hero_end_r = practice_hub_hitboxes.get("hero_endless_rect")
                    hero_rnk_r = practice_hub_hitboxes.get("hero_ranked_rect")

                    if back_r and back_r.collidepoint(mx, my):
                        practice_hub_mode_focus = False
                        app_screen = AppScreenState.HOME_MENU
                    elif hero_end_r and hero_end_r.collidepoint(mx, my) and sel_item is not None:
                        practice_hub_modes[sel_item["id"]] = "endless"
                        practice_hub_mode_focus = True
                    elif hero_rnk_r and hero_rnk_r.collidepoint(mx, my) and sel_item is not None:
                        practice_hub_modes[sel_item["id"]] = "ranked"
                        practice_hub_mode_focus = True
                    elif hero_start_r and hero_start_r.collidepoint(mx, my) and sel_item is not None:
                        if sel_item.get("playable", False):
                            sid = sel_item["id"]
                            launch_practice_item(sid, mode=practice_hub_modes.get(sid, "endless"))
                    else:
                        for card in practice_hub_hitboxes.get("cards", []):
                            if card["endless_rect"] and card["endless_rect"].collidepoint(mx, my):
                                practice_hub_selected_idx = card["idx"]
                                practice_hub_modes[card["id"]] = "endless"
                                practice_hub_mode_focus = True
                                break
                            if card["ranked_rect"] and card["ranked_rect"].collidepoint(mx, my):
                                practice_hub_selected_idx = card["idx"]
                                practice_hub_modes[card["id"]] = "ranked"
                                practice_hub_mode_focus = True
                                break
                            if card["rect"].collidepoint(mx, my):
                                if (
                                    practice_hub_selected_idx == card["idx"]
                                    and practice_hub_mode_focus
                                    and card["playable"]
                                ):
                                    launch_practice_item(
                                        card["id"],
                                        mode=practice_hub_modes.get(card["id"], "endless"),
                                    )
                                else:
                                    practice_hub_selected_idx = card["idx"]
                                    practice_hub_mode_focus = bool(card["has_modes"])
                                break

                elif app_screen == AppScreenState.PRACTICE_FALLING_WORDS:
                    if pause_open:
                        labels = falling_game.pause_labels
                        for rect, idx in falling_game.pause_item_rects:
                            if rect.collidepoint(mx, my):
                                pause_selected_idx = idx
                                choice = labels[idx] if 0 <= idx < len(labels) else ""
                                if choice == "Finish & Summary":
                                    pause_open = False
                                    falling_game.finish_now()
                                elif choice == "Resume":
                                    pause_open = False
                                    falling_game.resume()
                                elif choice == "Restart":
                                    pause_open = False
                                    falling_game.reset()
                                elif choice == "Settings":
                                    open_settings(from_pause=True)
                                elif choice == "Practice Hub":
                                    open_practice_hub()
                                elif choice == "Main Menu":
                                    pause_open = False
                                    app_screen = AppScreenState.HOME_MENU
                                break
                    elif falling_game.is_game_over:
                        for rect, act in falling_game.gameover_button_rects:
                            if rect.collidepoint(mx, my):
                                if act == "restart":
                                    falling_game.reset()
                                    game_gameover_selected_idx = 0
                                elif act == "hub":
                                    open_practice_hub()
                                elif act == "menu":
                                    app_screen = AppScreenState.HOME_MENU
                                break

                elif app_screen == AppScreenState.PRACTICE_FALLING_LETTERS:
                    if pause_open:
                        labels = falling_letters_game.pause_labels
                        for rect, idx in falling_letters_game.pause_item_rects:
                            if rect.collidepoint(mx, my):
                                pause_selected_idx = idx
                                choice = labels[idx] if 0 <= idx < len(labels) else ""
                                if choice == "Finish & Summary":
                                    pause_open = False
                                    falling_letters_game.finish_now()
                                elif choice == "Resume":
                                    pause_open = False
                                    falling_letters_game.resume()
                                elif choice == "Restart":
                                    pause_open = False
                                    falling_letters_game.reset(keyboard_view=keyboard_view)
                                elif choice == "Settings":
                                    open_settings(from_pause=True)
                                elif choice == "Practice Hub":
                                    open_practice_hub()
                                elif choice == "Main Menu":
                                    pause_open = False
                                    app_screen = AppScreenState.HOME_MENU
                                break
                    elif falling_letters_game.is_game_over:
                        for rect, act in falling_letters_game.gameover_button_rects:
                            if rect.collidepoint(mx, my):
                                if act == "restart":
                                    falling_letters_game.reset(keyboard_view=keyboard_view)
                                    game_gameover_selected_idx = 0
                                elif act == "hub":
                                    open_practice_hub()
                                elif act == "menu":
                                    app_screen = AppScreenState.HOME_MENU
                                break
                    else:
                        for rect, action, val in falling_letters_game.nav_hitboxes:
                            if rect.collidepoint(mx, my):
                                if action == "speed":
                                    falling_letters_game.set_endless_speed(val)
                                elif action == "finish":
                                    falling_letters_game.finish_now()
                                break

                elif app_screen == AppScreenState.PRACTICE_COMBO_SPRINT:
                    if pause_open:
                        labels = combo_game.pause_labels
                        for rect, idx in combo_game.pause_item_rects:
                            if rect.collidepoint(mx, my):
                                pause_selected_idx = idx
                                choice = labels[idx] if 0 <= idx < len(labels) else ""
                                if choice == "Finish & Summary":
                                    pause_open = False
                                    combo_game.finish_now()
                                elif choice == "Resume":
                                    pause_open = False
                                    combo_game.resume()
                                elif choice == "Restart":
                                    pause_open = False
                                    combo_game.reset()
                                elif choice == "Settings":
                                    open_settings(from_pause=True)
                                elif choice == "Practice Hub":
                                    open_practice_hub()
                                elif choice == "Main Menu":
                                    pause_open = False
                                    app_screen = AppScreenState.HOME_MENU
                                break
                    elif combo_game.is_finished:
                        for rect, act in combo_game.gameover_button_rects:
                            if rect.collidepoint(mx, my):
                                if act == "restart":
                                    combo_game.reset()
                                    game_gameover_selected_idx = 0
                                elif act == "hub":
                                    open_practice_hub()
                                elif act == "menu":
                                    app_screen = AppScreenState.HOME_MENU
                                break
                    else:
                        for rect, action, val in combo_game.nav_hitboxes:
                            if rect.collidepoint(mx, my):
                                if action == "duration" and combo_game.duration_sec != val:
                                    combo_game.duration_sec = val
                                    combo_game.reset()
                                elif action == "finish":
                                    combo_game.finish_now()
                                break

                elif app_screen == AppScreenState.STATS_VIEW:
                    if renderer.stats_back_rect and renderer.stats_back_rect.collidepoint(mx, my):
                        app_screen = AppScreenState.HOME_MENU
                    else:
                        for rect, t_idx in renderer.stats_tab_rects:
                            if rect.collidepoint(mx, my):
                                stats_tab_idx = t_idx
                                break

                elif app_screen == AppScreenState.SETTINGS_VIEW:
                    if renderer.settings_back_rect and renderer.settings_back_rect.collidepoint(mx, my):
                        close_settings()
                    else:
                        for rect, idx in renderer.settings_item_rects:
                            if rect.collidepoint(mx, my):
                                settings_selected_idx = idx
                                res = _apply_settings_action(
                                    idx, 1, settings,
                                    test_engine, practice_engine, renderer, keyboard_view
                                )
                                if res == "feedback":
                                    feedback_selected_idx = 0
                                    app_screen = AppScreenState.FEEDBACK_SETTINGS_VIEW
                                elif res is True:
                                    close_settings()
                                break

                elif app_screen == AppScreenState.FEEDBACK_SETTINGS_VIEW:
                    if renderer.feedback_back_rect and renderer.feedback_back_rect.collidepoint(mx, my):
                        app_screen = AppScreenState.SETTINGS_VIEW
                    else:
                        for rect, idx in renderer.feedback_item_rects:
                            if rect.collidepoint(mx, my):
                                feedback_selected_idx = idx
                                if _apply_feedback_settings_action(idx, 1, settings, keyboard_view):
                                    app_screen = AppScreenState.SETTINGS_VIEW
                                break

                elif pause_open:
                    for rect, idx in renderer.pause_item_rects:
                        if rect.collidepoint(mx, my):
                            pause_selected_idx = idx
                            if app_screen == AppScreenState.TYPING_TEST:
                                _psi_ref = [pause_selected_idx]
                                _po_ref = [pause_open]
                                _as_ref = [app_screen]
                                opened_settings = _handle_test_pause_keys(
                                    pygame.K_RETURN, test_engine, renderer, _psi_ref, _po_ref, _as_ref
                                )
                                pause_selected_idx, pause_open, app_screen = _psi_ref[0], _po_ref[0], _as_ref[0]
                                if opened_settings:
                                    open_settings(from_pause=True)
                                elif not pause_open and app_screen == AppScreenState.TYPING_TEST:
                                    test_engine.resume()
                            elif app_screen == AppScreenState.PRACTICE_MODE:
                                _psi_ref = [pause_selected_idx]
                                _po_ref = [pause_open]
                                _as_ref = [app_screen]
                                opened_settings = _handle_practice_pause_keys(
                                    pygame.K_RETURN, practice_engine, renderer, keyboard_view, _psi_ref, _po_ref, _as_ref,
                                    key_burner_ranked=key_burner_ranked,
                                )
                                pause_selected_idx, pause_open, app_screen = _psi_ref[0], _po_ref[0], _as_ref[0]
                                if app_screen == AppScreenState.PRACTICE_HUB:
                                    open_practice_hub()
                                elif opened_settings:
                                    open_settings(from_pause=True)
                                elif not pause_open and app_screen == AppScreenState.PRACTICE_MODE:
                                    practice_engine.resume()
                            elif app_screen == AppScreenState.LESSONS_MODE:
                                if idx == 0:
                                    pause_open = False
                                elif idx == 1:
                                    open_settings(from_pause=True)
                                elif idx == 2:
                                    pause_open = False
                                    app_screen = AppScreenState.HOME_MENU
                            break

                elif app_screen in (AppScreenState.TYPING_TEST, AppScreenState.PRACTICE_MODE):
                    curr_eng = test_engine if app_screen == AppScreenState.TYPING_TEST else practice_engine
                    kb_arg = keyboard_view if app_screen == AppScreenState.PRACTICE_MODE else None

                    if curr_eng.state == GameState.FINISHED:
                        for rect, action in renderer.results_button_rects:
                            if rect.collidepoint(mx, my):
                                if action == "restart":
                                    curr_eng.reset()
                                    reset_renderer_anims(renderer)
                                    if kb_arg is not None:
                                        kb_arg.clear_states()
                                    if app_screen == AppScreenState.PRACTICE_MODE and key_burner_ranked.active:
                                        key_burner_ranked.reset(active=True)
                                elif action == "weak_keys":
                                    key_burner_ranked.active = False
                                    weak = [
                                        k for k, _ in sorted(
                                            [(k, d) for k, d in curr_eng.error_map.items() if k != "[overflow]"],
                                            key=lambda item: sum(item[1].values()),
                                            reverse=True,
                                        )[:5]
                                    ]
                                    practice_engine.test_category = TestCategory.WORDS
                                    practice_engine.reset(target_error_keys=weak)
                                    reset_renderer_anims(renderer)
                                    keyboard_view.clear_states()
                                    app_screen = AppScreenState.PRACTICE_MODE
                                elif action == "practice_hub":
                                    open_practice_hub()
                                elif action == "menu":
                                    key_burner_ranked.active = False
                                    app_screen = AppScreenState.HOME_MENU
                                break
                    else:
                        for rect, action, val in renderer.nav_hitboxes:
                            if rect.collidepoint(mx, my):
                                _apply_nav_click(action, val, curr_eng, renderer, kb_arg, settings=settings)
                                break

        # ── Resolve active engine after events ────────────────────────────────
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
                'finger_zones': keyboard_view.show_finger_zones,
                'live_heatmap': keyboard_view.show_live_heatmap,
                'is_weak_drill': bool(getattr(active_engine, 'target_error_keys', None)),
                'is_key_burner_ranked': (app_screen == AppScreenState.PRACTICE_MODE and key_burner_ranked.active),
                'ranked_stage': key_burner_ranked.stage_info[0],
            }

        # ── Engine Updates ────────────────────────────────────────────────────
        if app_screen == AppScreenState.PRACTICE_FALLING_WORDS:
            falling_game.update()
            last_seen_finished = False
        elif app_screen == AppScreenState.PRACTICE_FALLING_LETTERS:
            falling_letters_game.update(keyboard_view=keyboard_view)
            last_seen_finished = False
        elif app_screen == AppScreenState.PRACTICE_COMBO_SPRINT:
            combo_game.update()
            last_seen_finished = False
        elif active_engine:
            active_engine.update()
            is_fin = (active_engine.state == GameState.FINISHED)
            if is_fin and not last_seen_finished:
                actions = _get_results_actions(
                    active_engine,
                    include_practice_hub=(app_screen == AppScreenState.PRACTICE_MODE),
                )
                results_selected_idx = actions.index("restart") if "restart" in actions else 0
            last_seen_finished = is_fin
        else:
            last_seen_finished = False

        if app_screen == AppScreenState.PRACTICE_MODE and not pause_open:
            _update_practice_keyboard_target(practice_engine, keyboard_view)

        # ── Render ────────────────────────────────────────────────────────────
        if app_screen == AppScreenState.PRACTICE_HUB:
            practice_hub_hitboxes = hub_ui.draw_practice_hub(
                screen, renderer.font_mgr, practice_hub_spec,
                practice_hub_selected_idx, practice_hub_modes,
                mode_focus=practice_hub_mode_focus,
                mouse_pos=mouse_pos,
            )
        elif app_screen == AppScreenState.PRACTICE_FALLING_WORDS:
            falling_game.draw(
                screen, renderer.font_mgr,
                pause_open=pause_open,
                pause_selected_idx=pause_selected_idx,
                gameover_selected_idx=game_gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif app_screen == AppScreenState.PRACTICE_FALLING_LETTERS:
            falling_letters_game.draw(
                screen, renderer.font_mgr, keyboard_view,
                pause_open=pause_open,
                pause_selected_idx=pause_selected_idx,
                gameover_selected_idx=game_gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        elif app_screen == AppScreenState.PRACTICE_COMBO_SPRINT:
            combo_game.draw(
                screen, renderer.font_mgr,
                pause_open=pause_open,
                pause_selected_idx=pause_selected_idx,
                gameover_selected_idx=game_gameover_selected_idx,
                mouse_pos=mouse_pos,
            )
        else:
            renderer.render(
                engine=active_engine,
                nav_options=nav_options,
                app_screen=app_screen,
                pause_open=pause_open,
                pause_selected_idx=pause_selected_idx,
                home_selected_idx=home_selected_idx,
                keyboard_view=keyboard_view,
                mouse_pos=mouse_pos,
                settings=settings,
                settings_selected_idx=settings_selected_idx,
                settings_from_pause=settings_from_pause,
                feedback_selected_idx=feedback_selected_idx,
                results_selected_idx=results_selected_idx,
                stats_cache=stats_cache,
                stats_tab_idx=stats_tab_idx,
                key_burner_ranked=key_burner_ranked if app_screen == AppScreenState.PRACTICE_MODE else None,
            )

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


def _update_practice_keyboard_target(engine, keyboard_view):
    """Set the gold target key on the keyboard view based on current expected character."""
    if engine.state == GameState.FINISHED:
        keyboard_view.set_target_key(None)
        return
    if engine.current_word_idx < len(engine.words):
        word = engine.words[engine.current_word_idx]
        if engine.current_char_idx < len(word.target_text):
            target_char = word.target_text[engine.current_char_idx]
            keyboard_view.set_target_key(target_char)
        else:
            keyboard_view.set_target_key('Space')
    else:
        keyboard_view.set_target_key(None)


def _handle_test_pause_keys(key, engine, renderer, pause_selected_idx_ref, pause_open_ref, app_screen_ref):
    """Handle keyboard/click actions while the Evaluations pause menu is open.
    Returns True if the user selected Settings.
    """
    num_items = 6  # Mode Category(0), Target(1), Resume(2), Restart(3), Settings(4), Main Menu(5)

    if key in (pygame.K_UP, pygame.K_w):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] - 1) % num_items
    elif key in (pygame.K_DOWN, pygame.K_s):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] + 1) % num_items
    elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE, pygame.K_RETURN):
        idx = pause_selected_idx_ref[0]
        direction = 1 if key in (pygame.K_RIGHT, pygame.K_RETURN) else -1

        if idx == 0:
            engine.test_category = TestCategory.WORDS if engine.test_category == TestCategory.TIME else TestCategory.TIME
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 1:
            if engine.test_category == TestCategory.TIME:
                durations = [15, 30, 60]
                ci = durations.index(engine.duration_sec) if engine.duration_sec in durations else 0
                engine.duration_sec = durations[(ci + direction) % len(durations)]
            else:
                counts = [10, 25, 50, 100]
                ci = counts.index(engine.word_count_target) if engine.word_count_target in counts else 0
                engine.word_count_target = counts[(ci + direction) % len(counts)]
            engine.reset()
            reset_renderer_anims(renderer)
        elif idx == 2:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
        elif idx == 3:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                engine.reset()
                reset_renderer_anims(renderer)
                pause_open_ref[0] = False
        elif idx == 4:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                return True
        elif idx == 5:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                app_screen_ref[0] = AppScreenState.HOME_MENU
    return False


def _handle_practice_pause_keys(key, engine, renderer, keyboard_view,
                                pause_selected_idx_ref, pause_open_ref, app_screen_ref,
                                key_burner_ranked=None):
    """Handle keyboard/click actions while the Practice Mode pause menu is open.
    Returns True if the user selected Settings.
    """
    is_ranked = bool(key_burner_ranked and key_burner_ranked.active)
    is_endless = (engine.test_category == TestCategory.ENDLESS)
    num_items = 5 if is_ranked else 6

    if key in (pygame.K_UP, pygame.K_w):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] - 1) % num_items
    elif key in (pygame.K_DOWN, pygame.K_s):
        pause_selected_idx_ref[0] = (pause_selected_idx_ref[0] + 1) % num_items
    elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE, pygame.K_RETURN):
        idx = pause_selected_idx_ref[0]
        direction = 1 if key in (pygame.K_RIGHT, pygame.K_RETURN) else -1

        if is_ranked:
            # 0: Resume, 1: Restart, 2: Settings, 3: Practice Hub, 4: Main Menu
            if idx == 0 and key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
            elif idx == 1 and key in (pygame.K_RETURN, pygame.K_SPACE):
                engine.reset()
                reset_renderer_anims(renderer)
                keyboard_view.clear_states()
                key_burner_ranked.reset(active=True)
                pause_open_ref[0] = False
            elif idx == 2 and key in (pygame.K_RETURN, pygame.K_SPACE):
                return True
            elif idx == 3 and key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                key_burner_ranked.active = False
                app_screen_ref[0] = AppScreenState.PRACTICE_HUB
            elif idx == 4 and key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                key_burner_ranked.active = False
                app_screen_ref[0] = AppScreenState.HOME_MENU
            return False

        if idx == 0:
            if is_endless:
                if key in (pygame.K_RETURN, pygame.K_SPACE):
                    pause_open_ref[0] = False
                    engine.finish_now(log_result=True)
            else:
                counts = [10, 25, 50, 100]
                ci = counts.index(engine.word_count_target) if engine.word_count_target in counts else 0
                engine.word_count_target = counts[(ci + direction) % len(counts)]
                engine.reset()
                reset_renderer_anims(renderer)
                keyboard_view.clear_states()
        elif idx == 1:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
        elif idx == 2:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                engine.reset()
                reset_renderer_anims(renderer)
                keyboard_view.clear_states()
                pause_open_ref[0] = False
        elif idx == 3:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                return True
        elif idx == 4:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                app_screen_ref[0] = AppScreenState.PRACTICE_HUB
        elif idx == 5:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                pause_open_ref[0] = False
                app_screen_ref[0] = AppScreenState.HOME_MENU
    return False


if __name__ == "__main__":
    main()

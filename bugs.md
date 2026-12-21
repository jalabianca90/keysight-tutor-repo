# KeySight Bug Tracker

Lightweight log for tracking known bugs, UI glitches, and performance issues.

Status legend: `[ ]` Open · `[~]` In Progress · `[x]` Fixed

---

## Open Bugs

### UI & Input
*(No open UI & Input bugs right now.)*

### Performance & Data
*(No open Performance & Data bugs right now.)*

---

## Fixed Bugs

- [x] **BUG-009 — No option to return to Practice Hub from Key Burner Results modal** *(Fixed 2026-12-21)*
  - **Where:** `main.py` (`_get_results_actions`, `PRACTICE_MODE` finished key/click handlers), `renderer.py` (`_draw_results_overlay`)
  - **Resolution:** Added a `Practice Hub [P]` button/action to the Results modal when shown from `PRACTICE_MODE` (both Endless and Ranked Key Burner), wired to `open_practice_hub()` for mouse click, `Enter` selection, and the `P` shortcut key.

- [x] **BUG-008 — Duplicate `PRACTICE_FALLING_LETTERS` click block inside `MOUSEMOTION`** *(Fixed 2026-12-19)*
  - **Where:** `main.py` (`MOUSEMOTION` handler)
  - **Resolution:** Removed the misplaced duplicate click-handling branch so hovering over Falling Letters pause/gameover/speed controls no longer triggers click actions.

- [x] **BUG-007 — Top-left `Exit` / `← Menu` buttons unreachable via keyboard** *(Fixed 2026-12-19)*
  - **Where:** `main.py`, `renderer.py`, `hub_ui.py`
  - **Resolution:** Added `-1` focus state on both Main Menu (`Exit`) and Practice Hub (`← Menu`), reachable via `↑` from the top row (or `Tab` / `Esc` on Main Menu), with visual focus indicators and `Enter`/`Space` activation.

- [x] **BUG-006 — No keyboard input registers in Falling Words or Combo Streak Sprint** *(Fixed 2026-12-19)*
  - **Where:** `main.py` (`KEYDOWN` / `MOUSEBUTTONDOWN` event loop)
  - **Resolution:** Removed duplicate misplaced `MOUSEMOTION` branches inside `KEYDOWN` (and `MOUSEBUTTONDOWN`) that shadowed the `PRACTICE_FALLING_WORDS` and `PRACTICE_COMBO_SPRINT` keyboard handlers.

- [x] **BUG-003 — Stats Dashboard reads `session_logs.json` from disk every frame (60 FPS)** *(Fixed 2026-12-18)*
  - **Resolution:** Added `stats_cache` in `main.py` populated once when opening `STATS_VIEW` and passed into `renderer.render()`.

- [x] **BUG-004 — Recent sessions list capped at 5 despite UI displaying up to 8** *(Fixed 2026-12-18)*
  - **Resolution:** Updated `stats_manager.compute_stats_summary()` to return `recent_tests` (up to 12) and `chart_tests` (up to 20 chronological), plus normalized `error_counts` for the heatmap.

- [x] **BUG-002 — Virtual keyboard doesn't highlight Shift or shifted symbols** *(Fixed 2026-12-18)*
  - **Resolution:** Rebuilt `layout.py` as a proportional 15-unit 60% ANSI layout with `Tab`, `Caps`, `LShift`, `RShift`, and `resolve_target_keys()`. Upgraded `view.py` to JetBrains Mono with full-size keycaps, opposite-Shift highlighting, and toggleable finger-zone guides.

- [x] **BUG-005 — Accuracy always reports 100% in `stop on error` mode** *(Fixed 2026-12-18)*
  - **Where:** `engine.py` (`_recalculate_metrics`)
  - **Details:** In `stop on error` (`MODE_A`), mistyped characters stay at the same index until the correct key is typed and overwrites `CharState.INCORRECT` with `CharState.CORRECT`, so scanning `word.chars` always produced 100% accuracy.
  - **Resolution:** Switched accuracy calculation to `correct_keystrokes / total_keystrokes` so every mistype counts across all input modes. Also retitled the shared results modal from `TEST COMPLETED` to `RESULTS`.

- [x] **BUG-001 — Home Menu mouse click hitboxes are misaligned** *(Fixed 2026-12-17)*
  - **Resolution:** Unified Home Menu card geometry in `renderer.py` (`self.home_item_rects`) and wired both `MOUSEMOTION` hover sync and `MOUSEBUTTONDOWN` clicks in `main.py` to those exact rects.

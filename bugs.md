# KeySight Bug Tracker

Lightweight log for tracking known bugs, UI glitches, and performance issues.

Status legend: `[ ]` Open · `[~]` In Progress · `[x]` Fixed

---

## Open Bugs

### UI & Input
*(No open UI & Input bugs right now.)*

### Performance & Data
- [ ] **BUG-003 — Stats Dashboard reads `session_logs.json` from disk every frame (60 FPS)**
  - **Where:** `renderer.py` (`_draw_home_stats`)
  - **Details:** `stats_manager.compute_stats_summary()` is called inside the render loop on every frame instead of being cached on screen entry or when a new test completes.
  - **Severity:** Medium

- [ ] **BUG-004 — Recent sessions list capped at 5 despite UI displaying up to 8**
  - **Where:** `stats_manager.py` (`compute_stats_summary`) vs `renderer.py` (`_draw_home_stats`)
  - **Details:** `compute_stats_summary()` returns `logs[-5:]`, so the Stats Dashboard can never show more than 5 recent sessions even though the renderer slices `[:8]`.
  - **Severity:** Low

---

## Fixed Bugs

- [x] **BUG-002 — Virtual keyboard doesn't highlight Shift or shifted symbols** *(Fixed 2026-12-18)*
  - **Resolution:** Rebuilt `layout.py` as a proportional 15-unit 60% ANSI layout with `Tab`, `Caps`, `LShift`, `RShift`, and `resolve_target_keys()`. Upgraded `view.py` to JetBrains Mono with full-size keycaps, opposite-Shift highlighting, and toggleable finger-zone guides.

- [x] **BUG-005 — Accuracy always reports 100% in `stop on error` mode** *(Fixed 2026-12-18)*
  - **Where:** `engine.py` (`_recalculate_metrics`)
  - **Details:** In `stop on error` (`MODE_A`), mistyped characters stay at the same index until the correct key is typed and overwrites `CharState.INCORRECT` with `CharState.CORRECT`, so scanning `word.chars` always produced 100% accuracy.
  - **Resolution:** Switched accuracy calculation to `correct_keystrokes / total_keystrokes` so every mistype counts across all input modes. Also retitled the shared results modal from `TEST COMPLETED` to `RESULTS`.

- [x] **BUG-001 — Home Menu mouse click hitboxes are misaligned** *(Fixed 2026-12-17)*
  - **Resolution:** Unified Home Menu card geometry in `renderer.py` (`self.home_item_rects`) and wired both `MOUSEMOTION` hover sync and `MOUSEBUTTONDOWN` clicks in `main.py` to those exact rects.

# KeySight Implementation Plan

Tracks completed milestones, active work, and upcoming feature branches.
For broader long-term ideas see [`backlog.md`](backlog.md); for bugs see [`bugs.md`](bugs.md).

> **Design Principle — Accessibility (Colorblind-Friendly)**
> Never rely on **color alone** to convey state or feedback. Always pair color with a non-color cue such as border thickness, brightness/luminance contrast, shape/meter bars, position, icons, or text labels (e.g., live heat grows a thicker, brighter border + heat bar instead of recoloring the whole keycap).
>
> **Design Principle — Keyboard-First (+ Mouse-Friendly)**
> The entire application should be navigable and usable **without lifting hands from the keyboard** (arrow keys, dedicated shortcut keys, `Enter`/`Space`/`Esc`). Always pair keyboard controls with clean mouse hover/click support.

---

## Completed (`NewUIdesign` — Merged to `main`)

### Cleanup & Documentation
- [x] Remove unused legacy `controller.py` and dead stub functions in `main.py`.
- [x] Create [`bugs.md`](bugs.md) to track bugs and fix progress.
- [x] Add [`.gitignore`](.gitignore) for `__pycache__/` and Python artifacts.

### Milestone 1 — Core Design System, Home Hub & Settings
- [x] Centralize color, border, and spacing tokens in [`theme.py`](theme.py).
- [x] Expand [`font_loader.py`](font_loader.py) with title, heading, bold label/nav, and small JetBrains Mono tiers.
- [x] Redesign Home Hub cards with minimal geometric icons, crisp hairline borders, `"SOON"` badge for Lessons, and keycap footer hints.
- [x] Fix Home Menu mouse click hitboxes & add hover sync (**BUG-001**).
- [x] Reorder & rename Home Menu cards: **Lessons**, **Practice**, **Evaluations**, **Stats**, **Settings**, **Exit**.
- [x] Add clickable top nav pill bar with optional **Zen Typing** auto-fade.
- [x] Add dedicated **Settings** screen ([`settings_manager.py`](settings_manager.py) → `settings.json`), accessible from both Home Menu and Pause Menus.
- [x] Streamline Pause Menus (move global options to Settings; keep session-specific controls in Pause).
- [x] Default **Input Mode** to `stop on error` (`MODE_A`) and list it first everywhere.

### Milestone 2 — Virtual Keyboard & Typing Accuracy Fixes
- [x] Rebuild [`layout.py`](layout.py) as a proportional 15-unit 60% ANSI layout (`Tab`, `Caps`, `LShift`, `RShift`).
- [x] Upgrade [`view.py`](view.py) to JetBrains Mono with full-size keycaps, deck chassis, and `F`/`J` homing bars.
- [x] Add opposite-`Shift` + base key highlighting for uppercase letters and shifted symbols (**BUG-002**).
- [x] Add toggleable **Finger-Zone Guides** with compact legend strip (Practice top bar `zones` pill + Settings toggle).
- [x] Fix accuracy calculation always reporting `100%` in `stop on error` mode (**BUG-005**).
- [x] Retitle shared Results modal from `TEST COMPLETED` to `RESULTS`.

### Milestone 3 — Stats Dashboard, Heatmap & Results Upgrade
- [x] **BUG-003:** Cache `stats_manager.compute_stats_summary()` on screen entry / test completion instead of reading `session_logs.json` every frame at 60 FPS.
- [x] **BUG-004:** Increase recent sessions returned by `compute_stats_summary()` from `5` to `8–20` for display & charting.
- [x] **WPM & Accuracy Trend Chart:** Native Pygame line/area chart on the Stats Dashboard plotting recent session WPM and accuracy with hover tooltips.
- [x] **Keyboard Error Heatmap:** Reuse `KeyboardView` in read-only heatmap mode on the Stats Dashboard so high-error keys glow toward coral-red.
- [x] **Results Overlay Upgrade:**
  - Add a per-second WPM sparkline.
  - Add a **Practice Weak Keys** action button (wiring up `target_error_keys` in [`model.py`](model.py)).
  - Long-term: make results views module-specific (Evaluations vs Practice vs Lessons).

### Milestone 4 — Polish & Merge Prep
- [x] Untrack previously committed `__pycache__/*.pyc` files (`git rm -r --cached __pycache__`).
- [x] Curated Theme Picker in Settings (`dark`, `nord`, `gruvbox`, `light`) with live glyph-cache refresh and light-mode keyboard/heatmap palettes.
- [x] Update [`README.md`](README.md) & [`dev_log.md`](dev_log.md) to reflect new controls, Settings, Theme Picker, and renamed menus.

---

## Upcoming Architecture — Module Hub Pages & Sub-Sections

Instead of jumping straight into a single hardcoded activity when clicking a module from the Home Hub, each module gets its own **landing page / sub-hub** with selectable sections, modes, exercises, and games (following our Keyboard-First + Mouse-Friendly and Colorblind-Friendly principles):

- [x] **Shared Module Hub Framework (`hub_ui.py`):**
  - Consistent header, `← Menu` back navigation (`Esc` / `Backspace`), responsive 2-column sectioned cards, keyboard + mouse hitboxes, and colorblind-friendly focus cues.
- [x] **Practice Module Hub (`feat/practice-hub`):**
  - **Free Practice (Endless):** Endless typing sandbox (`TestCategory.ENDLESS`) with live virtual keyboard, finger-zone guides, live heatmap, and Pause → Finish & Summary.
  - **Weak-Key Drills:** Auto-weighted word sets focused on top mistyped keys from `session_logs.json` with a live `TARGET KEYS` chip.
  - **Falling Words (`practice_games.py`):** Arcade word-drop survival with lock-on typing, 5 lives, wave speed ramp, score popups, and Game Over summary.
  - **Combo Streak Sprint (`practice_games.py`):** Timed `30s`/`60s` accuracy-streak multiplier challenge (`1x` → `4x MAX`) with visual combo meter bar.
  - *Review notes (2026-12-18):*
    - **Bug logged (`BUG-006`):** No keys currently register in Falling Words or Combo Streak Sprint.
    - **Weak-Key Drills reconsideration:** May be redundant/less accurate compared to Endless Free Practice's adaptive live-heat loop — consider removing or rethinking.
    - **Future goal:** Design additional Practice exercises and game modes that match the usefulness and polish of Endless Free Practice.
  - *Next expansions:* Bigram/trigram drills & custom word lists.
- [ ] **Lessons Module Hub (`feat/lessons-mode`):**
  - **Structured Tracks:** Home Row, Top Row, Bottom Row, Shift & Capitalization, Numbers & Symbols.
  - **Adaptive Progression:** Keybr-style accuracy-gated unlocks with per-key mastery indicators.
- [ ] **Evaluations Module Hub (`feat/evaluations-hub`):**
  - **Standard Tests:** Timed (15s / 30s / 60s) and Word-Count (10 / 25 / 50 / 100) presets.
  - **Extended Formats:** Quotes/passages, strict/sudden-death challenges, and custom test presets.
- [ ] **Stats Module Hub (Enhancement):**
  - Sub-views or tabs for **Overview & Trends**, **Keyboard Heatmap & Weak Keys**, and **Session History** (with filtering by module/mode).

---

## Future Feature Branches

- **`feat/practice-hub`:** Practice landing page with Free Practice, Targeted Weak-Key Exercises, and Typing Games.
- **`feat/lessons-mode`:** Lessons landing page with progressive keybr-style drills, row tracks, and accuracy-gated unlocks.
- **`feat/evaluations-hub`:** Evaluations landing page with test presets, passage/quote modes, and challenge formats.
- **`feat/ai-story-mode`:** Phase 5 AI Interactive Story Mode (dynamic passages, branching choices, virtual dice rolls modified by typing metrics).
- **Future UI Overhauls:** As preferences evolve, swap/extend tokens in `theme.py` or branch a fresh UI pass.

# KeySight Implementation Plan (`NewUIdesign`)

Tracks active branch milestones, completed work, and upcoming feature branches.
For broader long-term ideas see [`backlog.md`](backlog.md); for bugs see [`bugs.md`](bugs.md).

> **Design Principle — Accessibility (Colorblind-Friendly)**
> Never rely on **color alone** to convey state or feedback. Always pair color with a non-color cue such as border thickness, brightness/luminance contrast, shape/meter bars, position, icons, or text labels (e.g., live heat grows a thicker, brighter border + heat bar instead of recoloring the whole keycap).
>
> **Design Principle — Keyboard-First (+ Mouse-Friendly)**
> The entire application should be navigable and usable **without lifting hands from the keyboard** (arrow keys, dedicated shortcut keys, `Enter`/`Space`/`Esc`). Always pair keyboard controls with clean mouse hover/click support.

---

## Completed on `NewUIdesign`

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

---

## Up Next on `NewUIdesign`

### Milestone 3 — Stats Dashboard, Heatmap & Results Upgrade
- [x] **BUG-003:** Cache `stats_manager.compute_stats_summary()` on screen entry / test completion instead of reading `session_logs.json` every frame at 60 FPS.
- [x] **BUG-004:** Increase recent sessions returned by `compute_stats_summary()` from `5` to `8–20` for display & charting.
- [x] **WPM & Accuracy Trend Chart:** Native Pygame line/area chart on the Stats Dashboard plotting recent session WPM and accuracy with hover tooltips.
- [x] **Keyboard Error Heatmap:** Reuse `KeyboardView` in read-only heatmap mode on the Stats Dashboard so high-error keys glow toward coral-red.
- [x] **Results Overlay Upgrade:**
  - Add a per-second WPM sparkline.
  - Add a **Practice Weak Keys** action button (wiring up `target_error_keys` in [`model.py`](model.py)).
  - Long-term: make results views module-specific (Evaluations vs Practice vs Lessons).

### Milestone 4 — Polish & Merge Prep *(Optional)*
- [ ] Untrack previously committed `__pycache__/*.pyc` files (`git rm -r --cached __pycache__`).
- [ ] Curated Theme Picker in Settings (e.g., Monkey Dark, Nord, Gruvbox, Light).
- [ ] Update [`README.md`](README.md) & [`dev_log.md`](dev_log.md) to reflect new controls, Settings, and renamed menus before merging `NewUIdesign` into `main`.

---

## Future Feature Branches (After Merging `NewUIdesign`)

- **`feat/lessons-mode`:** Progressive keybr-style drills with home/top/bottom row unlocks and accuracy-gated progression.
- **`feat/targeted-practice`:** Error-key-weighted word generation in Practice Mode using `session_logs.json` history.
- **`feat/ai-story-mode`:** Phase 5 AI Interactive Story Mode (dynamic passages, branching choices, virtual dice rolls modified by typing metrics).
- **Future UI Overhauls:** As preferences evolve, swap/extend tokens in `theme.py` or branch a fresh UI pass.

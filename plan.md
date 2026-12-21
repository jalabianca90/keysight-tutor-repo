# KeySight Implementation Plan

Tracks completed milestones, active work, and upcoming feature branches.
For release history see [`CHANGELOG.md`](CHANGELOG.md); for bugs see [`bugs.md`](bugs.md).

> **Design Principle — Accessibility (Colorblind-Friendly)**
> Never rely on **color alone** to convey state or feedback. Always pair color with a non-color cue such as border thickness, brightness/luminance contrast, shape/meter bars, position, icons, or text labels (e.g., live heat grows a thicker, brighter border + heat bar instead of recoloring the whole keycap).
>
> **Design Principle — Keyboard-First (+ Mouse-Friendly)**
> The entire application should be navigable and usable **without lifting hands from the keyboard** (arrow keys, dedicated shortcut keys, `Enter`/`Space`/`Esc`). Always pair keyboard controls with clean mouse hover/click support.
>
> **Architecture Principle — Reusable Components (DRY & Uniform)**
> Build pages, sections, and UI components (e.g., Hero Banners, module headers, cards, toggles, icons) as shared, reusable helpers rather than duplicating styling per screen. This keeps the codebase DRY, easier to maintain, and visually uniform across all pages.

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
  - **Hub Layout Redesign (3-Column Hero + Exercise Grid):**
    - **Top Half (3-Column Hero / Preview Panel):** Left column with exercise title, mode-specific description, synced `Endless | Ranked` toggle, and Start button; middle column with **Top 5 High Scores** for the active mode; right column with a live gameplay preview animation.
    - **Bottom Half (Exercise Grid):** 3-column (or 2-column on narrow windows) grid targeting a 6-exercise roster, showing each exercise's icon, name, top score, and an inline `Endless | Ranked` mode toggle (defaulting to `Endless`).
    - **Two-Step Card Selection & Launch Flow:** Highlighting a card and pressing `Enter` (or clicking it once) enters an armed mode-select state with a Key-Burner-style pulsing border on both the card and Hero toggles; `←`/`→` (or clicking the pills) switches between `Endless` and `Ranked`, and pressing `Enter` / clicking the card again launches the exercise (`Esc` cancels mode select). *(Separate exercise sub-pages deferred/kept in reserve if needed later.)*
  - **Dual-Mode Design:** Every exercise supports two versions — a chill **Practice / Endless** mode (e.g., custom speed, no fail state) and a **Ranked** game mode with scoring, game-over criteria, and persisted Top 5 high scores.
  - **Exercise 1 — *Key Burner* (formerly Free Practice):**
    - [x] *Endless:* Adaptive typing sandbox (`TestCategory.ENDLESS`) with live virtual keyboard, finger-zone guides, live heatmap, and Pause → Finish & Summary.
    - [x] *Ranked:* Layered directly onto `PRACTICE_MODE` with heat locked ON (non-toggleable), 100% performance-driven fires (zero spontaneous fires/time drain), 100 HP bar, difficulty stages (fire threshold + keystroke chip damage), escalating repeat-miss penalties, `+5 HP` extinguish recovery reward, and Top 5 score saving.
  - **Exercise 2 — Falling Words (`practice_games.py`):**
    - [x] Preserved classic descending-word arcade survival (lock-on typing, 5 lives, wave speed ramp in Ranked; relaxed no-lives mode with Finish & Summary in Endless; Top 5 scores).
  - **Exercise 3 — Split-Hand Falling Letters (`practice_games.py`):**
    - [x] *3-Column Layout:* Left/right hand columns aligned to their exact keyboard horizontal positions, center column with vertically centered current + upcoming words and a mini 60% visual keyboard.
    - [x] *Ranked:* Individual letters drop in order with ramping speed, bottom danger line, 5 lives, and Top 5 scores.
    - [x] *Endless:* Custom speed selector (`0.5x`–`2.0x`, `[` / `]` hotkeys), no bottom line, no lives lost, and Finish & Summary.
  - **Exercise 4 — Combo Streak Sprint (`practice_games.py`):**
    - [x] Timed `30s`/`60s` accuracy-streak multiplier challenge (`1x` → `4x MAX`) with visual combo meter bar (Ranked) plus untimed Endless flow mode and Top 5 scores.
  - **Exercises 5–6 (TBD):** Brainstorm and design 2 additional exercises/games to fill out the 6-exercise roster.
  - *Review notes (2026-12-18 / 2026-12-19):*
    - **Bug logged (`BUG-006`):** No keys currently register in Falling Words or Combo Streak Sprint.
    - **Weak-Key Drills reconsideration:** May be redundant/less accurate compared to Key Burner / Hot Keys' adaptive live-heat loop — consider removing or rethinking.
- [x] **Main Menu Redesign (`main-menu-tweaks`):**
  - Compact top header (`KEYSIGHT`), top-left keyboard-focusable **`Exit`** button (`↑`/`Tab`/`Esc`), **Hero Banner** with expanded animated module-icon backdrops (all 6 modules + Exit), and a 2-row × 3-column module grid including the **Story Mode** (`SOON`) placeholder.
  - Keyboard focus support added for **`← Menu`** on the Practice Hub (`↑` from top row).
- [ ] **Lessons Module Hub (`feat/lessons-mode`):**
  - **Structured Tracks:** Home Row, Top Row, Bottom Row, Shift & Capitalization, Numbers & Symbols.
  - **Adaptive Progression:** Keybr-style accuracy-gated unlocks with per-key mastery indicators based on confidence & error metrics.
- [ ] **Evaluations Module Hub (`feat/evaluations-hub`):**
  - **Standard Tests:** Timed (15s / 30s / 60s) and Word-Count (10 / 25 / 50 / 100) presets.
  - **Extended Formats:** Quotes/passages, strict/sudden-death challenges, and custom test presets.
- [ ] **AI Interactive Story Mode (`feat/ai-story-mode`):**
  - **Dynamic Story Generation:** Generate interactive story passages via AI for the user to type out in real time.
  - **AI-Provided Branching Choices:** Present narrative choices at key story beats so user decisions steer the plot.
  - **Virtual Dice Rolls:** Integrate virtual dice rolls to resolve checks/events and influence story outcomes.
  - **Typing Performance Integration:** Use WPM, accuracy, and streaks alongside choices and dice rolls to modify outcomes, unlock bonus paths, or determine success/failure.
- [ ] **Stats Module Hub (Enhancement):**
  - Sub-views or tabs for **Overview & Trends**, **Keyboard Heatmap & Weak Keys**, and **Session History** (with filtering by module/mode).

---

## Future Feature Branches

- **`main-menu-tweaks`:** Main Menu Hero + animated icon backdrop + 2×3 module grid + top-left Exit keyboard focus.
- **`feat/lessons-mode`:** Lessons landing page with progressive keybr-style drills, row tracks, and accuracy-gated unlocks.
- **`feat/evaluations-hub`:** Evaluations landing page with test presets, passage/quote modes, and challenge formats.
- **`feat/ai-story-mode`:** AI Interactive Story Mode (dynamic passages, branching choices, virtual dice rolls modified by typing metrics).
- **Future UI Overhauls:** As preferences evolve, swap/extend tokens in `theme.py` or branch a fresh UI pass.
- **Practice QA Pass:** Tune balance and polish across Key Burner, Falling Words, Falling Letters, and Combo Sprint.

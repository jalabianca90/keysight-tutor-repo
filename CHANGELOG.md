# Changelog

All notable changes to **KeySight** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and uses [Semantic Versioning](https://semver.org/).

> **Schema Guide**
> Each release heading uses `## [version] - YYYY-MM-DD (branch or commit)` with entries grouped under:
> - **Added** — new features, screens, or files
> - **Changed** — updates to existing behavior, UI, or defaults
> - **Fixed** — bug fixes (reference `BUG-###` from [`bugs.md`](bugs.md) when applicable)
> - **Removed** — deleted files, unused code, or deprecated features

---

## [Unreleased] - 2026-12-19 (`main-menu-tweaks`)

### Added
- **Main Menu Hero & Animated Icon Backdrops:** Redesigned the Home Menu to match the Practice Hub with a compact top `KEYSIGHT` header, a Hero Banner featuring expanded animated geometric backdrops of the highlighted module's icon (plus `Exit`), and a 2-row × 3-column module grid.
- **Story Mode Placeholder:** Added the 6th module card (`Story Mode`, `SOON`) reserving space for the upcoming generative AI interactive story module.
- **Lean Documentation System:** Consolidated project tracking into 4 non-overlapping docs (`README.md`, `plan.md`, `CHANGELOG.md`, `bugs.md`).

### Changed
- **Top-Left Exit Button:** Moved `Exit` out of the module card list into the top-left corner of the Main Menu (matching Practice Hub's `← Menu`).

### Fixed
- **BUG-007:** Added keyboard focus navigation to the top-left `Exit` button on the Main Menu and `← Menu` button on the Practice Hub (`↑` from top row, `Tab`, or `Esc`).
- **BUG-008:** Removed a misplaced duplicate `PRACTICE_FALLING_LETTERS` click-handling block inside `MOUSEMOTION` in `main.py`.

### Removed
- Retired redundant `backlog.md` and `dev_log.md` (remaining roadmap items folded into [`plan.md`](plan.md)).

---

## [0.3.0] - 2026-12-19 (`feat/practice-hub` → `main`)

### Added
- **Practice Module Hub (`hub_ui.py`):** 3-column Hero Banner (info + synced `Endless | Ranked` toggle + Top 5 High Scores + live procedural preview animations) over a responsive 2/3-column 6-slot exercise grid with two-step armed toggle flow and Key-Burner-style pulsing border.
- **Top 5 Practice Score Persistence (`stats_manager.py` → `practice_scores.json`):** Per-exercise, per-mode Top 5 score tracking with automatic migration from legacy single-int scores.
- **Key Burner (Endless & Ranked):** Renamed Free Practice to **Key Burner**. Layered **Ranked** directly onto `PRACTICE_MODE` (same word stream & keyboard) with heat locked ON, 100% performance-driven fires, 100 HP bar, difficulty stages (fire threshold + keystroke chip damage), escalating repeat-miss penalties, and `+5 HP` extinguish recovery reward.
- **Falling Words (`practice_games.py`):** Dual-mode descending-word survival (Ranked: 5 lives, wave ramp, danger line; Endless: relaxed no-lives mode with Finish & Summary).
- **Split-Hand Falling Letters (`practice_games.py`):** New 3-column exercise with left- and right-hand letter columns aligned to keyboard horizontal positions, vertically centered current + upcoming words, mini 60% visual keyboard, Ranked speed ramp + danger line, and Endless custom speed (`0.5x`–`2.0x`, `[` / `]` hotkeys).
- **Combo Sprint (`practice_games.py`):** Dual-mode accuracy-streak multiplier challenge (Ranked: `30s`/`60s` sprint, `1x`–`4x MAX`; Endless: untimed flow mode with Finish pill & Summary).

### Fixed
- **BUG-006:** Fixed keyboard input not registering in Falling Words and Combo Streak Sprint by removing duplicate misplaced `MOUSEMOTION` blocks inside `KEYDOWN` and `MOUSEBUTTONDOWN`.

---

## [0.2.1] - 2026-12-18 (`NewUIdesign` — Milestones 3 & 4 → `main`)

### Added
- **Curated Theme Picker:** Added `dark`, `nord`, `gruvbox`, and `light` themes in `theme.py` with live glyph-cache refresh and light-mode keyboard/heatmap palettes.
- **Tabbed Stats Dashboard:** Segmented `Overview` · `Heatmap` · `History` navigation controllable via mouse click or `←`/`→`/`Tab`.
- **WPM & Accuracy Trend Chart:** Native Pygame line/area chart on the Overview tab plotting up to 20 chronological sessions with gridlines and interactive hover tooltips.
- **Keyboard Error Heatmap:** Read-only mode on `KeyboardView` tinting keys from calm slate-green (`0 errors`) through amber to coral-red, with per-key error count labels and legend.
- **Live Session Heatmap (Practice Mode):** Toggleable real-time key heat indicator (`Settings` → **Live Heatmap** or Practice top bar **`heat`** pill). Uses a **colorblind-friendly growing, brightening border** (`1px` → `5px`) plus a proportional top heat meter bar instead of recoloring the whole keycap, so problem keys stay distinct from target and finger-zone fills.
- **Visual Feedback Submenu (`Settings` → `Visual Feedback`):** Streamlined 8-row submenu holding independent, non-color-only feedback controls: **Live Heat Borders**, **Heat Bars**, **Correct Fade** (`80–600ms` release after `KEYUP`), **Wrong/Other Fade** (`0–320ms` release after `KEYUP`), **Pulse on Miss** (red pulse only after a miss, speeding up on consecutive misses), **Wrong-Key Shake** (now default `on`), and **Caret Style** (`line` / `block` / `underline`). Key press depth (2px dip) and flash sustain are now tied directly to physical key hold (`KEYUP`).
- **Results Keyboard-First Navigation:** `←`/`→` select between **Weak Keys `[W]`**, **Restart `[Enter]`**, and **Main Menu `[M]`**, with a crisp outer focus ring and dedicated `W` / `M` / `Tab` shortcuts (still fully clickable with mouse hover sync).
- **Accessibility & Navigation Principles:** Documented Colorblind-Friendly (never color alone) and Keyboard-First (+ Mouse-Friendly) design principles in [`plan.md`](plan.md).
- **Session History Table:** Striped History tab displaying up to 12 most recent sessions (`DATE / TIME`, `WPM`, `ACC`, `MODE`, `ERRORS`).
- **Results WPM Sparkline:** Per-second `wpm_history` sampling in `TypingEngine` rendered as a pace curve with peak readout on the Results card.
- **Practice Weak Keys:** Clickable Results button launching Practice Mode weighted toward the session's top mistyped characters (`target_error_keys`).
- **Project Tracking Docs:** Added [`plan.md`](plan.md) for active branch milestones and this `CHANGELOG.md`.

### Changed
- **Stats Aggregation:** `stats_manager.compute_stats_summary()` now normalizes single-character error keys to uppercase (merging legacy uppercase and newer lowercase logs) and excludes `[overflow]` from top focus keys.
- **Targeted Practice Support:** `TypingEngine.reset(target_error_keys=...)` now passes focused keys through to `WordGenerator.generate_block()`.
- **Settings Navigation:** Pressing `Enter` in **Settings** now saves and returns to the previous screen instead of toggling the focused option (`←`/`→`/`Space` or click adjust values).

### Fixed
- **BUG-003:** Cached `stats_manager.compute_stats_summary()` on entering `STATS_VIEW` instead of reading `session_logs.json` every frame at 60 FPS.
- **BUG-004:** Raised recent sessions limit in `compute_stats_summary()` from `5` to `12` (`recent_tests`) plus `20` chronological entries (`chart_tests`).

---

## [0.2.0] - 2026-12-18 (`NewUIdesign` — Milestones 1 & 2, `e0ef356`)

### Added
- **Design System:** Centralized color, border, surface, and radius tokens in [`theme.py`](theme.py); expanded [`font_loader.py`](font_loader.py) with title, heading, bold label/nav, and small JetBrains Mono tiers.
- **Settings Screen & Persistence:** Added [`settings_manager.py`](settings_manager.py) (`settings.json`) and `AppScreenState.SETTINGS_VIEW`, accessible from both the Home Menu and every module's Pause Menu. Includes **Zen Typing**, **Finger Zones**, **Input Mode**, **Punctuation**, and **Numbers**.
- **Clickable Top Nav Pill Bar:** Mode, target, input mode, punctuation, numbers, and Practice `zones` pills with optional **Zen Typing** auto-fade while actively typing.
- **Full 60% ANSI Keyboard:** Rebuilt [`layout.py`](layout.py) as a proportional 15-unit grid adding `` ` ``, `Tab`, `Caps`, `LShift`, and `RShift`, with JetBrains Mono labels, deck chassis, and `F`/`J` homing bars in [`view.py`](view.py).
- **Finger-Zone Guides:** Toggleable muted slate-pastel finger-column tints with compact legend strip (Practice top bar `zones` pill and Settings toggle).
- **Bug Tracker & Git Hygiene:** Created [`bugs.md`](bugs.md) and [`.gitignore`](.gitignore).

### Changed
- **Home Hub Redesign:** Minimal geometric vector icons, hairline card borders, `"SOON"` pill badge on Lessons, and keycap-style footer hints.
- **Home Menu Order & Labels:** Reordered and renamed to **Lessons**, **Practice**, **Evaluations**, **Stats**, **Settings**, **Exit**.
- **Streamlined Pause Menus:** Moved global typing/display preferences into **Settings** while keeping session-specific controls (`Mode Category`, `Target` / `Word Count`) and quick actions (`Resume`, `Restart`, `Settings`, `Main Menu`) in Pause.
- **Default Input Mode:** Changed default to `stop on error` (`InputMode.MODE_A`) and placed it first in all option lists and cycle orders.
- **Results Modal Title:** Retitled from `TEST COMPLETED` to `RESULTS` and added clickable action buttons (`Restart`, `Main Menu`).
- **Zen Typing Default:** Defaults to `off` so the top bar and footer stay visible while typing unless toggled on in Settings.

### Fixed
- **BUG-001:** Unified Home Menu mouse hover and click hitboxes with `renderer.home_item_rects`.
- **BUG-002:** Added `resolve_target_keys()` for opposite-`Shift` + base key highlighting on uppercase letters and shifted symbols (`!`, `?`, `:`, etc.).
- **BUG-005:** Fixed accuracy always reporting `100%` in `stop on error` mode by computing `correct_keystrokes / total_keystrokes` in `engine.py`.

### Removed
- Deleted unused legacy `controller.py` and dead stub functions (`_launch_home_selection`, `_handle_home_mouse`) in [`main.py`](main.py).

---

## [0.1.1] - 2026-12-05 (`dc08635` / `1dc4ebf`)

### Added
- **AI Story Mode Plan:** Added Phase 5 (AI Interactive Story Mode with dynamic passages, branching choices, virtual dice rolls, and typing metric integration) to [`backlog.md`](backlog.md).

### Fixed
- Bug fix session (`1dc4ebf`) stabilizing typing test flow, input handling, and session logging.

---

## [0.1.0] - 2026-09-15 (`1dd4d92` — Initial Commit)

### Added
- Initial **KeySight** Python/Pygame typing tutor with Home Menu hub, Typing Test (Time & Words modes), Practice Mode with live virtual keyboard, Stats Dashboard, contextual ESC pause menus, and persistent `session_logs.json` tracking.
- Smooth scrolling 3-line viewport with ease-out caret glide, glyph caching, and JetBrains Mono font loading.
- Core project documentation: [`README.md`](README.md), [`backlog.md`](backlog.md), and [`dev_log.md`](dev_log.md).

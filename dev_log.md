# KeySight Developer Log

## [2026-08-23] - Migration & Planning
- **Event:** Migrated the project from Hermes Agent to Google Antigravity.
- **Analysis:** Analyzed codebase strengths (clean MVC structure, error tracking, decay timers) and weaknesses (sluggish `KEYUP` processing, lack of shift key mapping, hardcoded single-run flow).
- **Plan:** Devised an overhaul plan (Phase 1 & 2) covering input responsiveness, state machine execution, and backlog setup. Created `README.md` and `backlog.md`.
- **Refactor Completed:** Upgraded input handling (`KEYDOWN`), decoupled layout logic, separated view decays, built a `ScreenState` menu manager with multiple lessons, and verified visual/syntax layout compilation. Ready for user execution.

## [2026-12-18] - UI Overhaul (`NewUIdesign` → `main`) & Milestone 4 Polish
- **Design System & Settings:** Centralized color/spacing tokens in `theme.py`, added persistent Settings (`settings_manager.py` → `settings.json`) with a dedicated Visual Feedback submenu, Zen Typing auto-fade, and a curated **Theme Picker** (`dark`, `nord`, `gruvbox`, `light`) with live glyph-cache refresh and light-mode keyboard/heatmap palettes.
- **Virtual Keyboard & Accuracy:** Rebuilt `layout.py` & `view.py` as a proportional 15-unit 60% ANSI keyboard with opposite-`Shift` highlighting, toggleable Finger-Zone guides, and colorblind-friendly heat borders/bars. Fixed accuracy reporting in `stop on error` mode.
- **Stats Dashboard & Results:** Cached stats loading on screen entry, added tabbed Overview / Heatmap / History views with a native WPM & Accuracy trend chart, and upgraded Results with a per-second WPM sparkline and **Practice Weak Keys** action.
- **Repo Hygiene & Docs:** Untracked `__pycache__/*.pyc`, updated `README.md`, `plan.md`, and `dev_log.md`. Next up: Module Hub Pages & Sub-Sections (`feat/practice-hub`, `feat/lessons-mode`, `feat/evaluations-hub`).

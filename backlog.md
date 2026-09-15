# KeySight Feature Backlog

## Phase 1 & 2: Core Refactor (Current)
- [x] Create project documentation (README, Backlog, Dev Log).
- [ ] Overhaul input system to use `pygame.KEYDOWN` (instant response).
- [ ] Add Shift-state modifier mapping for capital letters and symbol support.
- [ ] Implement robust state machine in `main.py` (`ScreenState`: `MENU`, `TYPING`, `RESULTS`).

## Phase 3: Targeted Practice & Modes
- [ ] **Mode Options:**
    - **Classic Mode:** The cursor won't advance until correct key is pressed (current).
    - **Strict Mode:** Cursor advances even on typos (rendered in red). User must press `Backspace` to delete mistakes and correct them.
- [ ] **Targeted Practice Generator:**
    - Read `session_logs.json` to find keys with the highest error rates.
    - Generate custom texts prioritizing those keys.
- [ ] **Keybr-Style Progressive Practice Mode:**
    - Adaptive lesson progression that unlocks keys sequentially based on confidence & error metrics.

## Phase 4: Heatmaps & Enhanced UI
- [ ] **Stats Dashboard:** Visual chart in-game tracking historical WPM and accuracy over sessions.
- [ ] **Keyboard Heatmap:** Color-code virtual keyboard keys dynamically (redder for more frequent errors, greener for consistent accuracy) based on history.

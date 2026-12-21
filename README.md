# KeySight: Visual Typing Tutor

KeySight is an interactive Python/Pygame typing tutor featuring a modern Home Menu hub with animated module previews, a dual-mode Practice Hub (Key Burner, Falling Words, Falling Letters, Combo Sprint) with Top 5 high scores, a proportional 60% virtual keyboard visualizer, timed/word-count Evaluations, a Settings & Visual Feedback system with curated themes, and a Stats Dashboard with trend charts and error heatmaps.

---

## Features

### 🏠 Main Menu Hub
Keyboard-first, mouse-friendly hub with a compact **`KEYSIGHT`** header, a **top-left `Exit` button**, a **Hero Banner** featuring an expanded animated backdrop of the highlighted module's icon, and a **2×3 module grid**:
- **Lessons** *(coming soon)* — Progressive keybr-style finger drills
- **Practice** — Dual-mode exercise & typing game hub (`Endless` / `Ranked`)
- **Evaluations** — Timed or word-count typing tests with live metrics
- **Stats** — Overview trends, keyboard error heatmap, and recent session history
- **Settings** — Curated themes, Visual Feedback tuning, Zen Typing, and default input preferences
- **Story Mode** *(coming soon)* — Generative AI interactive story module

### 🎯 Practice Hub (Endless & Ranked Modes)
A 3-column **Hero Banner** (description + synced `Endless | Ranked` toggle + **Top 5 High Scores** + live procedural preview animation) paired with a 6-slot exercise grid (3-column, responsive to 2-column):
- **Key Burner** — Adaptive multi-line word stream with the live 60% virtual keyboard, Shift highlighting, and finger-zone guides.
  - *Endless:* Chill heat-adaptive sandbox with Pause → Finish & Summary.
  - *Ranked:* Same word stream & keyboard with heat locked ON, 100% performance-driven fires, 100 HP bar, difficulty stages (fire threshold + keystroke chip damage), escalating repeat-miss penalties, and `+5 HP` extinguish recovery reward.
- **Falling Words** — Whole-word lock-on arcade game. *Ranked:* 5 lives, wave speed ramp, bottom danger line. *Endless:* relaxed pace, no lives lost.
- **Falling Letters** — 3-column split-hand letter drop: left- and right-hand letters descend in their exact keyboard column positions while the center column displays vertically centered current + upcoming words and a mini 60% visual keyboard. *Ranked:* ramping speed + danger line. *Endless:* custom speed (`0.5x`–`2.0x`), no danger line.
- **Combo Sprint** — Accuracy-streak multiplier challenge (`1x` → `4x MAX`). *Ranked:* `30s`/`60s` sprint. *Endless:* untimed flow mode.
- *2 open slots reserved for future exercises.*

### ⌨ Evaluations (Typing Test)
- **Time mode**: 15s / 30s / 60s countdown tests
- **Words mode**: Complete a fixed set of 10 / 25 / 50 / 100 words
- Live **WPM**, **RAW**, and **Accuracy** tracked in real time
- Clickable top nav pill bar with optional **Zen Typing** auto-fade while typing
- Optional **Punctuation** and **Numbers** modifiers
- Three **Input Modes**:
  - `Stop on Error` *(default)* — Cursor does not advance until the correct key is pressed
  - `Standard` — Advance on error, record mistake
  - `Required Backspace` — Input blocked until the error position is backspaced
- Smooth scrolling text viewport with animated caret (`line`, `block`, or `underline`)
- **Results** overlay with WPM, RAW, Accuracy, per-second WPM sparkline, top mistyped keys, and a one-click **Practice Weak Keys** action

### 📊 Stats Dashboard
- **Overview tab**: Total tests run, average & top WPM, average accuracy, and an interactive **WPM & Accuracy Trend Chart** with hover tooltips
- **Heatmap tab**: Read-only virtual keyboard error heatmap highlighting high-error keys
- **History tab**: Recent session entries with WPM, accuracy, category, and target

### ⚙ Settings & Curated Themes
- Accessible from both the Home Hub and any Pause Menu; persisted automatically to `settings.json`
- **Curated Theme Picker**: `dark` (Monkey Dark), `nord`, `gruvbox`, and `light`
- **Visual Feedback submenu**: Live Heat Borders, Heat Bars, Correct/Wrong Fade durations, Pulse on Miss, Wrong-Key Shake, and Caret Style
- **Global Preferences**: Zen Typing, Finger Zones, Default Input Mode, Punctuation, and Numbers

### ⏸ Contextual Pause Menus (ESC)
Each module has its own streamlined pause menu with session-specific controls plus quick access to **Settings**, **Resume**, **Restart**, **Practice Hub** (where applicable), and **Main Menu**.

---

## Getting Started

### Prerequisites

```bash
pip install pygame
```

JetBrains Mono fonts are auto-downloaded on first launch if not present.

### Running the App

```bash
python main.py
```

---

## Controls

### Main Menu
| Key | Action |
|-----|--------|
| `←` / `→` / `↑` / `↓` (or `WASD`) | Navigate the 2×3 module grid |
| `↑` (from top row) / `Tab` / `ESC` | Focus top-left **Exit** button |
| `Enter` / `Space` / Click | Launch highlighted module (or exit when on `Exit`) |

### Practice Hub
| Key | Action |
|-----|--------|
| `←` / `→` / `↑` / `↓` (or `WASD`) | Highlight exercise card |
| `↑` (from top row) | Focus top-left **← Menu** button |
| `Enter` (1st press) / Click card | Arm the `Endless \| Ranked` mode toggle (pulsing border) |
| `←` / `→` (when armed) or `Space` / `Tab` | Switch between **Endless** and **Ranked** |
| `Enter` (2nd press) / Click armed card | Launch exercise in the chosen mode |
| `ESC` / `Backspace` | Cancel mode select (or return to Main Menu) |

### Evaluations & Typing Games
| Key | Action |
|-----|--------|
| Type | Begin / play |
| `Space` | Confirm word (Evaluations, Key Burner, Combo Sprint) |
| `Backspace` | Erase / unlock (Evaluations, Falling Words) |
| `[` / `]` | Adjust drop speed in **Falling Letters (Endless)** |
| `Tab` | Restart immediately |
| `ESC` | Toggle contextual pause menu |

### Results Overlay
| Key | Action |
|-----|--------|
| `←` / `→` | Select action button |
| `Enter` / Click | Activate selected button |
| `Tab` | Restart |
| `W` | Practice Weak Keys (when errors were recorded) |
| `M` | Return to Main Menu |

### Settings & Visual Feedback
| Key | Action |
|-----|--------|
| `↑` / `↓` (or `W` / `S`) | Navigate rows |
| `←` / `→` / `Space` / Click | Cycle or toggle option |
| `Enter` | Open submenu or save & return |
| `ESC` / `Backspace` | Save & go back |

### Stats Dashboard
| Key | Action |
|-----|--------|
| `←` / `→` / `Tab` / Click | Switch between Overview, Heatmap, and History tabs |
| `ESC` / `Backspace` | Return to Main Menu |

---

## Project Structure

```
keysight_tutor/
├── main.py               # Application hub, event loop, state machine
├── engine.py             # TypingEngine — typing logic, metrics, pause/resume
├── renderer.py           # Renderer — Main Menu, typing screens, charts, overlays, settings UI
├── hub_ui.py             # Practice Hub — 3-col Hero, Top 5 scores, live previews, exercise grid
├── practice_games.py     # KeyBurnerRankedState, FallingWordsGame, FallingLettersGame, ComboSprintGame
├── model.py              # Data models: CharState, InputMode, TestCategory, AppScreenState, WordGenerator
├── view.py               # KeyboardView — proportional 60% virtual keyboard & heatmap
├── layout.py             # KEYBOARD_LAYOUT, finger zones & Shift key resolution
├── theme.py              # Design tokens & curated themes (dark, nord, gruvbox, light)
├── font_loader.py        # FontManager — JetBrains Mono loader + glyph utilities
├── settings_manager.py   # Settings persistence (settings.json)
├── stats_manager.py      # Session logs + Practice Top 5 score persistence
├── design/               # Theme/layout mockups & experimental UI prototypes
├── session_logs.json     # Auto-created: persisted test result history
├── practice_scores.json  # Auto-created: persisted Practice Top 5 scores per mode
├── settings.json         # Auto-created: persisted user preferences
├── plan.md               # Active roadmap, milestones & future backlog
├── CHANGELOG.md          # Release & branch history
├── bugs.md               # Bug tracker (BUG-###)
└── README.md             # This file
```

---

## Documentation System

KeySight keeps 4 focused, non-overlapping docs:
- **[README.md](README.md)** — Current features, controls, and project structure
- **[plan.md](plan.md)** — Active roadmap, completed milestones, and future feature branches
- **[CHANGELOG.md](CHANGELOG.md)** — Release and branch history
- **[bugs.md](bugs.md)** — Open and fixed bug tracker

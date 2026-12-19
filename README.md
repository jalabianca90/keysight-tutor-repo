# KeySight: Visual Typing Tutor

KeySight is an interactive Python/Pygame typing tutor with a modern Home Menu hub, proportional 60% virtual keyboard visualizer, multiple evaluation modes, a dedicated Settings & Visual Feedback system, curated themes, and a Stats Dashboard with trend charts and error heatmaps.

---

## Features

### 🏠 Home Menu Hub
The application launches directly to a keyboard-first, mouse-friendly hub:
- **Lessons** *(coming soon)* — Progressive keybr-style finger drills
- **Practice** — Guided typing with live 60% virtual keyboard, Shift highlighting & finger-zone guides
- **Evaluations** — Timed or word-count typing tests with live metrics
- **Stats** — Overview trends, keyboard error heatmap, and recent session history
- **Settings** — Curated themes, Visual Feedback tuning, Zen Typing, and default input preferences
- **Exit** — Quit application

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

### 🎹 Practice Mode
- Proportional 15-unit **60% ANSI virtual keyboard** (`Tab`, `Caps`, `LShift`, `RShift`, `F`/`J` homing bars)
- **Target highlight** on the expected key plus opposite-`Shift` highlighting for capitals and shifted symbols
- Toggleable **Finger-Zone Guides** with compact legend strip
- Colorblind-friendly **Visual Feedback** options: Live Heat Borders, Heat Bars, Correct/Wrong release fades, Pulse on Miss, and Wrong-Key Shake
- Independent engine from Evaluations — settings and progress stay separate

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
Each module has its own streamlined pause menu with session-specific controls plus quick access to **Settings**, **Resume**, **Restart**, and **Main Menu**.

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

### Home Menu
| Key | Action |
|-----|--------|
| `↑` / `↓` (or `W` / `S`) | Navigate menu items |
| `Enter` / `Space` / Click | Select / launch module |

### Evaluations & Practice Mode
| Key | Action |
|-----|--------|
| Type | Begin session |
| `Space` | Confirm current word |
| `Backspace` | Erase last character (disabled in Stop-on-Error mode) |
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
| `ESC` / `Backspace` | Return to Home Menu |

---

## Project Structure

```
keysight_tutor/
├── main.py             # Application hub, event loop, state machine
├── engine.py           # TypingEngine — typing logic, metrics, pause/resume
├── renderer.py         # Renderer — all screens, charts, overlays, settings UI
├── model.py            # Data models: CharState, InputMode, TestCategory, AppScreenState, WordGenerator
├── view.py             # KeyboardView — proportional 60% virtual keyboard & heatmap
├── layout.py           # KEYBOARD_LAYOUT, finger zones & Shift key resolution
├── theme.py            # Design tokens & curated themes (dark, nord, gruvbox, light)
├── font_loader.py      # FontManager — JetBrains Mono loader + glyph utilities
├── settings_manager.py # Settings persistence (settings.json)
├── stats_manager.py    # Session log I/O + stats & chart aggregation
├── session_logs.json   # Auto-created: persisted test result history
├── settings.json       # Auto-created: persisted user preferences
├── plan.md             # Implementation roadmap & upcoming milestones
├── backlog.md          # Long-term feature backlog
├── bugs.md             # Bug tracker
└── README.md           # This file
```

---

## Roadmap

See [plan.md](plan.md) for active milestones (including Module Hub Pages with Practice exercises & typing games) and [backlog.md](backlog.md) for long-term ideas.

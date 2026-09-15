# KeySight: Visual Typing Tutor

KeySight is an interactive Python/Pygame typing tutor with a full Home Menu hub, virtual keyboard visualizer, multiple test modes, contextual pause menus, and persistent session stats tracking.

---

## Features

### 🏠 Home Menu Hub
The application launches directly to a main hub where you choose a mode:
- **Typing Test** — Timed or word-count typing tests
- **Practice Mode** — Free typing with live virtual keyboard guidance
- **Lessons** *(coming soon)* — Progressive keybr-style finger drills
- **Stats Dashboard** — Session history, WPM trends & error analysis

### ⌨ Typing Test Mode
- **Time mode**: 15s / 30s / 60s countdown tests
- **Words mode**: Complete a fixed set of 10 / 25 / 50 / 100 words; time taken is reported
- Live **WPM**, **RAW**, and **Accuracy** tracked in real time
- Optional **Punctuation** and **Numbers** modifiers
- Three **Input Modes**:
  - `Standard` — Advance on error, record mistake
  - `Stop on Error` — Cursor does not advance until correct key is pressed (backspace disabled)
  - `Required Backspace` — All input blocked until the error position is backspaced
- Smooth **scrolling text viewport** with animated caret (glide + blink)
- Results screen on completion with WPM, RAW, ACC, and top mistyped keys

### 🎹 Practice Mode
- Full **virtual keyboard visualizer** rendered below the text viewport
- **Gold highlight** on the current target key
- **Green** flash on correct keypress, **Red** flash on wrong key
- Independent engine from the test mode — settings and progress are separate

### 📊 Stats Dashboard
- Total tests run, average WPM, top WPM, average accuracy
- Top 5 most mistyped key targets across all sessions
- Last 8 session entries with WPM, accuracy, test category, and target

### ⏸ Contextual Pause Menus (ESC)
Each module has its own tailored pause menu:
- **Typing Test Pause** — Adjust Mode Category, Target, Input Mode, Punctuation, Numbers; Resume / Restart / Main Menu
- **Practice Pause** — Adjust Input Mode; Resume / Restart Practice / Main Menu
- **Lessons Pause** — Resume / Main Menu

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
| `↑` / `↓` | Navigate menu items |
| `Enter` / `Space` | Select / launch module |

### Typing Test & Practice Mode
| Key | Action |
|-----|--------|
| Type | Begin test / practice |
| `Space` | Confirm current word |
| `Backspace` | Erase last character (disabled in Stop-on-Error mode) |
| `Tab` | Restart test immediately |
| `Enter` | Restart (only on results screen) |
| `ESC` | Toggle contextual pause menu |

### Pause Menu (any module)
| Key | Action |
|-----|--------|
| `↑` / `↓` | Navigate items |
| `Enter` / `Space` | Select / toggle setting |
| `ESC` | Resume (close menu) |

### Stats View
| Key | Action |
|-----|--------|
| `ESC` / `Backspace` | Return to Home Menu |

---

## Project Structure

```
keysight_tutor/
├── main.py          # Application hub, event loop, state machine
├── engine.py        # TypingEngine — game logic, metrics, pause/resume
├── renderer.py      # Renderer — all screen draw methods
├── model.py         # Data models: CharState, InputMode, TestCategory, AppScreenState, WordGenerator
├── view.py          # KeyboardView — virtual keyboard visualizer
├── layout.py        # KEYBOARD_LAYOUT — relative key positions
├── font_loader.py   # FontManager — JetBrains Mono loader + glyph utilities
├── stats_manager.py # Session log I/O + stats aggregation
├── session_logs.json# Auto-created: persisted test result history
├── backlog.md       # Feature backlog
└── README.md        # This file
```

---

## Backlog

See [backlog.md](backlog.md) for planned features including:
- Progressive lessons module with per-key drills and accuracy-gated unlocks
- Practice Mode: error-key focused word generation
- Custom word list support

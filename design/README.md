# Design & Prototyping Sandbox

Working folder for theme mockups, layout options, and experimental UI prototypes before anything is built into the core app.

## Ground Rules

- **Organize by topic:** Group related options into subfolders or use descriptive prefixes (e.g., `lessons-hub/`, `hero-shadow/`, or `YYYY-MM-DD_topic_opt-a.py`).
- **One-way promotion:** Never import from `design/` in the main application. Once an option is chosen, implement it cleanly in the shared modules (`theme.py`, `hub_ui.py`, `renderer.py`, etc.).
- **Keep it tidy:** Prune superseded mockups or large throwaway renders once a feature is merged, and decide per-file whether generated images belong in Git or `.gitignore`.
- **Stay aligned with project principles:** Prototypes should still respect KeySight's core principles documented in [`../plan.md`](../plan.md) — Colorblind-Friendly, Keyboard-First (+ Mouse-Friendly), and Reusable Components (DRY & Uniform).

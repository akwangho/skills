# skills

A collection of reusable agent skills (task-specific instruction sets for AI
coding agents), each in its own folder with a `SKILL.md` plus reference docs
and utility scripts.

## Skills

| Skill | What it does |
|---|---|
| [google-flow](google-flow/) | Drive Google Flow (flow.google.com) via the `google-flow-skill` CLI + Playwright: one-time headed Google login, then fully headless background image/video generation (Nano Banana models), API download, credit checks. Includes a zh-TW selector patch snapshot for the runtime. |
| [bilibili-creator-ops](bilibili-creator-ops/) | Batch-operate Bilibili creator-center (member.bilibili.com) through the user's logged-in Chrome tab via AppleScript JS injection: enumerate submissions, toggle visibility (公開可見), risk-control backoff, independent verification. |

## Structure convention

```
skill-name/
├── SKILL.md        # frontmatter (name, description) + workflow instructions
├── reference.md    # detailed API/selector/reference notes
├── patches/        # (optional) known-good patched runtime snapshots
└── scripts/        # (optional) reusable utility scripts
```

## Adding a skill

1. Create `skills/<name>/SKILL.md` with YAML frontmatter (`name`, `description`).
2. Keep `SKILL.md` under ~500 lines; push detail into `reference.md`.
3. Put reusable scripts in `scripts/` with no machine-specific absolute paths.
4. Never commit credentials, cookies, tokens, or browser profiles.
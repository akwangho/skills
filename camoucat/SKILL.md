---
name: camoucat
description: Operate the Gemini web UI (gemini.google.com) through the camoufox-cli anti-detect browser to generate images with Nano Banana 3 for free — one-time headed Google login, then fully headless generation with original-size download capture. Use when the user asks to generate images via Gemini UI, or as a fallback image platform when Google Flow is rate-limited or blocked.
---

# Camoucat — Gemini UI image generation

（前身名稱 gemini-image；工具為 camoufox-cli。帳號 email 一律記在本地登錄檔 `~/.config/ai-image-accounts.md`，不寫進本 skill。）

Drive the Gemini web interface with [`camoufox-cli`](https://github.com/Bin-Huang/camoufox-cli)
(anti-detect Firefox; C++-level fingerprint spoofing). Flow verified end-to-end on a zh-TW
account 2026-12-29: prompt submitted → 「你的圖片準備好了」 → 1152x864 JPEG downloaded via the
lightbox 「下載」 menu item captured from the `playwright-artifacts-*` temp dir.

## Why this instead of Playwright

Playwright/Puppeteer leak automation flags; Gemini's anti-abuse can flag such sessions
(`PUBLIC_ERROR_UNUSUAL_ACTIVITY` was observed on Flow with a Playwright profile while the same
account worked in the user's own browser). Camoufox patches the fingerprint at the browser
level; the same logged-in profile then works headless.

## 1. Install (once)

```bash
npm config set allow-scripts=camoufox-cli,better-sqlite3 --location=user
npm install -g camoufox-cli        # Node.js 20.10+; v0.8.0 verified
camoufox-cli install               # download the Camoufox browser (~150MB)
mkdir -p ~/.camoufox-profiles/master
```

Note: the `image-gen` skill (joneshong-skills) references a `--profile-mode master` lease flag
that no published camoufox-cli release has. Use plain `--persistent <dir>` instead — fine for
sequential use; serialize concurrent runs yourself (a lockfile) if needed.

## 2. One-time login (headed — the user signs in)

```bash
nohup camoufox-cli --session gemini --persistent ~/.camoufox-profiles/master --headed \
  open 'https://gemini.google.com/app?hl=zh-TW' > /tmp/camoufox_open.log 2>&1 &
```

- A visible Firefox window opens; the user completes Google sign-in manually.
- The session **name must be repeated on every command** (`--session gemini`); omitting it
  targets the "default" session and errors with "Browser not launched".
- Verify: `camoufox-cli --session gemini snapshot -i` shows the sidebar and the prompt textbox.

## 3. Generate (headless afterwards)

All commands below need `--session gemini`.

```bash
# 3.1 find the prompt textbox + fill (do NOT press Enter — a long prompt switches the
#     box to multi-line mode and Enter only inserts a newline)
camoufox-cli --session gemini snapshot | grep -n "請輸入 Gemini 提示詞"   # e.g. ref=e76
camoufox-cli --session gemini fill @e76 "畫一張圖：…，吉卜力風格"

# 3.2 the 「傳送訊息」 button only appears AFTER the box has text; re-snapshot and click it
camoufox-cli --session gemini snapshot | grep "傳送訊息"                # e.g. ref=e81
camoufox-cli --session gemini click @e81

# 3.3 wait for the result
camoufox-cli --session gemini wait 30000
camoufox-cli --session gemini snapshot | grep -E "你的圖片準備好了|正在使用 Nano Banana"
#   「正在使用 Nano Banana 3 生成圖片」 is the in-progress status (Gemini web uses Nano
#   Banana 3, same model as Flow); typical completion in 60–120 s.
```

## 4. Download the original file

The generated image is rendered from a **blob: URL** — there is no public googleusercontent
src in the DOM, so take the download route:

1. Click the image button (`button[aria-label="(由 AI 生成)"]`) — opens the lightbox
   (dialog "顯示大圖的燈箱"), which is an *editing* view (復原/重做/變換風格…), not a viewer.
2. Click the lightbox 「更多選項」 → menu items: 共用 / 複製 / **下載**.
3. Capture the artifact:

```bash
touch /tmp/dl.marker && sleep 1
camoufox-cli --session gemini click @e19     # the 下載 menuitem ref from the snapshot
sleep 8
newest=$(find "$(getconf DARWIN_USER_TEMP_DIR)"playwright-artifacts-* -type f \
        -newer /tmp/dl.marker 2>/dev/null | head -1)
cp "$newest" /tmp/out.jpg
file /tmp/out.jpg                            # expect JPEG, e.g. 1152x864, ~840KB
camoufox-cli --session gemini close          # IMPORTANT: artifact dirs are deleted on close
```

- Copy the artifact **before** `close` — the temp dir is removed with the session.
- `eval` works for probing (`eval "JSON.stringify([...document.querySelectorAll('img')].map(i=>i.src))"`)
  but the generated image only exposes a blob URL, hence the download route.

## 5. Reference images (untested)

Gemini web supports image attachment via the 「上傳與工具」 button next to the prompt box, but
the file-chooser/attachment flow has not been mapped yet (2026-12-29). If a reference image is
required and this route fails, fall back to Google Flow
(see `../google-flow/SKILL.md`, maseQ upload + tile-menu attach).

## Pitfalls

| Symptom | Cause / fix |
|---|---|
| "Browser not launched" on snapshot/click | Forgot `--session gemini` on that command |
| Enter submits nothing / inserts newline | Long prompt turns the box multi-line; always click 「傳送訊息」 |
| 傳送訊息 button missing | It appears only after the textbox has text |
| Stuck on 「正在使用 Nano Banana 3 生成圖片」 | Keep waiting; 60–120 s is normal, the status text stays in the DOM even after success — check for 「你的圖片準備好了」 instead |
| No 「下載原尺寸圖片」 anywhere | Gemini UI changed; the download lives in lightbox 「更多選項」 → 「下載」 |
| Artifact dir empty | Download click raced the marker; retry the click, then re-`find` |
| Output ratio varies | Gemini picks the ratio from the prompt text (observed 1152x864 and 1408x768 on the same day); put 「圖片比例是4:3」 style wording in the prompt when the ratio matters |
| Thinking mode quality | ~2 images/day on free tier; Flash (default) is ~100/day |

## Camoucat 遷移實驗（2026-12-29，已回退）

曾把底層換成正式的 Camoucat（daijro/camoucat，npm `camoucat@0.5.12` + browser
`159.0-beta.48`，driver 腳本走 Playwright API），結果：
1. **畫面顯示異常**（大量字元與圖形渲染不出來 — 使用者目視確認）；
2. **Gemini 登入狀態在執行中掉線**（回應「您登入了沒？…無法為您建立任何圖片」，有頭與 headless 都會）；
3. `npx camoucat fetch` 會把 camoufox-cli 的瀏覽器快取整個換成 Camoucat.app beta.48。
已回退：刪除 Camoucat.app、`camoufox-cli install` 重裝 159.0-beta.43。結論：短期維持
camoufox-cli 0.8.0 + 其搭配的瀏覽器；等上游（Bin-Huang/camoufox-cli 或 CamouBrowser/skills
的 MCP 路線）正式支援 camoucat 再評估。

## Session hygiene

- One fresh chat per image is polite but not required; conversations persist in the account.
- `camoufox-cli --session gemini close` after each batch (daemon exits when the last tab closes).
- The master profile keeps the Google session; re-login only when Gemini asks again.

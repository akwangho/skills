---
name: google-flow
description: Operate Google Flow (flow.google.com) through the google-flow-skill CLI plus Playwright - one-time headed Google login, then fully headless background image/video generation (Nano Banana models), API-based asset download, and credit checks. Use when the user asks to generate images or videos in Google Flow, check Flow credits/projects, or debug Flow automation (locale, selector, or login issues).
---

# Google Flow automation

Drives Google Flow with the third-party [`google-flow-skill`](https://github.com/DiegoLopez0208/google-flow-skill) runtime (v2.3.0, Python + Playwright). Key facts learned from a real run (2026-12, zh-TW account):

- The runtime uses a **dedicated Chrome profile** at `~/.google-flow-skill/session/flowbot-profile` — it never touches the user's main Chrome.
- **One manual login is required** (Google does not allow silently reusing a session). After login the storage state is persisted, and **everything afterwards runs headless** (`FLOW_HEADLESS=true`) without occupying the screen.
- Flow's UI language follows the **Google account language**, not `--lang` or the system locale. For a zh-TW account the upstream selectors (Spanish/English) fail — the patched files in `patches/` fix this.
- **Image generation costs 0 credits** (only video consumes them). The account chip shows e.g. "50 點 Google Flow 點數".
- Downloads happen over a **pure-HTTP API** (locale-independent); the browser menu download is only a fallback.
- Generated images come back as **JPEG even though the CLI names them `.png`** — rename or detect with `file`.

## 1. Install (once)

Homebrew Python is PEP 668-managed, so use a venv:

```bash
python3 -m venv ~/.venvs/google-flow
~/.venvs/google-flow/bin/pip install --upgrade pip -q
~/.venvs/google-flow/bin/pip install "git+https://github.com/DiegoLopez0208/google-flow-skill.git@v2.3.0"
export PATH=~/.venvs/google-flow/bin:$PATH
google-flow --version   # expect: google-flow-skill 2.3.0 (pulls playwright ~1.66)
```

Requires Google Chrome installed (`channel="chrome"`); no separate `playwright install` needed.

## 2. Apply the zh-TW patches (once, after every reinstall)

The upstream selectors assume Spanish/English UI. `patches/` contains a known-good
snapshot of the 7 patched files (upstream v2.3.0 + zh-TW support, 2026-12). Overwrite
them into the venv's site-packages:

```bash
SP=~/.venvs/google-flow/lib/python3.14/site-packages   # adjust Python version if needed
SK="$(cd "$(dirname "$0")" && pwd)"                    # or the absolute path of this skill folder
cp "$SK/patches/flow.py" "$SP/flow.py"
cp "$SK/patches/flow_provider/"*.py "$SP/flow_provider/"
for f in "$SP/flow.py" "$SP"/flow_provider/*.py; do python3 -m py_compile "$f" || echo "FAIL $f"; done
```

See `patches/README.md` for what each patch changes, and `reference.md` for the
full zh-TW selector map.

## 3. One-time login (headed, user signs in)

```bash
export PATH=~/.venvs/google-flow/bin:$PATH
google-flow login
```

- Opens a **visible** Chrome window (skill's own profile — safe alongside the user's Chrome).
- The user completes Google sign-in (incl. 2FA) **manually**; the script polls up to
  ~10 minutes for the new-project button, then saves the session and closes.
- Upstream only matched Spanish "Proyecto nuevo"; the patched `flow.py` also accepts
  English/zh-TW labels. Note: `session_exists()` only checks the profile dir is
  non-empty, so the session is saved even if detection times out.
- Verify with `google-flow status`.

## 4. Generate (headless, background)

```bash
export PATH=~/.venvs/google-flow/bin:$PATH
FLOW_HEADLESS=true google-flow image \
  --prompt "A cute corgi wearing a tiny space suit, floating in space with a colorful nebula behind, digital art, vibrant colors" \
  --model "Nano Banana 3" --ratio 16:9 --count 1 \
  --name my_image --out /path/to/output-dir
```

- `--model` is substring-matched; known menu entries (zh-TW UI): `🍌 Nano Banana 3`,
  `🍌 Nano Banana 2.1`, `🍌 Nano Banana 2 Lite`.
- `--ratio` accepts `16:9`, `9:16`, etc.; if the project is already on the target ratio
  the step is skipped. `--count` 1–4 (radio labels are `"x 1"`…`"x 4"`, **with a space**).
- Flow: create/open project → read credits (best-effort) → select image mode →
  configure → type + submit prompt → wait for new tiles (DOM diff) → download via API.
- Check balance first with `FLOW_HEADLESS=true google-flow credits` (non-fatal on failure).
- After a run, verify the real format: `file out/my_image.png` — it is JPEG; rename to `.jpg`.

## 5. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Credits read fails, but generation works | Account-menu selector mismatch → run `scripts/flow-diag.py --dump` and update `RE_CREDITS`/chip selector in `credits.py` |
| "New project" button not found | New UI moved it: click the **Projects/專案 tab** first, then **新增專案 / Add New Project** (already patched in `project.py`) |
| Login detection fails but user did sign in | Session is still saved (profile dir non-empty); just re-run `google-flow status` |
| Selector fails after a Google UI update | `scripts/flow-diag.py --dump` dumps aria-labels of all interactive elements; `scripts/flow-explore3.py` / `flow-explore4.py` explore the project page and the ratio/model dropdowns. Remap the `SEL_*` constants accordingly |
| Generation blocked with HTTP 422 | Prompt tripped content-safety screening — rephrase the prompt; retrying the same text keeps failing |
| Onboarding overlay blocks clicks | Skip/跳過 button is handled in `project.py` (`SEL_WALKTHROUGH_SKIP`); press Escape if a settings panel lingers |

Run the diagnostic scripts with the venv interpreter:

```bash
~/.venvs/google-flow/bin/python3 scripts/flow-diag.py --dump
```

## 帳號庫存與切換（2026-12-29 更新）

| 帳號 | FLOW_HOME（profile 前綴） | 備註 |
|---|---|---|
| A | `~/.google-flow-skill` | akwangho@gmail.com，主要帳號，agent UI 完整 |
| B | `~/.google-flow-skill-acct2` | akwanghoho@gmail.com |
| C | `~/.google-flow-skill-acct3` | ruckusnetworks 帳號（2026-12-29 由使用者登入；自動化 profile 被風控中，手動可用） |
| D | `~/.google-flow-skill-acct4` | paul.ho@commscope.com（2026-12-29 新增登入） |

- 切換：`export FLOW_HOME="$HOME/.google-flow-skill-acctN"` + `FLOW_CHROME_PROFILE="$FLOW_HOME/session/flowbot-profile"`。
- 新增帳號：`mkdir -p $FLOW_HOME/session/flowbot-profile` 後跑 `google-flow login`（有頭視窗，使用者手動登入），完成後 `google-flow status` 驗證。
- `session_exists()` 只檢查 profile 目錄非空；真正可用性要用一次實際呼叫驗證。
- 帳號 email 可從 `session/flowbot-profile/Default/Preferences` 用 regex 撈出來記錄。

## 專案重用規則（重要）

- **同一個任務/工作階段一律重用同一個 project**：每次 CLI 呼叫都 `export FLOW_PROJECT_NAME="<任務專案名>"`，runtime 會 `ensure_project_by_name` 重用；不設這個變數時每次呼叫都會**建立新專案**，專案會爆炸增長。
- 事後清理：任務完成、圖片下載驗證完畢後，把本次建立的專案刪掉（使用者明確要求過不留垃圾專案）。

## Flow 代理模式開關（關鍵發現，2026-12-29）

- Prompt bar 旁有 `flow-agent-mode-switch button`（aria-label="Flow 代理"，aria-pressed）。
- **代理 ON 時**：`設定觸發條件` 按鈕是 `hidden`、設定面板只剩影片模型（Omni/Veo）、`--ratio` 無法設定。
- **代理 OFF 時**：設定觸發按鈕可見、模型選單出現 🍌 Nano Banana 系列、可設 4:3。
- 舊 UI 變體帳號（無代理開關元素）無法設定圖像比例，只能用預設（16:9）— 這種帳號不能用於需要非預設比例的任務。

## Nano Banana 3 批次生成實戰（2026-12-28/29，WordGo 33 句插圖）

- **`FLOW_SKIP_SELECT=1` 陷阱**：設了之後 CLI 完全跳過 `--model/--ratio/--count` 設定（沿用專案現值）。只有專案已預先設定好比例時才可用；否則 9:16/16:9 專案會照舊輸出錯誤比例。
- **張數**：Nano Banana 3 可能預設 x 2；每次都要確保面板 count radio 是 `x 1`（明確點擊，檢查 `aria-checked`）。
- **比例**：`--ratio 4:3` 對應 `crop_landscape`；設定後面板 aria-label 顯示「顯示比例：4:3」。**面板標籤可能說謊**（顯示 4:3 但實際輸出 9:16）— 每張下載後必須驗證尺寸。
- **尺寸守衛**：系統 `python3` 沒有 PIL；用 `sips -g pixelWidth -g pixelHeight` 判斷（4:3 必须 width>height），不符就重生成。
- **提示詞務必單行**：多行提示詞會被逐行送出（upstream bug；patched prompt.py 用 Shift+Enter，但單行最穩）。
- **配額**：Nano Banana 3 約 20 次/日/帳號（按生成「呼叫」計）。422 版權/內容安全失敗與 usage-limit 失敗**不計費**（Flow 明示「你無需為這項生成作業付費」），可直接重試。重置時間非整點午夜：觀察 20:39 起用後，01:35 與 05:40 仍未重置；建議下午（15:00 後）再試，或用新帳號輪替。
- **多帳號輪替**：usage limit 時切下一個 `FLOW_HOME`；先做一次「便宜探測」（trivial prompt）確認重置，別讓 runner 空轉 6 次重試。
- **輸出格式**：CLI 存 `<name>.png` 實為 JPEG，用 `file` 判斷後改名；用 PIL/sips 壓到目標大小（例：1280px、q82 → 200-320KB）。
- 佇列 runner 範例（多 pass、限額標記、帳號輪替、守衛）：`/tmp/wordgo2/flow_runner.sh`（2026-12-29 版本）。

## 參考圖（image-to-image）實戰（2026-12-29，WordGo 第六級 33 句重造）

- venv 的 `flow.py` 已擴充 `--image <file>` / `--refs a.png,b.png`（`_attach_refs` + `upload_media`），但 **tray 上傳按鈕在新帳號變體（acct2/acct4）上會靜默失效**：chooser 有開、set_files 有設，但 blob 讀取與 `maseQ` 上傳 RPC 完全沒發出。
- **可靠上傳法（已實測）**：直接打 `maseQ` batchexecute RPC。payload（f.req 內層 JSON）：
  `[[null,22,null,null,null,"<project-uuid>"], "<base64檔案>", "<mime>", 1, null,null,null,null, "<filename>", null, "<UUID大寫>", "<UUID大寫>"]`
  POST 到 `https://flow.google.com/_/AiSandboxAngularFrontend/data/batchexecute?rpcids=maseQ&source-path=%2Fproject%2F<uuid>&bl=<bl>&f.sid=<sid>`，body 為 `f.req=<urlencode([[[ "maseQ", <inner json>, null, "generic" ]]]）>&at=<at>`；session（at/sid/bl/cookies）用 `api.export_from_page(page)` 取得。回傳 `[<assetId>, <projectId>, <sceneId>, ...]`。實作見 `/tmp/wordgo3/gen_ref.py` 的 `upload_monkey_api()`（要做進 venv 時搬過去即可）。
- **附加（attach）正確姿勢**：上傳後 reload 專案頁 → canvas 會出現以檔名為 aria-label 的 tile（如 `monkey.png`）→ hover tile → 點 tile 上的「更多選項」→ menuitem「**新增至提示詞**」→ chip 出現在 `flow-ingredient-bar`。**驗證 chip img src 的 asb token 與 tile img src 一致**，確認附的是對的圖。
- **順序很重要**：先 attach、再打字、後送出。`submit_prompt()` 會先 Control+A 再打字，若先打字再 attach 也安全（chip 不在 contenteditable 內），但絕不要在 attach 後用 submit_prompt 重打。
- **Flow 代理模式**：新專案可能預設代理 ON（`button[aria-label="Flow 代理"][aria-pressed=true]`），此時設定面板只剩影片模型、無法設比例。點一下切 OFF 即可恢復 🍌 模型選單與比例設定。
- 上傳素材可能遇到一次性授權「我同意」按鈕（tray 內），要點掉授權才會繼續。
- 帳號變體差異（2026-12-29 觀察）：A（akwangho）有左側「上傳項目」、tray 上傳正常；B（akwanghoho）與 D（paul.ho@commscope）無「上傳項目」、tray 上傳靜默失效 → 一律走 maseQ API 上傳。專案重用時 `FLOW_PROJECT_NAME` 要**每帳號不同**（如 `wordgo-l6-simple-acct4`），state 檔才不會互踩。
- 尺寸守衛照舊：下載後 `sips -g pixelWidth -g pixelHeight` 確認橫向（4:3 → 1152x864）。

## 自動化瀏覽器被風控（PUBLIC_ERROR_UNUSUAL_ACTIVITY，2026-12-29）

- 現象：新登入的帳號（ruckusnetworks）用**自動化 profile**（Playwright/Chrome）生成時，一律回 `PUBLIC_ERROR_UNUSUAL_ACTIVITY`（純文字生成也被拒）；**同一帳號在使用者自己的瀏覽器**手動生成完全正常。
- 判讀：不是帳號整體被封，是「這個自動化 Chrome profile + session」被風控；錯誤從生成 RPC `Z9cAtf` 的回應看到（`type.googleapis.com/google.rpc.ErrorInfo`）。
- **退路（已成功）**：請使用者在**自己的瀏覽器**開 Flow、手動上傳參考圖 + 貼提示詞生成；agent 用 `api.list_asset_ids`/`asset_info`（raw 內含完整提示詞與參考圖 id）比對提示詞關鍵字下載對應資產。注意同一提示詞可能有多個資產（失敗殘留），以 raw 裡「是否帶參考圖 id + 時間戳」挑正確那筆。
- 錯誤卡的 UI 文字可能為空，偵測要靠 RPC 回應而非畫面文字。
- 帳號庫存補充：acct3 = ruckusnetworks 帳號（2026-12-29 登入，被風控中，手動可用）。

## More

- Full zh-TW selector table, UI structure notes, and code-path map: [reference.md](reference.md)
- Patched runtime snapshot + per-file change notes: [patches/README.md](patches/README.md)
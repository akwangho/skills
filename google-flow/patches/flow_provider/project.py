"""
Creating and navigating Flow projects.

Flow moved from labs.google/fx/.../tools/flow to flow.google.com in 2026. The old
domain still redirects, but pointing straight at the new one saves a hop and a
timeout.
"""
from .browser import get_page
import os

from .settings import DATA_DIR

FLOW_BASE_URL = "https://flow.google.com"

# flow-base-prompt-box is the prompt bar's custom element: once it is in the DOM,
# the project has finished rendering.
SEL_READY = "flow-base-prompt-box"
SEL_NEW_PROJECT = (
    'button:has-text("Proyecto nuevo"), '
    'button:has-text("New project"), '
    'button:has-text("新增專案"), '
    'button[aria-label*="royecto nuevo"]'
)
# New UI (2026-12): the new-project control lives under the projects tab
# (zh-TW: 專案), not on the homepage itself.
SEL_PROJECTS_TAB = (
    'button[role="tab"]:has-text("Proyectos"), '
    'button[role="tab"]:has-text("Projects"), '
    'button[role="tab"]:has-text("專案")'
)
SEL_WALKTHROUGH_SKIP = 'button:has-text("Skip"), button:has-text("跳過")'
SEL_DISMISS_BANNER = ('button[aria-label*="Dismiss"], '
                      'button[aria-label*="escartar banner"]')


async def _dismiss_fullscreen_viewer(page) -> None:
    """Press Escape to close any viewer that opened by accident."""
    try:
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(800)
    except Exception:
        pass


async def ensure_all_media_tab(page) -> None:
    """Leave the left panel showing all media.

    In the new UI those entries are mat-list-item elements, not buttons with a
    dashboard icon.
    """
    try:
        tab = page.locator('mat-list-item:has-text("dashboard")')
        if await tab.count() == 0:
            tab = page.locator('mat-list-item:has-text("Todos")')
        if await tab.count() == 0:
            # New UI (2026-12): the media filter is a row of buttons.
            tab = page.locator('button[aria-label="所有媒體"], '
                               'button[aria-label="All media"], '
                               'button[aria-label="Todo"], '
                               'button[aria-label="Todos"]')
        if await tab.count() and await tab.first.is_visible():
            await tab.first.click()
            await page.wait_for_timeout(1200)
    except Exception:
        pass


async def create_project() -> tuple[str, str]:
    """Create a new project. Returns (project_id, project_url)."""
    page = await get_page()
    await page.goto(FLOW_BASE_URL, wait_until="domcontentloaded")
    await page.wait_for_timeout(4000)

    # Dismiss the what's-new banner, modal, or first-run walkthrough.
    for sel in [SEL_DISMISS_BANNER, 'button[aria-current="true"]', SEL_WALKTHROUGH_SKIP]:
        try:
            b = page.locator(sel)
            if await b.count() and await b.first.is_visible():
                await b.first.click()
                await page.wait_for_timeout(800)
        except Exception:
            pass

    btn = page.locator(SEL_NEW_PROJECT)
    try:
        await btn.first.wait_for(state="visible", timeout=5000)
    except Exception:
        # New UI (2026-12): open the projects tab to reveal 新增專案.
        tab = page.locator(SEL_PROJECTS_TAB)
        if await tab.count():
            await tab.first.click()
            await page.wait_for_timeout(2000)
    await btn.first.wait_for(state="visible", timeout=20000)
    await btn.first.click()

    await page.wait_for_url("**/project/**", timeout=60000)
    project_url = page.url
    project_id = project_url.rstrip("/").split("/")[-1].split("?")[0]

    # Without this wait the SPA has not painted the prompt bar yet.
    await page.wait_for_selector(SEL_READY, timeout=25000)
    await page.wait_for_timeout(2500)

    await _dismiss_fullscreen_viewer(page)
    await ensure_all_media_tab(page)
    return project_id, project_url


async def navigate_to_project(project_id: str) -> None:
    """Open an existing project."""
    page = await get_page()
    target = f"{FLOW_BASE_URL}/project/{project_id}"
    if not page.url.startswith(target):
        await page.goto(target, wait_until="domcontentloaded")
        await page.wait_for_selector(SEL_READY, timeout=25000)
        await page.wait_for_timeout(3000)

    await _dismiss_fullscreen_viewer(page)
    await dismiss_onboarding(page)
    await ensure_all_media_tab(page)


SEL_EDIT_NAME = ('button[aria-label*="編輯專案名稱"], '
                 'button[aria-label*="Edit project name"], '
                 'button[aria-label*="Editar nombre"]')


async def dismiss_onboarding(page) -> None:
    """Clear first-run consent popover and walkthrough coach-marks (new UI)."""
    for _ in range(5):
        try:
            n = await page.locator('.cdk-overlay-popover').count()
            if not n:
                break
            clicked = False
            for label in ("下一步", "繼續", "同意", "接受", "完成", "開始", "Got it"):
                b = page.locator(f'.cdk-overlay-popover button:has-text("{label}")')
                if await b.count():
                    await b.last.click(force=True)
                    await page.wait_for_timeout(1500)
                    clicked = True
                    break
            if not clicked:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(800)
        except Exception:
            break
    for _ in range(4):
        try:
            skip = page.locator('.cdk-overlay-popover button:has-text("Skip"), '
                                '.cdk-overlay-popover button:has-text("跳過")')
            if not await skip.count():
                break
            await skip.first.click(force=True)
            await page.wait_for_timeout(1200)
        except Exception:
            break


async def _wait_ready(page) -> None:
    await page.wait_for_selector(SEL_READY, timeout=25000)
    await page.wait_for_timeout(2500)
    await _dismiss_fullscreen_viewer(page)
    await ensure_all_media_tab(page)


async def _open_projects_tab(page) -> None:
    tab = page.locator(SEL_PROJECTS_TAB)
    if await tab.count():
        await tab.first.click()
        await page.wait_for_timeout(2000)


async def ensure_project_by_name(name: str) -> tuple[str, str]:
    """Open the project titled `name`; create (and rename) it when missing.

    The created project's id is cached under DATA_DIR/session so later runs
    reuse it even if the rename step ever fails.
    """
    page = await get_page()
    state = DATA_DIR / "session" / f"project-{name}.id"
    if state.exists():
        pid = state.read_text().strip()
        if pid:
            await navigate_to_project(pid)
            return pid, f"{FLOW_BASE_URL}/project/{pid}"

    await page.goto(FLOW_BASE_URL, wait_until="domcontentloaded")
    await page.wait_for_timeout(4000)
    for sel in [SEL_DISMISS_BANNER, 'button[aria-current="true"]', SEL_WALKTHROUGH_SKIP]:
        try:
            b = page.locator(sel)
            if await b.count() and await b.first.is_visible():
                await b.first.click()
                await page.wait_for_timeout(800)
        except Exception:
            pass
    await _open_projects_tab(page)

    # First-run consent popover (zh-TW: 下一步/繼續) blocks all clicks.
    for _ in range(5):
        try:
            n = await page.locator('.cdk-overlay-popover').count()
            if not n:
                break
            for label in ("下一步", "繼續", "同意", "接受", "完成", "開始", "Got it"):
                b = page.locator(f'.cdk-overlay-popover button:has-text("{label}")')
                if await b.count():
                    await b.last.click(force=True)
                    await page.wait_for_timeout(1500)
                    break
            else:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(800)
        except Exception:
            break

    # Onboarding walkthrough coach-marks (Next/Skip + click shield).
    for _ in range(5):
        try:
            skip = page.locator('.cdk-overlay-popover button:has-text("Skip"), '
                                '.cdk-overlay-popover button:has-text("跳過")')
            if not await skip.count():
                break
            await skip.first.click(force=True)
            await page.wait_for_timeout(1200)
        except Exception:
            break

    card = page.locator(
        f'a.project-thumbnail-container:has(span.project-title-text:text-is("{name}"))')
    if not await card.count():
        # Create a new project, then rename the newest card.
        btn = page.locator(SEL_NEW_PROJECT)
        if not await btn.count():
            await _open_projects_tab(page)
        await btn.first.wait_for(state="visible", timeout=20000)
        await btn.first.click()
        await page.wait_for_url("**/project/**", timeout=60000)
        new_id = page.url.rstrip("/").split("/")[-1].split("?")[0]

        await page.goto(FLOW_BASE_URL, wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)
        await _open_projects_tab(page)
        try:
            edit = page.locator(
                f'flow-project-card:has(a[href*="{new_id}"]) {SEL_EDIT_NAME}')
            await edit.first.wait_for(state="visible", timeout=8000)
            await edit.first.click()
            await page.wait_for_timeout(1200)
            inp = page.locator('mat-dialog-container input:visible, '
                               'input[matinput]:visible, input[type="text"]:visible')
            if await inp.count():
                await inp.first.fill(name)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(1500)
        except Exception:
            pass  # rename is best-effort; the id cache keeps reuse working

        card = page.locator(
            f'a.project-thumbnail-container:has(span.project-title-text:text-is("{name}"))')
        if await card.count():
            await card.first.click()
        else:
            await navigate_to_project(new_id)
    else:
        await card.first.click()

    await page.wait_for_url("**/project/**", timeout=60000)
    pid = page.url.rstrip("/").split("/")[-1].split("?")[0]
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(pid)
    await _wait_ready(page)
    return pid, f"{FLOW_BASE_URL}/project/{pid}"

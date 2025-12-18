# codepenget/utils.py
import os
import time
import zipfile
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any
import json
import sys

from playwright.async_api import async_playwright, Browser, Page, Download, Locator
from rich.console import Console

console = Console()

async def ensure_login(storage_state_path: Path, show_browser: bool = False) -> Dict[str, Any]:
    from playwright.async_api import async_playwright
    
    playwright = await async_playwright().start()
    browser = None
    
    try:
        browser = await playwright.chromium.launch(
            headless=False,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--window-size=1600,900"],
        )
        
        if storage_state_path.exists():
            context = await browser.new_context(
                viewport={"width": 1600, "height": 900},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                accept_downloads=True,
                ignore_https_errors=True,
                storage_state=storage_state_path
            )
            page = await context.new_page()
            await page.goto("https://codepen.io", wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(2000)
            
            try:
                await page.wait_for_selector('img[alt*="avatar"], img[alt*="Avatar"]', timeout=5000)
                console.print("[green]登录状态有效[/green]")
                await context.close()
                
                if show_browser:
                    new_browser = await playwright.chromium.launch(
                        headless=False,
                        channel="chrome",
                        args=["--disable-blink-features=AutomationControlled", "--window-size=1600,900"],
                    )
                else:
                    new_browser = await playwright.chromium.launch(
                        headless=True,
                        args=["--disable-blink-features=AutomationControlled"],
                    )
                
                await browser.close()
                return {
                    'browser': new_browser,
                    'playwright': playwright,
                    'storage_state': storage_state_path
                }
            except:
                console.print("[yellow]登录状态可能已过期，需要重新登录[/yellow]")
                await context.close()
        
        context = await browser.new_context(
            viewport={"width": 1600, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            accept_downloads=True,
            ignore_https_errors=True
        )
        page = await context.new_page()
        await page.goto("https://codepen.io", wait_until="domcontentloaded", timeout=10000)
        await asyncio.sleep(3)
        
        console.print("\n" + "="*60)
        console.print("请在浏览器中登录CodePen（右上角显示头像后）")
        console.print("回到终端输入 'y' 并按回车继续")
        console.print("="*60 + "\n")
        
        while True:
            console.print("输入 'y' 继续，或 'exit' 退出: ", end='')
            try:
                loop = asyncio.get_event_loop()
                user_input = await loop.run_in_executor(None, sys.stdin.readline)
                user_input = user_input.strip().lower()
            except:
                user_input = input("").strip().lower()
            
            if user_input == 'y':
                await context.storage_state(path=storage_state_path)
                console.print("[green]登录状态已保存[/green]")
                break
            elif user_input == 'exit':
                raise KeyboardInterrupt("用户退出")
            else:
                console.print(f"无效输入 '{user_input}'")
        
        await context.close()
        
        if show_browser:
            new_browser = await playwright.chromium.launch(
                headless=False,
                channel="chrome",
                args=["--disable-blink-features=AutomationControlled", "--window-size=1600,900"],
            )
        else:
            new_browser = await playwright.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled"],
            )
        
        await browser.close()
        return {
            'browser': new_browser,
            'playwright': playwright,
            'storage_state': storage_state_path
        }
        
    except Exception as e:
        console.print(f"[red]登录错误: {e}[/red]")
        if browser:
            await browser.close()
        await playwright.stop()
        return None

async def export_pen_as_zip(codepen_url: str, download_dir: str, show_browser: bool, storage_state_path: Path, context_cache: Dict[str, Any]) -> Optional[str]:
    download_path = Path(download_dir)
    download_path.mkdir(parents=True, exist_ok=True)
    
    try:
        browser = context_cache.get('browser')
        playwright = context_cache.get('playwright')
        
        if not browser or not playwright:
            return None
        
        context = await browser.new_context(
            viewport={"width": 1600, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            accept_downloads=True,
            ignore_https_errors=True,
            storage_state=storage_state_path if storage_state_path.exists() else None
        )
        
        page = await context.new_page()
        page.set_default_timeout(45000)
        page.set_default_navigation_timeout(60000)
        
        await page.goto(codepen_url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(3)
        
        export_button = await find_export_button(page)
        
        if not export_button:
            return None
        
        await export_button.click()
        await asyncio.sleep(2)
        
        zip_option = await find_export_zip_option(page)
        
        if not zip_option:
            return None
        
        async with page.expect_download(timeout=45000) as download_info:
            await zip_option.click()
        
        try:
            download = await asyncio.wait_for(download_info.value, timeout=45000)
        except (asyncio.TimeoutError, TimeoutError):
            return None
        
        save_path = download_path / download.suggested_filename
        await download.save_as(save_path)
        await asyncio.sleep(3)
        
        if not save_path.exists():
            return None
        
        await context.close()
        return str(save_path.absolute())
        
    except Exception as e:
        return None

async def find_export_button(page: Page) -> Optional[Locator]:
    await asyncio.sleep(1)
    
    selectors = [
        "button[data-testid='export-button']",
        "button[aria-label='Export']",
        "button[aria-label*='export' i]",
        ".export-button",
        ".button-export",
        "button:has-text('Export')",
        "button:has-text('export')",
        ".pen-actions button:last-child",
        ".pen-header button:last-child",
        "button:has(svg)",
    ]
    
    for selector in selectors:
        try:
            locator = page.locator(selector)
            if await locator.count() > 0:
                for i in range(min(await locator.count(), 3)):
                    btn = locator.nth(i)
                    if await btn.is_visible():
                        return btn
        except:
            continue
    
    xpaths = [
        "//button[contains(translate(., 'EXPORT', 'export'), 'export')]",
        "//button[contains(@aria-label, 'export')]",
        "//button[contains(@class, 'export')]",
    ]
    
    for xpath in xpaths:
        try:
            locator = page.locator(f"xpath={xpath}")
            if await locator.count() > 0:
                for i in range(min(await locator.count(), 2)):
                    btn = locator.nth(i)
                    if await btn.is_visible():
                        return btn
        except:
            continue
    
    return None

async def find_export_zip_option(page: Page) -> Optional[Locator]:
    await asyncio.sleep(1)
    
    selectors = [
        "[role='menuitem']:has-text('Export .zip')",
        "[role='menuitem']:has-text('export .zip')",
        "button:has-text('Export .zip')",
        "a:has-text('Export .zip')",
        ":has-text('.zip'):visible",
        ":has-text('zip'):visible",
    ]
    
    for selector in selectors:
        try:
            locator = page.locator(selector)
            if await locator.count() > 0:
                for i in range(min(await locator.count(), 3)):
                    item = locator.nth(i)
                    if await item.is_visible():
                        return item
        except:
            continue
    
    menu_selectors = [
        "[role='menu']",
        ".dropdown-menu",
        ".popover-content",
        ".export-options",
    ]
    
    for menu_selector in menu_selectors:
        try:
            menu = page.locator(menu_selector)
            if await menu.count() > 0:
                items = await menu.locator("[role='menuitem'], .menu-item, button, a").all()
                for item in items:
                    if await item.is_visible():
                        text = await item.text_content() or ""
                        if 'zip' in text.lower():
                            return item
        except:
            continue
    
    return None

def export_pen_as_zip_sync(codepen_url: str, download_dir: Optional[str] = None) -> Optional[str]:
    try:
        return asyncio.run(export_pen_as_zip(codepen_url, download_dir))
    except Exception as e:
        return None

def extract_pen_id(url: str) -> str:
    import re
    match = re.search(r'/pen/([^/?#]+)', url)
    return match.group(1) if match else "unknown"

async def unzip_and_rename(zip_path: Path, target_dir: Path, pen_id: str):
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            top_level_dirs = [name for name in zf.namelist() if '/' in name]
            if top_level_dirs:
                first_dir = top_level_dirs[0].split('/')[0]
                zf.extractall(target_dir / f"temp_{pen_id}")
                temp_dir = target_dir / f"temp_{pen_id}"
                if (temp_dir / first_dir).exists():
                    (temp_dir / first_dir).rename(target_dir / pen_id)
                else:
                    temp_dir.rename(target_dir / pen_id)
            else:
                zf.extractall(target_dir / pen_id)
    except Exception as e:
        pass
    finally:
        if zip_path.exists():
            zip_path.unlink()
        temp_dir = target_dir / f"temp_{pen_id}"
        if temp_dir.exists():
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

def load_urls_from_json(json_path: str):
    import json
    with open(json_path, 'r') as f:
        return json.load(f)
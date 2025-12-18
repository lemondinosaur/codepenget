import os
import time
import zipfile
import asyncio
from pathlib import Path
from typing import Optional
from playwright.async_api import async_playwright, Browser, Page, Download, Locator

async def export_pen_as_zip(codepen_url: str, download_dir: Optional[str] = None) -> Optional[str]:
    if download_dir is None:
        download_dir = os.path.join(os.getcwd(), 'codepen_exports')
    download_path = Path(download_dir)
    download_path.mkdir(parents=True, exist_ok=True)

    storage_state_path = Path.home() / ".codepenget_auth.json"
    
    playwright = await async_playwright().start()
    browser = None
    
    try:
        browser = await playwright.chromium.launch(
            headless=False,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--window-size=1600,900"],
        )
        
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
        
        print(f"访问: {codepen_url}")
        await page.goto(codepen_url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(3)
        
        print("\n" + "="*60)
        print("请在浏览器中登录CodePen（右上角显示头像后）")
        print("回到终端输入 'y' 并按回车继续")
        print("="*60 + "\n")
        
        await wait_for_user_confirmation(context, storage_state_path)
        
        print("正在查找Export按钮...")
        export_button = await find_export_button(page)
        
        if not export_button:
            print("找不到Export按钮")
            await save_debug_screenshot(page, "no_export_button")
            return None
        
        print("点击Export按钮...")
        await export_button.click()
        await asyncio.sleep(2)
        
        zip_option = await find_export_zip_option(page)
        
        if not zip_option:
            print("找不到Export .zip选项")
            await save_debug_screenshot(page, "no_zip_option")
            return None
        
        async with page.expect_download(timeout=45000) as download_info:
            await zip_option.click()
        
        try:
            download = await asyncio.wait_for(download_info.value, timeout=45000)
        except (asyncio.TimeoutError, TimeoutError):
            print("下载超时")
            return None
        
        save_path = download_path / download.suggested_filename
        await download.save_as(save_path)
        await asyncio.sleep(3)
        
        if not save_path.exists():
            print("下载文件不存在")
            return None
        
        file_size_kb = save_path.stat().st_size / 1024
        print(f"下载完成: {save_path.name} ({file_size_kb:.1f} KB)")
        
        if await validate_zip_file(save_path):
            return str(save_path.absolute())
        return str(save_path.absolute())
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        if browser:
            await browser.close()
        await playwright.stop()

async def wait_for_user_confirmation(context, storage_state_path: Path):
    import sys
    
    while True:
        print("输入 'y' 继续，或 'exit' 退出: ", end='', flush=True)
        
        try:
            loop = asyncio.get_event_loop()
            user_input = await loop.run_in_executor(None, sys.stdin.readline)
            user_input = user_input.strip().lower()
        except:
            user_input = input("").strip().lower()
        
        if user_input == 'y':
            print("正在保存登录状态...")
            try:
                await context.storage_state(path=storage_state_path)
                print("登录状态已保存")
            except Exception as e:
                print(f"保存状态出错: {e}")
            await asyncio.sleep(2)
            return
        elif user_input == 'exit':
            raise KeyboardInterrupt("用户退出")
        else:
            print(f"无效输入 '{user_input}'")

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

async def save_debug_screenshot(page: Page, name: str):
    try:
        path = f"debug_{name}_{int(time.time())}.png"
        await page.screenshot(path=path, full_page=True)
        print(f"调试截图: {path}")
    except:
        pass

async def validate_zip_file(file_path: Path) -> bool:
    try:
        with zipfile.ZipFile(file_path, 'r') as zf:
            file_list = zf.namelist()
            print(f"ZIP验证成功，包含 {len(file_list)} 个文件")
            
            if file_list:
                print("文件结构:")
                for file in sorted(file_list)[:10]:
                    if file.endswith('/'):
                        print(f"  文件夹: {file}")
                    else:
                        print(f"  文件: {file}")
                
                if len(file_list) > 10:
                    print(f"  还有 {len(file_list)-10} 个文件...")
            
            return True
            
    except zipfile.BadZipFile:
        print("无效的ZIP文件")
        return False
    except Exception:
        return True

def export_pen_as_zip_sync(codepen_url: str, download_dir: Optional[str] = None) -> Optional[str]:
    try:
        return asyncio.run(export_pen_as_zip(codepen_url, download_dir))
    except Exception as e:
        print(f"运行错误: {e}")
        return None

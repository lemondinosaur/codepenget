# codepenget/endpoints.py
import os
import sys
import json
import time
import asyncio
import zipfile
from pathlib import Path
from typing import Optional, List, Dict, Any
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.columns import Columns

from .utils import export_pen_as_zip, extract_pen_id, unzip_and_rename, load_urls_from_json, ensure_login

console = Console()

async def process_single_pen(pen_url: str, download_dir: Path, show_browser: bool, storage_state_path: Path, progress, task_id, context_cache, semaphore) -> Dict[str, Any]:
    pen_id = extract_pen_id(pen_url)
    target_folder = download_dir / pen_id
    
    if target_folder.exists():
        return {"status": "skipped", "pen_id": pen_id}
    
    async with semaphore:
        zip_path_str = await export_pen_as_zip(pen_url, str(download_dir), show_browser, storage_state_path, context_cache)
        
        if zip_path_str and Path(zip_path_str).exists():
            zip_path = Path(zip_path_str)
            await unzip_and_rename(zip_path, download_dir, pen_id)
            return {"status": "success", "pen_id": pen_id, "path": str(target_folder)}
        else:
            return {"status": "failed", "pen_id": pen_id}

async def download_concurrent(pen_urls: List[str], download_dir: Path, show_browser: bool, max_concurrent: int = 10):
    assert 1 <= max_concurrent <= 10, "并发数必须介于1到10之间"
    
    if show_browser and max_concurrent > 6:
        console.print(f"[yellow]警告: show模式下并发数限制为 6，已从 {max_concurrent} 调整为 6[/yellow]")
        max_concurrent = 6
    
    storage_state_path = Path.home() / ".codepenget_auth.json"
    
    context_cache = await ensure_login(storage_state_path, show_browser)
    if not context_cache:
        console.print("[red]登录失败，退出[/red]")
        return
    
    tasks = []
    results = []
    completed = 0
    failed = 0
    skipped = 0
    
    semaphore = asyncio.Semaphore(max_concurrent)
    active_tasks = {}
    
    async def update_display():
        nonlocal completed, failed, skipped
        console.clear()
        
        console.print(f"[cyan]处理进度: {completed+failed+skipped}/{len(pen_urls)}[/cyan]")
        console.print(f"[green]成功: {completed}[/green] [yellow]跳过: {skipped}[/yellow] [red]失败: {failed}[/red]")
        
        if active_tasks:
            console.print("\n[cyan]当前活动任务:[/cyan]")
            for pen_id, status in list(active_tasks.items())[:max_concurrent]:
                color = "yellow" if status == "running" else "cyan" if status == "waiting" else "red"
                console.print(f"  [{color}]●[/{color}] {pen_id}")
        
        if results:
            recent_results = results[-max_concurrent:] if max_concurrent < len(results) else results
            console.print(f"\n[cyan]最近{len(recent_results)}个结果:[/cyan]")
            for result in recent_results:
                if result["status"] == "success":
                    console.print(f"  [green]✓[/green] {result['pen_id']}")
                elif result["status"] == "skipped":
                    console.print(f"  [yellow]↷[/yellow] {result['pen_id']}")
                elif result["status"] == "failed":
                    console.print(f"  [red]✗[/red] {result['pen_id']}")
    
    for pen_url in pen_urls:
        pen_id = extract_pen_id(pen_url)
        task = asyncio.create_task(process_single_pen(pen_url, download_dir, show_browser, storage_state_path, None, None, context_cache, semaphore))
        tasks.append(task)
        active_tasks[pen_id] = "waiting"
        
        def done_callback(future, pen_id=pen_id):
            nonlocal completed, failed, skipped
            try:
                result = future.result()
                results.append(result)
                
                if result["status"] == "success":
                    completed += 1
                elif result["status"] == "failed":
                    failed += 1
                else:
                    skipped += 1
                
                active_tasks.pop(pen_id, None)
                
            except Exception as e:
                results.append({"status": "error", "pen_id": pen_id, "error": str(e)})
                failed += 1
                active_tasks.pop(pen_id, None)
        
        task.add_done_callback(done_callback)
    
    while tasks:
        done, pending = await asyncio.wait(tasks, timeout=1, return_when=asyncio.FIRST_COMPLETED)
        
        for task in done:
            for pen_url, t in zip(pen_urls, tasks):
                if t == task:
                    pen_id = extract_pen_id(pen_url)
                    active_tasks[pen_id] = "running"
                    break
        
        await update_display()
        
        tasks = [task for task in pending if not task.done()]
    
    console.print("\n" + "="*60)
    console.print(f"[green]成功: {completed}[/green] | [yellow]跳过: {skipped}[/yellow] | [red]失败: {failed}[/red]")
    
    if failed > 0:
        console.print("\n[red]失败的Pen:[/red]")
        for result in results:
            if result["status"] in ["failed", "error"]:
                console.print(f"  {result['pen_id']}")
    
    if 'browser' in context_cache:
        await context_cache['browser'].close()
    if 'playwright' in context_cache:
        await context_cache['playwright'].stop()

async def download_single(pen_url: str, download_dir: Path, show_browser: bool):
    storage_state_path = Path.home() / ".codepenget_auth.json"
    pen_id = extract_pen_id(pen_url)
    target_folder = download_dir / pen_id
    
    if target_folder.exists():
        console.print(f"[yellow]已存在，跳过: {pen_id}[/yellow]")
        return
    
    context_cache = await ensure_login(storage_state_path, show_browser)
    if not context_cache:
        console.print("[red]登录失败，退出[/red]")
        return
    
    zip_path_str = await export_pen_as_zip(pen_url, str(download_dir), show_browser, storage_state_path, context_cache)
    
    if zip_path_str and Path(zip_path_str).exists():
        zip_path = Path(zip_path_str)
        await unzip_and_rename(zip_path, download_dir, pen_id)
        console.print(f"[green]完成: {pen_id}[/green]")
    else:
        console.print(f"[red]失败: {pen_id}[/red]")
    
    if 'browser' in context_cache:
        await context_cache['browser'].close()
    if 'playwright' in context_cache:
        await context_cache['playwright'].stop()

def download():
    if len(sys.argv) < 2:
        console.print('[red]用法:[/red] codepenget <codepen_url或pen_urls.json>')
        console.print('[cyan]示例:[/cyan]')
        console.print('  codepenget "https://codepen.io/cbolson/pen/JoXQJNq"')
        console.print('  codepenget pen_urls.json')
        console.print('\n[green]选项:[/green]')
        console.print('  --dir <路径>      指定下载目录')
        console.print('  --show           显示浏览器窗口')
        console.print('  --concurrent N   设置并发数(1-10，默认10)')
        return
    
    arg = sys.argv[1]
    
    if arg in ['--help', '-h', 'help']:
        download()
        return
    
    download_dir = Path.cwd() / 'codepen_exports'
    show_browser = False
    max_concurrent = 10
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '--dir' and i + 1 < len(sys.argv):
            download_dir = Path(sys.argv[i + 1])
            i += 2
        elif sys.argv[i] == '--show':
            show_browser = True
            i += 1
        elif sys.argv[i] == '--concurrent' and i + 1 < len(sys.argv):
            try:
                max_concurrent = int(sys.argv[i + 1])
                assert 1 <= max_concurrent <= 10, "并发数必须介于1到10之间"
            except (ValueError, AssertionError) as e:
                console.print(f"[red]错误: --concurrent 参数无效: {e}[/red]")
                return
            i += 2
        else:
            i += 1
    
    download_dir.mkdir(parents=True, exist_ok=True)
    
    start_time = time.time()
    
    if arg.endswith('.json'):
        console.print(f"[cyan]从JSON文件加载URL: {arg}[/cyan]")
        try:
            pen_urls = load_urls_from_json(arg)
            console.print(f"[cyan]找到 {len(pen_urls)} 个Pen[/cyan]")
            console.print(f"[cyan]并发数: {max_concurrent}[/cyan]")
            if show_browser:
                console.print(f"[yellow]show 模式: 并发数限制为 6[/yellow]")
            
            asyncio.run(download_concurrent(pen_urls, download_dir, show_browser, max_concurrent))
        except Exception as e:
            console.print(f"[red]错误: {e}[/red]")
            import traceback
            traceback.print_exc()
    else:
        if not arg.startswith('http'):
            console.print('[red]请输入有效的URL[/red]')
            return
        
        console.print(f"[cyan]目标:[/cyan] {arg}")
        console.print(f"[cyan]下载目录:[/cyan] {download_dir}")
        
        asyncio.run(download_single(arg, download_dir, show_browser))
    
    elapsed_time = time.time() - start_time
    console.print(f"[cyan]总用时: {elapsed_time:.2f} 秒[/cyan]")

if __name__ == "__main__":
    download()
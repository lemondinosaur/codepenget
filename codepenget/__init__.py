# codepenget/__init__.py
import os
import json
import zipfile
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import re

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console()

def extract_pen_id(url: str) -> str:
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
        console.print(f"[red]解压失败 {pen_id}: {e}[/red]")
    finally:
        if zip_path.exists():
            zip_path.unlink()
        temp_dir = target_dir / f"temp_{pen_id}"
        if temp_dir.exists():
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

def load_urls_from_json(json_path: str) -> List[str]:
    with open(json_path, 'r') as f:
        return json.load(f)
#!/usr/bin/env python3
"""
dkreg — Docker Registry TUI
Deps: pip install rich prompt_toolkit requests
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
import urllib3
from prompt_toolkit import prompt
from prompt_toolkit.completion import FuzzyWordCompleter
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.shortcuts import clear
from rich import box
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text
from rich.prompt import Confirm

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── Configuração ───────────────────────────────────────────────────────────────

API_REGISTRY   = os.getenv("DKREG_API",  "https://dev:5000")
PULL_REGISTRY  = os.getenv("DKREG_PULL", "registry.local:5000")
CACHE_TTL      = int(os.getenv("DKREG_CACHE_TTL", "300"))   # segundos
HISTORY_MAX    = int(os.getenv("DKREG_HISTORY_MAX", "50"))

CACHE_DIR   = Path.home() / ".cache"  / "dkreg"
DATA_DIR    = Path.home() / ".local" / "share" / "dkreg"
CATALOG_CACHE = CACHE_DIR  / "catalog.json"
HISTORY_FILE  = DATA_DIR   / "history.json"

CACHE_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

console = Console()

# ── Modelos ────────────────────────────────────────────────────────────────────

@dataclass
class HistoryEntry:
    image:     str
    registry:  str
    pulled_at: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class ImageInfo:
    repo:       str
    tag:        str
    digest:     str
    created:    str
    size_bytes: int
    layers:     int

    @property
    def size_human(self) -> str:
        n = self.size_bytes
        for unit in ("B", "KB", "MB", "GB"):
            if n < 1024:
                return f"{n:.1f} {unit}"
            n /= 1024
        return f"{n:.1f} TB"

# ── API ────────────────────────────────────────────────────────────────────────

class RegistryClient:
    def __init__(self, api_url: str):
        self.api = api_url.rstrip("/")
        self.session = requests.Session()
        self.session.verify = False

    def _get(self, path: str, headers: dict | None = None) -> requests.Response:
        url = f"{self.api}{path}"
        r = self.session.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        return r

    def catalog(self) -> list[str]:
        data = self._get("/v2/_catalog").json()
        return sorted(data.get("repositories", []))

    def tags(self, repo: str) -> list[str]:
        data = self._get(f"/v2/{repo}/tags/list").json()
        raw = data.get("tags") or []
        # Ordena: latest primeiro, depois semver-like, resto alfabético
        def sort_key(t: str):
            if t == "latest":
                return (0, t)
            parts = t.lstrip("v").split(".")
            try:
                return (1, tuple(int(p) for p in parts))
            except ValueError:
                return (2, t)
        return sorted(raw, key=sort_key)

    def inspect(self, repo: str, tag: str) -> ImageInfo:
        headers = {"Accept": "application/vnd.docker.distribution.manifest.v2+json"}
        r = self._get(f"/v2/{repo}/manifests/{tag}", headers=headers)
        manifest = r.json()
        digest = r.headers.get("Docker-Content-Digest", "n/a")
        layers = manifest.get("layers", [])
        size_bytes = sum(l.get("size", 0) for l in layers)
        # Config blob → created
        config_digest = manifest.get("config", {}).get("digest", "")
        created = "n/a"
        if config_digest:
            try:
                cfg = self._get(f"/v2/{repo}/blobs/{config_digest}").json()
                created = cfg.get("created", "n/a")[:19].replace("T", " ")
            except Exception:
                pass
        return ImageInfo(
            repo=repo, tag=tag, digest=digest,
            created=created, size_bytes=size_bytes, layers=len(layers),
        )

# ── Cache ──────────────────────────────────────────────────────────────────────

def load_catalog_cache() -> list[str] | None:
    if not CATALOG_CACHE.exists():
        return None
    age = time.time() - CATALOG_CACHE.stat().st_mtime
    if age > CACHE_TTL:
        return None
    try:
        data = json.loads(CATALOG_CACHE.read_text())
        return data.get("repositories")
    except Exception:
        return None

def save_catalog_cache(repos: list[str]) -> None:
    CATALOG_CACHE.write_text(json.dumps({"repositories": repos}))

def cache_age_str() -> str:
    if not CATALOG_CACHE.exists():
        return ""
    age = int(time.time() - CATALOG_CACHE.stat().st_mtime)
    if age < 60:
        return f"cache {age}s atrás"
    return f"cache {age // 60}m atrás"

# ── Histórico ──────────────────────────────────────────────────────────────────

def load_history() -> list[HistoryEntry]:
    if not HISTORY_FILE.exists():
        return []
    try:
        raw = json.loads(HISTORY_FILE.read_text())
        return [HistoryEntry(**e) for e in raw]
    except Exception:
        return []

def save_history(entry: HistoryEntry) -> None:
    history = load_history()
    # Remove duplicata se já existir
    history = [h for h in history if h.image != entry.image]
    history.insert(0, entry)
    history = history[:HISTORY_MAX]
    HISTORY_FILE.write_text(json.dumps([asdict(h) for h in history], indent=2))

# ── TUI ────────────────────────────────────────────────────────────────────────

def header() -> None:
    console.print(Panel(
        Text("🐳  dkreg", style="bold cyan", justify="center"),
        subtitle=f"[dim]{API_REGISTRY}[/dim]",
        box=box.ROUNDED, style="cyan",
    ))

def pick_repo(repos: list[str]) -> Optional[str]:
    completer = FuzzyWordCompleter(repos)
    console.print(f"\n[bold]Repositórios disponíveis:[/bold] [cyan]{len(repos)}[/cyan]")
    console.print("[dim]Tab para completar · Enter para confirmar · Ctrl-C para sair[/dim]\n")
    try:
        choice = prompt(
            HTML("<ansicyan><b>repo</b></ansicyan> › "),
            completer=completer,
            complete_while_typing=True,
        ).strip()
    except (KeyboardInterrupt, EOFError):
        return None
    return choice if choice in repos else None

def pick_tag(repo: str, tags: list[str]) -> Optional[str]:
    completer = FuzzyWordCompleter(tags)
    console.print(f"\n[bold]Tags de[/bold] [cyan]{repo}[/cyan]: [cyan]{len(tags)}[/cyan]")
    console.print("[dim]" + "  ".join(tags[:12]) + ("…" if len(tags) > 12 else "") + "[/dim]\n")
    try:
        choice = prompt(
            HTML("<ansiyellow><b>tag</b></ansiyellow> › "),
            completer=completer,
            complete_while_typing=True,
        ).strip()
    except (KeyboardInterrupt, EOFError):
        return None
    return choice if choice in tags else None

def show_inspect(info: ImageInfo) -> None:
    short_digest = info.digest.split(":")[-1][:16] + "…" if ":" in info.digest else info.digest
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("key",   style="dim")
    table.add_column("value", style="bold white")
    table.add_row("imagem",  f"{info.repo}:{info.tag}")
    table.add_row("digest",  short_digest)
    table.add_row("criada",  info.created)
    table.add_row("tamanho", info.size_human)
    table.add_row("layers",  str(info.layers))
    console.print(Panel(table, title="[bold cyan]inspeção[/bold cyan]", box=box.ROUNDED))

def show_history() -> None:
    history = load_history()
    if not history:
        console.print("[dim]histórico vazio[/dim]")
        return
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    table.add_column("#",        style="dim", width=3)
    table.add_column("imagem",   style="white")
    table.add_column("registry", style="dim")
    table.add_column("quando",   style="dim")
    for i, h in enumerate(history[:15], 1):
        when = h.pulled_at[:16].replace("T", " ")
        table.add_row(str(i), h.image, h.registry, when)
    console.print(Panel(table, title="[bold cyan]histórico recente[/bold cyan]", box=box.ROUNDED))

def pick_action() -> str:
    actions = {
        "1": ("executar pull agora",          "cyan"),
        "2": ("copiar comando para clipboard", "yellow"),
        "3": ("executar + copiar",             "green"),
        "4": ("apenas imprimir",               "dim"),
        "h": ("ver histórico",                 "blue"),
        "q": ("sair",                          "red"),
    }
    lines = "  ".join(
        f"[{color}][{key}][/{color}] {label}"
        for key, (label, color) in actions.items()
    )
    console.print(f"\n{lines}\n")
    try:
        key = prompt(HTML("<ansidim>ação</ansidim> › ")).strip().lower()
    except (KeyboardInterrupt, EOFError):
        return "q"
    return key if key in actions else "q"

def clipboard_copy(text: str) -> bool:
    try:
        subprocess.run(["xclip", "-selection", "clipboard"],
                       input=text.encode(), check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False

def do_pull(image: str) -> bool:
    console.print(f"\n[bold cyan]» docker pull {image}[/bold cyan]\n")
    result = subprocess.run(["docker", "pull", image])
    return result.returncode == 0

# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    clear()
    header()

    client = RegistryClient(API_REGISTRY)

    # ── catálogo (cache ou API) ──
    repos = load_catalog_cache()
    if repos:
        console.print(f"[dim]catálogo carregado do {cache_age_str()}[/dim]")
    else:
        with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"),
                      console=console, transient=True) as p:
            p.add_task("carregando catálogo…", total=None)
            try:
                repos = client.catalog()
            except Exception as e:
                console.print(f"[red]erro ao acessar registry:[/red] {e}")
                sys.exit(1)
        save_catalog_cache(repos)
        console.print(f"[dim]catálogo atualizado — {len(repos)} imagens[/dim]")

    # ── seleção de repo ──
    repo = pick_repo(repos)
    if not repo:
        console.print("[dim]cancelado.[/dim]")
        sys.exit(0)

    # ── tags ──
    with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"),
                  console=console, transient=True) as p:
        p.add_task(f"buscando tags de {repo}…", total=None)
        try:
            tags = client.tags(repo)
        except Exception as e:
            console.print(f"[red]erro ao buscar tags:[/red] {e}")
            sys.exit(1)

    if not tags:
        console.print(f"[yellow]nenhuma tag encontrada para {repo}[/yellow]")
        sys.exit(1)

    tag = pick_tag(repo, tags)
    if not tag:
        console.print("[dim]cancelado.[/dim]")
        sys.exit(0)

    # ── inspeção ──
    with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"),
                  console=console, transient=True) as p:
        p.add_task("inspecionando imagem…", total=None)
        try:
            info = client.inspect(repo, tag)
            show_inspect(info)
        except Exception as e:
            console.print(f"[yellow]aviso: não foi possível inspecionar:[/yellow] {e}")

    image    = f"{PULL_REGISTRY}/{repo}:{tag}"
    pull_cmd = f"docker pull {image}"
    console.print(f"\n[bold white]{pull_cmd}[/bold white]")

    # ── ação ──
    while True:
        action = pick_action()
        if action == "1":
            ok = do_pull(image)
            if ok:
                save_history(HistoryEntry(image=image, registry=PULL_REGISTRY))
                console.print("[green]✓ pull concluído[/green]")
            break
        elif action == "2":
            if clipboard_copy(pull_cmd):
                console.print(f"[green]✓ copiado:[/green] {pull_cmd}")
            else:
                console.print("[red]xclip não encontrado[/red]")
            break
        elif action == "3":
            ok = do_pull(image)
            if ok:
                save_history(HistoryEntry(image=image, registry=PULL_REGISTRY))
                console.print("[green]✓ pull concluído[/green]")
            clipboard_copy(pull_cmd)
            console.print(f"[green]✓ copiado:[/green] {pull_cmd}")
            break
        elif action == "4":
            console.print(pull_cmd)
            break
        elif action == "h":
            show_history()
        else:
            break

if __name__ == "__main__":
    main()

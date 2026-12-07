#!/usr/bin/env python3
"""Shim cross-platform seguro para o hook SessionStart (.agents/hooks.json ou Plugin Agy).

Imune ao diretorio de execucao (cwd) do hook:
  1. Le o payload JSON do stdin (cwd / workspacePaths).
  2. Procura um workspace que contenha bin/brain-config.json.
  3. Se o workspace NAO for um OS configurado, imprime '{}' em <30ms e sai 0
     (garantindo interferencia zero quando o plugin estiver instalado globalmente).
  4. Se for um OS com bin/session-start.py, delega a execucao com sys.executable.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def find_os_root(payload: dict[str, Any] | None) -> Path | None:
    candidatos: list[Path] = []
    if payload:
        cwd = payload.get("cwd")
        if cwd:
            candidatos.append(Path(cwd))
        for wp in payload.get("workspacePaths") or []:
            if wp:
                candidatos.append(Path(wp))

    # Fallback: quando instalado dentro de <OS>/.agents/scripts/session-start-hook.py
    script_dir = Path(__file__).resolve().parent
    if script_dir.name == "scripts" and script_dir.parent.name in (".agents", ".agent", ".agy"):
        candidatos.append(script_dir.parent.parent)

    vistos: set[str] = set()
    for cand in candidatos:
        try:
            resolved = cand.resolve()
        except OSError:
            continue
        key = str(resolved)
        if key in vistos:
            continue
        vistos.add(key)
        if (resolved / "bin" / "brain-config.json").is_file():
            return resolved
    return None


def main() -> int:
    raw = ""
    if not sys.stdin.isatty():
        try:
            raw = sys.stdin.read()
        except Exception:
            raw = ""

    payload: dict[str, Any] | None = None
    if raw.strip():
        try:
            payload = json.loads(raw)
        except Exception:
            payload = None

    root = find_os_root(payload)
    if root is None:
        print("{}")
        return 0

    target = root / "bin" / "session-start.py"
    if not target.is_file():
        print("{}")
        return 0

    try:
        res = subprocess.run(
            [sys.executable, str(target), "--root", str(root), "--hook"],
            input=raw,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        out = (res.stdout or "").strip()
        print(out if out else "{}")
        return 0
    except Exception:
        print("{}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
